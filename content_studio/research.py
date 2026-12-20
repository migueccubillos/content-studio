"""Download search hits and extract readable text, so later agents check claims against the page itself."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urldefrag, urlparse

import httpx
import trafilatura
from langsmith import traceable

from content_studio import config

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ContentStudio/1.0; student project)"}
MAX_BYTES = 3_000_000
MIN_CHARS = 600
MAX_PER_DOMAIN = 3


def dedupe(hits: list[dict]) -> list[dict]:
    """Best hits of every search first, no repeated URLs, and no website filling the corpus."""
    seen: set[str] = set()
    per_domain: dict[str, int] = {}
    out = []
    for h in sorted(hits, key=lambda h: h.get("rank", 0)):      # stable sort: takes turns between searches
        url = urldefrag(h["url"]).url.rstrip("/")
        domain = urlparse(url).netloc.removeprefix("www.")
        if url in seen or per_domain.get(domain, 0) >= MAX_PER_DOMAIN:
            continue
        seen.add(url)
        per_domain[domain] = per_domain.get(domain, 0) + 1
        out.append({**h, "url": url})
    return out


def fetch(hit: dict) -> dict | None:
    """Return the hit with its main text, or None if the page is unusable."""
    try:
        with httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True) as client:
            r = client.get(hit["url"])
        if r.status_code != 200 or "html" not in r.headers.get("content-type", "") or len(r.content) > MAX_BYTES:
            return None
        text = trafilatura.extract(r.text, url=hit["url"], include_comments=False, include_tables=True) or ""
    except Exception as e:                            # one broken page must not stop the run
        print(f"  skipped {hit['url']}: {type(e).__name__}")
        return None
    if len(text) < MIN_CHARS:
        return None
    return {**hit, "text": text[: config.SOURCE_CHARS]}


@traceable(run_type="tool", name="download_pages")
def download(hits: list[dict]) -> list[dict]:
    candidates = dedupe(hits)[: config.MAX_CANDIDATES]
    with ThreadPoolExecutor(max_workers=6) as pool:
        return [page for page in pool.map(fetch, candidates) if page]
