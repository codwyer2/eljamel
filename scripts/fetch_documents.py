#!/usr/bin/env python3
"""Crawl eljamelinquiry.scot and download every published file (transcripts,
key documents, evidence library items) not already in the repository.

Files are recorded in manifest.json keyed by source URL, so each file is
downloaded once. Re-running only fetches new uploads.
"""
import hashlib
import json
import re
import sys
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urljoin, urldefrag, urlparse

import requests
from bs4 import BeautifulSoup

BASE = "https://www.eljamelinquiry.scot"
HOSTS = {"www.eljamelinquiry.scot", "eljamelinquiry.scot"}
SEEDS = [
    "/",
    "/hearings",
    "/hearings/upcoming-hearings",
    "/hearings/hearings-timetable",
    "/hearings/hearings-timetable-archive",
    "/key-documents",
    "/evidence-library",
    "/evidence",
    "/news",
    "/sitemap",
]
# Only crawl HTML pages under these sections.
CRAWL_PREFIXES = ("/hearings", "/key-documents", "/evidence", "/news", "/node", "/sitemap", "/about")
FILE_PREFIX = "/sites/default/files/"
MAX_PAGES = 3000
DELAY = 0.5

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest.json"

session = requests.Session()
session.headers["User-Agent"] = "eljamel-archive/1.0 (+https://github.com/codwyer2/eljamel)"


def norm(url):
    url, _ = urldefrag(url)
    p = urlparse(url)
    if p.netloc and p.netloc not in HOSTS:
        return None
    path = p.path.rstrip("/") or "/"
    q = f"?{p.query}" if p.query else ""
    return f"{BASE}{path}{q}"


def category(file_url, source_page):
    name = unquote(urlparse(file_url).path.rsplit("/", 1)[-1]).lower()
    src = urlparse(source_page).path
    if "transcript" in name:
        return "transcripts"
    if src.startswith("/hearings"):
        return "documents/hearings"
    if src.startswith("/key-documents"):
        return "documents/key-documents"
    if src.startswith("/evidence"):
        return "documents/evidence-library"
    if src.startswith("/news"):
        return "documents/news"
    return "documents/other"


def safe_name(file_url):
    name = unquote(urlparse(file_url).path.rsplit("/", 1)[-1])
    name = re.sub(r"[–—]", "-", name)
    name = re.sub(r"[^\w.\- ()&,']", "_", name)
    return re.sub(r"\s+", " ", name).strip()


def crawl():
    seen, files = set(), {}
    queue = deque(norm(BASE + s) for s in SEEDS)
    while queue and len(seen) < MAX_PAGES:
        url = queue.popleft()
        if url in seen:
            continue
        seen.add(url)
        try:
            r = session.get(url, timeout=30)
        except requests.RequestException as e:
            print(f"! {url}: {e}", file=sys.stderr)
            continue
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            u = norm(urljoin(url, a["href"]))
            if not u:
                continue
            path = urlparse(u).path
            if path.startswith(FILE_PREFIX):
                files.setdefault(u, {"source_page": url, "link_text": a.get_text(" ", strip=True)})
            elif path.startswith(CRAWL_PREFIXES) and u not in seen:
                queue.append(u)
        time.sleep(DELAY)
    print(f"Crawled {len(seen)} pages, found {len(files)} file links")
    return files


def main():
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    found = crawl()
    added = []
    for url, meta in sorted(found.items()):
        if url in manifest:
            continue
        dest = ROOT / category(url, meta["source_page"]) / safe_name(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            r = session.get(url, timeout=120)
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"! download failed {url}: {e}", file=sys.stderr)
            continue
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() != hashlib.sha256(r.content).hexdigest():
            dest = dest.with_name(f"{dest.stem} ({hashlib.sha256(r.content).hexdigest()[:8]}){dest.suffix}")
        dest.write_bytes(r.content)
        manifest[url] = {
            "path": str(dest.relative_to(ROOT)),
            "source_page": meta["source_page"],
            "link_text": meta["link_text"],
            "sha256": hashlib.sha256(r.content).hexdigest(),
            "bytes": len(r.content),
            "last_modified": r.headers.get("last-modified"),
            "first_seen": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        added.append(manifest[url]["path"])
        print(f"+ {manifest[url]['path']}")
        time.sleep(DELAY)
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"Added {len(added)} new file(s)")
    out = ROOT / ".new_files.txt"
    out.write_text("\n".join(added) + ("\n" if added else ""))


if __name__ == "__main__":
    main()
