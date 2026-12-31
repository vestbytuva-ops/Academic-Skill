"""Opt-in scholarly metadata transport with fixed endpoints and bounded retry behavior."""
from http.client import HTTPException
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from doioppslag import MAX_BYTES, TIMEOUT, NoRedirect
from forskningsdata import distinct_fields, invalid_constant
from scholarly_index import endpoint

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
