#!/usr/bin/env python3
"""Check every outbound link in the site. Requires network; run manually.

Usage:
    python3 tools/check_links.py
"""

from __future__ import annotations

import re
import threading
import time
import sys
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html"]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; homepage-linkcheck/1.0)"}

# Hosts that reject automated requests but serve fine in a browser. Reported, not failed.
# openreview.net answers every programmatic request with a Cloudflare challenge page.
KNOWN_BOT_BLOCKERS = ("linkedin.com", "koreascience.kr", "openreview.net")

# The site's own URL 404s until the first push to GitHub Pages. Reported, not failed.
SELF_ORIGIN = "https://dltmddbs100.github.io"

# rel="preconnect" / rel="dns-prefetch" name an origin to warm up, not a document to
# fetch; requesting the bare origin legitimately 404s. Skip them entirely.
HINT_RELS = ("preconnect", "dns-prefetch", "prefetch", "preload")


def collect() -> list[str]:
    urls = set()
    for page in PAGES:
        html = (ROOT / page).read_text(encoding="utf-8")
        for tag in re.finditer(r"<[^>]+>", html):
            text = tag.group(0)
            rel = re.search(r'rel="([^"]*)"', text)
            if rel and any(hint in rel.group(1) for hint in HINT_RELS):
                continue
            for match in re.finditer(r'(?:src|href)="(https?://[^"]+)"', text):
                urls.add(unescape(match.group(1)))
    return sorted(urls)


# aclanthology.org drops connections when several requests land at once, and this site
# links it 13 times. Serialise per host with a minimum gap so throttling never looks
# like a broken link.
MIN_GAP_SECONDS = 2.5
_host_locks: dict[str, threading.Lock] = {}
_host_last: dict[str, float] = {}
_registry_lock = threading.Lock()


def host_of(url: str) -> str:
    return urlparse(url).netloc


def wait_turn(host: str) -> None:
    with _registry_lock:
        lock = _host_locks.setdefault(host, threading.Lock())
    with lock:
        gap = time.monotonic() - _host_last.get(host, 0.0)
        if gap < MIN_GAP_SECONDS:
            time.sleep(MIN_GAP_SECONDS - gap)
        _host_last[host] = time.monotonic()


def probe(url: str) -> int:
    wait_turn(host_of(url))
    response = requests.head(url, timeout=20, allow_redirects=True, headers=HEADERS)
    if response.status_code >= 400:
        # Some hosts reject HEAD; confirm with GET before reporting a failure.
        response = requests.get(url, timeout=30, allow_redirects=True, headers=HEADERS)
    return response.status_code


def check(url: str) -> tuple[str, int | str]:
    """Probe a URL, retrying with backoff.

    Checking in parallel makes hosts like aclanthology.org drop connections or throttle;
    a single attempt reports those as failures even though the link is fine. Retrying
    with backoff removes that noise.
    """
    last: int | str = "ERROR Unknown"
    for attempt in range(3):
        try:
            status = probe(url)
            if status < 400:
                return url, status
            last = status
        except Exception as exc:  # noqa: BLE001
            last = f"ERROR {type(exc).__name__}"
        time.sleep(3 * (attempt + 1))
    return url, last


def main() -> int:
    urls = collect()
    print(f"checking {len(urls)} outbound links\n")
    failures = []
    tolerated = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for url, status in pool.map(check, urls):
            ok = isinstance(status, int) and status < 400
            if ok:
                label = "ok "
            elif any(host in url for host in KNOWN_BOT_BLOCKERS) or url.startswith(SELF_ORIGIN):
                label = "hmm"
                tolerated.append((url, status))
            else:
                label = "BAD"
                failures.append((url, status))
            print(f"  {label} {status:>6}  {url}")

    print()
    if tolerated:
        print(f"{len(tolerated)} known-tolerable link(s) — verify in a browser if unsure:")
        for url, status in tolerated:
            print(f"  {status}  {url}")
        print()
    if failures:
        print(f"{len(failures)} link(s) need attention:")
        for url, status in failures:
            print(f"  {status}  {url}")
        return 1
    print("all links OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
