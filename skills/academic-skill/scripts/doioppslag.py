"""Optional DOI lookups. Only normalized DOI paths go to the selected registry."""

from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request

from sjekk_referanser import doi_key

ENDPOINTS = {
    "crossref": "https://api.crossref.org/works/",
    "openalex": "https://api.openalex.org/works/https://doi.org/",
}
USER_AGENT = "Academic-Skill/4 (+https://github.com/vestbytuva-ops/Academic-Skill)"


class NoRedirect(HTTPRedirectHandler):
    """Do not forward a DOI request to a publisher or change the selected host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_for(provider, key):
    """Return a GET for a conservative subset of DOI syntax, or keep it for manual review."""
    if provider not in ENDPOINTS:
        raise ValueError("Unknown DOI registry")
    if not key or doi_key(key) != key or any(char in key for char in "?#%\\"):
        return None
    if any(part in ("", ".", "..") for part in key.split("/")):
        return None
    url = ENDPOINTS[provider] + quote(key, safe="/")
    return Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
