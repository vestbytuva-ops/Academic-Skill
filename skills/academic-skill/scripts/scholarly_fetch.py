"""Opt-in scholarly metadata transport with fixed endpoints and bounded retry behavior."""
from datetime import datetime, timezone
from http.client import HTTPException
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from doioppslag import MAX_BYTES, TIMEOUT, NoRedirect
from forskningsdata import distinct_fields, invalid_constant
from scholarly_index import EDGES, endpoint, parse_page, prepare, query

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
