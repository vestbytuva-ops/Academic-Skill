"""Opt-in scholarly metadata transport with fixed endpoints and bounded retry behavior."""
from datetime import datetime, timezone
import hashlib
from http.client import HTTPException
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from doioppslag import MAX_BYTES, TIMEOUT, NoRedirect
from forskningsdata import distinct_fields, invalid_constant
from scholarly_index import EDGES, VERSION_FIELDS, doi_value, endpoint, parse_page, prepare, query
from sokeplan import date_field
import re

USER_AGENT = "Academic-Skill (+https://github.com/vestbytuva-ops/Academic-Skill)"
RETRYABLE = (408, 429, 500, 502, 503, 504)
MAX_ATTEMPTS = 3


def fetch_page(plan, page, cursor, *, opener=None, wait=time.sleep):
    """Never follow a provider-supplied URL or return exception text or response bodies on errors."""
    url = endpoint(plan, page, cursor)
    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    client = opener if opener is not None else build_opener(NoRedirect())
    events = []
    for attempt in range(MAX_ATTEMPTS):
        delay = 2 ** attempt
        try:
            with client.open(request, timeout=TIMEOUT) as response:
                if response.status != 200:
                    return None, events + ["unexpected_status"]
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    return None, events + ["response_too_large"]
                content = json.loads(data.decode("utf-8-sig"), object_pairs_hook=distinct_fields,
                                     parse_constant=invalid_constant)
                return content, events + ["http_200"]
        except HTTPError as exc:
            with exc:
                events.append(f"http_{exc.code}")
                if exc.code not in RETRYABLE:
                    break
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                if retry_after is not None:
                    if not retry_after.isdecimal() or len(retry_after) > 3 or int(retry_after) > 30:
                        events.append("retry_later")
                        break
                    delay = max(delay, int(retry_after))
        except (OSError, HTTPException):
            events.append("network_error")
        except (ValueError, RecursionError):
            return None, events + ["invalid_json"]
        if attempt + 1 < MAX_ATTEMPTS:
            wait(delay)
    return None, events

def collect(request, *, live=False, fetch=fetch_page, wait=time.sleep):
    """Return metadata and a stopping reason. A failed later page preserves earlier coverage."""
    plan = prepare(request)
    result = {"request": plan, "pages": [], "stop": "planned"}
    if live is not True:
        return result
    result["date"] = datetime.now(timezone.utc).date().isoformat()
    cursor = "*"
    seen_cursors = {cursor}
    total = 0
    for number in range(1, plan["pages"] + 1):
        if number > 1:
            wait(1.1)
        data, trace = fetch(plan, number, cursor)
        failure = {"page": number, "events": trace}
        if data is None:
            result.update(stop="blocked", failure=failure)
            break
        try:
            page, next_cursor = parse_page(plan, data)
            if plan["provider"] == "europepmc" and "request" in data:
                sent = data["request"]
                if plan["purpose"] in EDGES:
                    actual = str(sent.get("source")) + ":" + str(sent.get("id"))
                    if actual != plan["record"]:
                        raise ValueError("Mismatched record")
                elif sent.get("queryString") != query(plan):
                    raise ValueError("Mismatched query")
        except (TypeError, ValueError, AttributeError, KeyError, RecursionError):
            failure["events"] = trace + ["invalid_page"]
            result.update(stop="blocked", failure=failure)
            break
        if page["records"] and any(prior["records"] == page["records"] for prior in result["pages"]):
            failure["events"] = trace + ["repeated_page"]
            result.update(stop="blocked", failure=failure)
            break
        result["pages"].append(dict(page, page=number, events=trace))
        total += page["returned"]
        if page["hits"] != result["pages"][0]["hits"]:
            result["stop"] = "total_changed"
            break
        if total >= page["hits"]:
            result["stop"] = "reported_total" if total == page["hits"] else "inconsistent_total"
            break
        if page["returned"] < plan["page_size"]:
            result["stop"] = "short_page"
            break
        if number == plan["pages"]:
            result["stop"] = "page_limit"
            break
        if plan["provider"] == "europepmc" and plan["purpose"] not in EDGES:
            if not next_cursor or next_cursor in seen_cursors:
                result["stop"] = "missing_or_repeated_cursor"
                break
            cursor = next_cursor
            seen_cursors.add(cursor)
    return result

def digest(result):
    content = json.dumps(result, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def snapshot(result):
    if result["stop"] == "planned":
        raise ValueError("A plan is not a cache of an executed search")
    return {"format": 1, "sha256": digest(result), "result": result}


def check_events(events):
    if not isinstance(events, list) or not 1 <= len(events) <= MAX_ATTEMPTS + 1:
        raise ValueError("Invalid cached events")
    allowed = {"invalid_page", "invalid_json", "unexpected_status", "retry_later",
               "network_error", "repeated_page", "response_too_large"}
    for event in events:
        if event not in allowed and not re.fullmatch("http_[1-5][0-9]{2}", event):
            raise ValueError("Invalid cached status")


def check_record(item):
    if not isinstance(item, dict) or item.keys() - {"doi", "title", "europepmc", "relations"}:
        raise ValueError("Unknown cached fields")
    if "doi" in item and (not item["doi"] or doi_value(item["doi"]) != item["doi"]):
        raise ValueError("Invalid cached DOI")
    if "europepmc" in item and not re.fullmatch(r"[A-Z]{2,8}:[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", item["europepmc"]):
        raise ValueError("Invalid cached record ID")
    if not item.get("doi") and not item.get("europepmc"):
        raise ValueError("No cached identifier")
    if "title" in item and not (isinstance(item["title"], str) and 0 < len(item["title"]) <= 1000
                               and item["title"].isprintable()):
        raise ValueError("Invalid cached title")
    if not isinstance(item["relations"], list):
        raise ValueError("Invalid cached relations")
    for relation in item["relations"]:
        if relation.keys() - {"kind", "direction", "doi"} or (
                relation.get("direction") not in ("updates", "updated_by") and relation["kind"] not in VERSION_FIELDS):
            raise ValueError("Unknown cached relation")
        if not re.fullmatch("[a-z-]{1,64}", relation["kind"]) or doi_value(relation["doi"]) != relation["doi"]:
            raise ValueError("Invalid cached relation")


def replay(request, cache):
    """Check an explicit local receipt. This detects drift but cannot authenticate the author."""
    plan = prepare(request)
    result = cache["result"]
    if (type(cache["format"]) is not int or cache["format"] != 1 or digest(result) != cache["sha256"]
            or digest(result["request"]) != digest(plan)):
        raise ValueError("Cache differs from the requested search or its saved digest")
    if result.keys() - {"request", "date", "stop", "failure", "pages"}:
        raise ValueError("Unexpected cached search fields")
    if date_field(result, "date", "Cache") > datetime.now(timezone.utc).date().isoformat():
        raise ValueError("Future cache date")
    pages = result["pages"]
    if (result["stop"] not in ("reported_total", "inconsistent_total", "page_limit", "total_changed",
                               "short_page", "missing_or_repeated_cursor", "blocked")
            or not isinstance(pages, list) or len(pages) > plan["pages"] or not pages and "failure" not in result):
        raise ValueError("Invalid cached coverage")
    if (result["stop"] == "blocked") != ("failure" in result):
        raise ValueError("Inconsistent failure state")
    if "failure" in result:
        entry = result["failure"]
        if (set(entry) != {"page", "events"} or entry["page"] != len(pages) + 1
                or entry["page"] > plan["pages"]):
            raise ValueError("Invalid failed page")
        check_events(entry["events"])
    for number, page in enumerate(pages, 1):
        if (set(page) != {"page", "returned", "hits", "records", "events"} or page["page"] != number
                or not isinstance(page["records"], list) or type(page["returned"]) is not int
                or type(page["hits"]) is not int
                or not len(page["records"]) <= page["returned"] <= min(page["hits"], plan["page_size"])):
            raise ValueError("Invalid cached page")
        check_events(page["events"])
        if page["events"][-1] != "http_200":
            raise ValueError("Missing successful response")
        for item in page["records"]:
            check_record(item)
    return result
