from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from .profiles import slugify


OFFICIAL_DOMAINS = (
    "sciencedirect.com",
    "elsevier.com",
    "springer.com",
    "springernature.com",
    "nature.com",
    "wiley.com",
    "tandfonline.com",
    "mdpi.com",
    "frontiersin.org",
    "acs.org",
    "pubs.acs.org",
    "rsc.org",
    "iopscience.iop.org",
    "sagepub.com",
    "ieee.org",
    "emerald.com",
    "oup.com",
    "cambridge.org",
    "degruyter.com",
    "plos.org",
    "bmj.com",
    "thelancet.com",
)


@dataclass(slots=True)
class GuideDiscoveryResult:
    journal: str
    source: str | None
    text: str
    attempted: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def found(self) -> bool:
        return bool(self.source and self.text)


def discover_author_guide(journal: str, max_candidates: int = 8) -> GuideDiscoveryResult:
    """Find and fetch a likely official author guide for a journal name."""

    result = GuideDiscoveryResult(journal=journal, source=None, text="")
    candidates = _direct_candidates(journal)
    candidates.extend(_search_candidates(journal, result))

    seen: set[str] = set()
    for url in candidates:
        if url in seen:
            continue
        seen.add(url)
        if not _is_official_url(url):
            continue
        result.attempted.append(url)
        try:
            text = fetch_url_text(url)
        except Exception as exc:
            result.errors.append(f"{url}: {exc}")
            continue
        if _looks_like_author_guide(text):
            result.source = url
            result.text = text
            return result
        result.errors.append(f"{url}: fetched but did not look like an author guide")
        if len(result.attempted) >= max_candidates:
            break

    return result


def fetch_url_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "journal-submission-preflight/0.1 (+https://github.com/)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        content_type = response.headers.get("content-type", "")
        raw = response.read()
    encoding = _encoding_from_content_type(content_type) or "utf-8"
    text = raw.decode(encoding, errors="ignore")
    return _html_to_text(text)


def _direct_candidates(journal: str) -> list[str]:
    slug = slugify(journal)
    return [
        f"https://www.sciencedirect.com/journal/{slug}/publish/guide-for-authors",
        f"https://www.elsevier.com/journals/{slug}/guide-for-authors",
    ]


def _search_candidates(journal: str, result: GuideDiscoveryResult) -> list[str]:
    query = urllib.parse.urlencode(
        {"q": f"{journal} guide for authors author guidelines"}
    )
    search_url = f"https://duckduckgo.com/html/?{query}"
    result.attempted.append(search_url)
    try:
        html_text = _fetch_raw(search_url)
    except Exception as exc:
        result.errors.append(f"{search_url}: {exc}")
        return []
    return _extract_links(html_text)


def _fetch_raw(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "journal-submission-preflight/0.1"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")


def _extract_links(page: str) -> list[str]:
    links: list[str] = []
    for match in re.finditer(r'href=["\']([^"\']+)["\']', page, re.I):
        url = html.unescape(match.group(1))
        if "uddg=" in url:
            parsed = urllib.parse.urlparse(url)
            query = urllib.parse.parse_qs(parsed.query)
            if query.get("uddg"):
                url = query["uddg"][0]
        if url.startswith("//"):
            url = "https:" + url
        if url.startswith("http"):
            links.append(url)
    return links


def _is_official_url(url: str) -> bool:
    host = urllib.parse.urlparse(url).netloc.lower()
    return any(host == domain or host.endswith("." + domain) for domain in OFFICIAL_DOMAINS)


def _looks_like_author_guide(text: str) -> bool:
    lower = text.lower()
    guide_markers = (
        "guide for authors",
        "instructions for authors",
        "author guidelines",
        "guide to authors",
        "submission guidelines",
    )
    requirement_markers = ("abstract", "references", "figures", "keywords", "manuscript")
    return any(marker in lower for marker in guide_markers) and sum(
        marker in lower for marker in requirement_markers
    ) >= 2


def _encoding_from_content_type(content_type: str) -> str | None:
    match = re.search(r"charset=([\w\-]+)", content_type, re.I)
    return match.group(1) if match else None


def _html_to_text(page: str) -> str:
    page = re.sub(r"(?is)<script.*?>.*?</script>", " ", page)
    page = re.sub(r"(?is)<style.*?>.*?</style>", " ", page)
    page = re.sub(r"(?s)<[^>]+>", " ", page)
    page = html.unescape(page)
    return re.sub(r"\s+", " ", page).strip()
