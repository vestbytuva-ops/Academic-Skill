"""Optional DOI lookups. Only normalized DOI paths go to the selected registry."""

import json
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from doidata import PROVIDERS
from forskningsdata import distinct_fields, invalid_constant
from sjekk_referanser import doi_key

ENDPOINTS = {
    "crossref": "https://api.crossref.org/works/",
    "openalex": "https://api.openalex.org/works/https://doi.org/",
}
USER_AGENT = "Academic-Skill/4 (+https://github.com/vestbytuva-ops/Academic-Skill)"
MAX_BYTES = 4 * 1024 * 1024
TIMEOUT = 12


class NoRedirect(HTTPRedirectHandler):
    """Do not forward a DOI request to a publisher or change the selected host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def lookup_allowed(key):
    """Apply the same conservative syntax check to the local plan and the GET."""
    if not key or doi_key(key) != key or any(char in key for char in "?#%\\"):
        return False
    return all(part not in ("", ".", "..") for part in key.split("/"))


def request_for(provider, key):
    """Return a GET only for the chosen registry and an eligible DOI."""
    if provider not in ENDPOINTS:
        raise ValueError("Unknown DOI registry")
    if not lookup_allowed(key):
        return None
    url = ENDPOINTS[provider] + quote(key, safe="/")
    return Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})


def lookup(provider, key):
    """Return a matching Work or a short inconclusive status. Never print the response."""
    request = request_for(provider, key)
    if not request:
        return "manual_doi"
    try:
        with build_opener(NoRedirect()).open(request, timeout=TIMEOUT) as response:
            if response.status != 200:
                return "unexpected_status"
            content = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        exc.close()
        if 300 <= exc.code < 400:
            return "redirect"
        if exc.code in (401, 403):
            return "access_denied"
        return {404: "not_found", 429: "rate_limited"}.get(exc.code, "service_error")
    except TimeoutError:
        return "timeout"
    except (OSError, HTTPException):
        return "unavailable"
    if len(content) > MAX_BYTES:
        return "large_response"
    try:
        data = json.loads(content.decode("utf-8-sig"), object_pairs_hook=distinct_fields,
                          parse_constant=invalid_constant)
        work = PROVIDERS[provider](data)
    except (ValueError, RecursionError):
        return "invalid_response"
    return work if work.doi == key else "other_doi"


def fetch(provider, keys):
    """One serial request per unique DOI. Stop a batch on access or service errors."""
    results = {}
    stopped = False
    for key in dict.fromkeys(keys):
        if stopped:
            results[key] = "skipped_after_error"
            continue
        if results:
            time.sleep(0.25)
        result = results[key] = lookup(provider, key)
        if result in ("access_denied", "rate_limited", "service_error", "timeout", "unavailable"):
            stopped = True
    return results
