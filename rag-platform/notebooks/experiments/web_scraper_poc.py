"""
Web scraping POC: a polite, incremental, async crawler that feeds a RAG ingestion pipeline.

What it shows (each maps to a production concern):
  - Frontier + dedup          : asyncio queue, normalized URLs, seen-set
  - Politeness                : robots.txt, per-host rate limit, identifying User-Agent
  - Resilience                : retries with exponential backoff + jitter, honors Retry-After
  - Incremental re-crawl      : conditional GET (ETag / Last-Modified) + content hash
  - Stable identity           : doc_id = sha256(canonical URL), never a random uuid
  - Layered storage           : bronze (raw gzipped HTML) -> silver (clean JSONL) + SQLite manifest

Usage:
  python scraper_poc.py --seed https://example.com/ --max-pages 50 --concurrency 5 --delay 1.0
"""
from __future__ import annotations

import argparse
import asyncio
import gzip
import hashlib
import json
import logging
import random
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

USER_AGENT = "KDP-ScraperPOC/0.1 (+mailto:you@example.com)"
log = logging.getLogger("scraper")

# ---------------------------------------------------------------- URL helpers
def normalize_url(url: str) -> str:
    """Canonical form for dedup: drop fragment, lowercase scheme/host,
    strip default ports and trailing slash."""
    url, _ = urldefrag(url)
    p = urlparse(url)
    netloc = p.hostname.lower() if p.hostname else ""
    if p.port and not ((p.scheme == "http" and p.port == 80) or
                       (p.scheme == "https" and p.port == 443)):
        netloc += f":{p.port}"
    path = p.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return urlunparse((p.scheme.lower(), netloc, path, "", p.query, ""))


def sha256(s: str | bytes) -> str:
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


# ---------------------------------------------------------------- storage
class Store:
    """Bronze = raw HTML, Silver = extracted records, Manifest = crawl state (SQLite)."""

    def __init__(self, root: Path):
        self.bronze = root / "bronze"
        self.silver = root / "silver"
        self.bronze.mkdir(parents=True, exist_ok=True)
        self.silver.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(root / "manifest.db")
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS pages(
                doc_id TEXT PRIMARY KEY, url TEXT, status INTEGER, etag TEXT, last_modified TEXT,
                content_hash TEXT, fetched_at REAL, version INTEGER DEFAULT 1)"""
        )
        self.db.commit()

    def get(self, doc_id: str) -> dict | None:
        row = self.db.execute(
            "SELECT etag, last_modified, content_hash, version FROM pages WHERE doc_id=?", (doc_id,)
        ).fetchone()
        return
        dict(zip(("etag", "last_modified", "content_hash", "version"),
                 row, strict=False))if row else None

    def latest_raw(self, doc_id: str) -> bytes | None:
        rec = self.get(doc_id)
        if not rec:
            return None
        path = self.bronze / f"{doc_id}.v{rec['version']}.html.gz"
        return gzip.decompress(path.read_bytes()) if path.exists() else None

    def touch(self, doc_id: str) -> None:
        self.db.execute("UPDATE pages SET fetched_at=? WHERE doc_id=?", (time.time(), doc_id))
        self.db.commit()

    def save(self, doc_id: str, url: str, status: int,
             headers: httpx.Headers, html: bytes, record: dict) -> str:
        prev = self.get(doc_id)
        chash = record["content_hash"]
        if prev and prev["content_hash"] == chash:
            self.touch(doc_id)
            return "unchanged"
        version = (prev["version"] + 1) if prev else 1
        record["version"] = version
        (self.bronze / f"{doc_id}.v{version}.html.gz").write_bytes(gzip.compress(html))
        with open(self.silver / "pages.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.db.execute(
            "INSERT OR REPLACE INTO pages VALUES (?,?,?,?,?,?,?,?)",
            (doc_id, url, status, headers.get("etag"), headers.get("last-modified"),
             chash, time.time(), version),
        )
        self.db.commit()
        return "changed" if prev else "new"


# ---------------------------------------------------------------- extraction
def extract(url: str, html: bytes) -> tuple[dict, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    canonical = soup.find("link", rel="canonical")
    canonical_href = canonical.get("href") if canonical else None
    canonical_url = normalize_url(
        urljoin(url, canonical_href)) if isinstance(canonical_href, str) else url

    links = [
        urljoin(url, href)
        for a in soup.find_all("a", href=True)
        if isinstance((href := a.get("href")), str)
    ]
    robots_tag = soup.find("meta", attrs={"name": "robots"})
    robots_content = robots_tag.get("content", "") if robots_tag else ""
    robots_meta = robots_content.lower() if isinstance(robots_content, str) else ""

    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = "\n".join(line.strip() for line in main.get_text("\n").splitlines() if line.strip())

    record = {
        "doc_id": sha256(canonical_url),
        "url": canonical_url,
        "title": (soup.title.string or "").strip() if soup.title else "",
        "headings": [h.get_text(strip=True) for h in main.find_all(["h1", "h2", "h3"])],
        "text": text,
        "content_hash": sha256(text),
        "fetched_at": time.time(),
        "source_type": "web",
    }
    if "nofollow" in robots_meta:
        links = []
    if "noindex" in robots_meta:
        record = {}
    return record, links


# ---------------------------------------------------------------- crawler
@dataclass
class Crawler:
    seeds: list[str]
    store: Store
    max_pages: int = 50
    concurrency: int = 5
    delay: float = 1.0          # min seconds between requests to the same host
    max_retries: int = 3
    allowed_hosts: set[str] = field(default_factory=set)

    def __post_init__(self):
        self.queue: asyncio.Queue[tuple[str, int]] = asyncio.Queue()
        self.seen: set[str] = set()
        self.robots: dict[str, RobotFileParser] = {}
        self.host_next_slot: dict[str, float] = {}
        self.host_locks: dict[str, asyncio.Lock] = {}
        self.stats = {"new": 0, "changed": 0, "unchanged": 0, "not_modified": 0,
                      "blocked": 0, "errors": 0, "skipped": 0}
        self.fetched = 0
        if not self.allowed_hosts:
            self.allowed_hosts = {urlparse(s).netloc.lower() for s in self.seeds}

    # -- politeness
    async def allowed(self, client: httpx.AsyncClient, url: str) -> bool:
        p = urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self.robots:
            rp = RobotFileParser()
            try:
                r = await client.get(base + "/robots.txt")
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except httpx.HTTPError:
                rp.parse([])
            self.robots[base] = rp
            crawl_delay = rp.crawl_delay(USER_AGENT)
            if crawl_delay:
                self.delay = max(self.delay, float(crawl_delay))
        return self.robots[base].can_fetch(USER_AGENT, url)

    async def wait_turn(self, host: str) -> None:
        lock = self.host_locks.setdefault(host, asyncio.Lock())
        async with lock:
            now = time.monotonic()
            slot = max(now, self.host_next_slot.get(host, 0))
            self.host_next_slot[host] = slot + self.delay
        await asyncio.sleep(max(0, slot - now))

    # -- fetching with retries + conditional GET
    async def fetch(self, client: httpx.AsyncClient,
                    url: str, prev: dict | None) -> httpx.Response | None:
        headers = {}
        if prev:
            if prev.get("etag"):
                headers["If-None-Match"] = prev["etag"]
            if prev.get("last_modified"):
                headers["If-Modified-Since"] = prev["last_modified"]
        host = urlparse(url).netloc
        for attempt in range(self.max_retries + 1):
            await self.wait_turn(host)
            try:
                r = await client.get(url, headers=headers)
            except httpx.HTTPError as e:
                log.warning("network error %s (%s), attempt %d", url, e, attempt)
            else:
                if r.status_code not in (429, 500, 502, 503, 504):
                    return r
                retry_after = r.headers.get("retry-after")
                if retry_after and retry_after.isdigit():
                    await asyncio.sleep(int(retry_after))
                    continue
            await asyncio.sleep((2 ** attempt) + random.random())  # backoff + jitter
        return None

    def enqueue(self, url: str, depth: int) -> None:
        url = normalize_url(url)
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc.lower() not in self.allowed_hosts:
            return
        if url in self.seen or len(self.seen) >= self.max_pages:
            return
        self.seen.add(url)
        self.queue.put_nowait((url, depth))

    async def worker(self, client: httpx.AsyncClient, max_depth: int) -> None:
        while True:
            url, depth = await self.queue.get()
            try:
                await self.process(client, url, depth, max_depth)
            except Exception:
                self.stats["errors"] += 1
                log.exception("failed %s", url)
            finally:
                self.queue.task_done()

    async def process(self, client: httpx.AsyncClient, url: str,
                      depth: int, max_depth: int) -> None:
        if not await self.allowed(client, url):
            self.stats["blocked"] += 1
            log.info("robots.txt blocks %s", url)
            return
        prev = self.store.get(sha256(url))
        r = await self.fetch(client, url, prev)
        self.fetched += 1
        if r is None:
            self.stats["errors"] += 1
            return
        if r.status_code == 304:
            self.stats["not_modified"] += 1
            self.store.touch(sha256(url))
            log.info("304 not modified %s", url)
            # page unchanged, but its children may have changed
            raw = self.store.latest_raw(sha256(url))

            if raw and depth < max_depth:
                for link in extract(url, raw)[1]:
                    self.enqueue(link, depth + 1)
            return
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
            self.stats["skipped"] += 1
            return
        record, links = extract(str(r.url), r.content)
        if record:
            outcome = self.store.save(record["doc_id"], record["url"],
                                      r.status_code, r.headers, r.content, record)
            self.stats[outcome] += 1
            log.info("%-9s %s", outcome, url)
        if depth < max_depth:
            for link in links:
                self.enqueue(link, depth + 1)

    async def run(self, max_depth: int = 3) -> dict:
        limits = httpx.Limits(max_connections=self.concurrency)
        async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, follow_redirects=True,
                                     timeout=15, limits=limits) as client:
            for s in self.seeds:
                self.enqueue(s, 0)
            workers = [asyncio.create_task(self.worker(client, max_depth))
                       for _ in range(self.concurrency)]
            await self.queue.join()
            for w in workers:
                w.cancel()
        return self.stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", action="append", required=True, help="start URL (repeatable)")
    ap.add_argument("--out", default="crawl_data")
    ap.add_argument("--max-pages", type=int, default=50)
    ap.add_argument("--max-depth", type=int, default=3)
    ap.add_argument("--concurrency", type=int, default=5)
    ap.add_argument("--delay", type=float, default=1.0)
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    crawler = Crawler(seeds=args.seed, store=Store(Path(args.out)), max_pages=args.max_pages,
                      concurrency=args.concurrency, delay=args.delay)
    t0 = time.time()
    stats = asyncio.run(crawler.run(args.max_depth))
    print(json.dumps({"pages_fetched": crawler.fetched, "seconds": round(time.time() - t0, 2),
                    **stats}, indent=2))


if __name__ == "__main__":
    main()
