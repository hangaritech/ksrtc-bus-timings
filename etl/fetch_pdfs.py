#!/usr/bin/env python3
"""
Scrape and download all KSRTC Karnataka bus-station-wise timetable PDFs
from https://ksrtc.karnataka.gov.in/new-page/Bus%20station%20wise%20services/en
"""

import concurrent.futures
import json
import os
import re
import ssl
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PDF_DIR = DATA_DIR / "pdfs"
MANIFEST_PATH = DATA_DIR / "manifest.json"

INDEX_URL = "https://ksrtc.karnataka.gov.in/new-page/Bus%20station%20wise%20services/en"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

EXCLUDE_KEYWORDS = [
    "/rti/",
    "transfer",
    "mutual",
    "cancellation",
    "allocation",
    "manual",
    "faq",
    "holidayslist",
    "prajaseva",
    "coffee",
    "form191",
    "eng193",
    "eng18_1",
]


def make_ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


SSL_CTX = make_ssl_context()


def fetch_index_links():
    req = urllib.request.Request(INDEX_URL, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    seen_urls = set()
    entries = []
    pattern = re.compile(
        r'<a\s+[^>]*href=[\'"]([^\'"]+\.pdf[^\'"]*)[\'"][^>]*>(.*?)</a>',
        re.S | re.I,
    )
    for m in pattern.finditer(html):
        raw_href = m.group(1).strip()
        raw_text = re.sub(r"<[^>]+>", " ", m.group(2))
        label = re.sub(r"\s+", " ", raw_text).strip()
        if not label:
            continue

        href_lower = raw_href.lower()
        if any(k in href_lower for k in EXCLUDE_KEYWORDS):
            continue

        full_url = urllib.parse.urljoin(INDEX_URL, raw_href)
        # Properly percent-encode spaces/special chars in path while preserving existing %XX
        parsed = urllib.parse.urlsplit(full_url)
        safe_path = urllib.parse.quote(urllib.parse.unquote(parsed.path), safe="/:@!$&'()*+,;=-._~")
        full_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, safe_path, parsed.query, parsed.fragment))

        # Deduplicate by (label, url) — keep if same URL has distinct label? Better deduplicate by URL + label
        key = (label.upper(), full_url)
        if key in seen_urls:
            continue
        seen_urls.add(key)

        entries.append({"label": label, "url": full_url})

    return entries


def sanitize_filename(idx, label, url):
    url_basename = os.path.basename(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", label.strip()).strip("_")
    if not stem:
        stem = Path(url_basename).stem
    return f"{idx:03d}_{stem}.pdf"


def download_one(item):
    idx, entry = item
    label = entry["label"]
    url = entry["url"]
    filename = sanitize_filename(idx, label, url)
    local_path = PDF_DIR / filename

    if local_path.exists() and local_path.stat().st_size > 1000:
        with open(local_path, "rb") as f:
            head = f.read(5)
        if head == b"%PDF-":
            return {
                "index": idx,
                "label": label,
                "url": url,
                "filename": filename,
                "local_path": str(local_path),
                "size_bytes": local_path.stat().st_size,
                "status": "cached",
                "error": None,
            }

    last_err = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
                data = resp.read()
                if not data.startswith(b"%PDF-"):
                    raise ValueError(f"Response is not a valid PDF (starts with {data[:20]!r})")
                local_path.write_bytes(data)
                return {
                    "index": idx,
                    "label": label,
                    "url": url,
                    "filename": filename,
                    "local_path": str(local_path),
                    "size_bytes": len(data),
                    "status": "downloaded",
                    "error": None,
                }
        except Exception as e:
            last_err = str(e)
            time.sleep(1.0 * attempt)

    return {
        "index": idx,
        "label": label,
        "url": url,
        "filename": filename,
        "local_path": str(local_path),
        "size_bytes": 0,
        "status": "failed",
        "error": last_err,
    }


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Fetching KSRTC Bus Station PDF index from {INDEX_URL}...")
    entries = fetch_index_links()
    print(f"Found {len(entries)} timetable PDF links.")

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for res in pool.map(download_one, enumerate(entries, start=1)):
            results.append(res)
            status_tag = res["status"].upper()
            if res["status"] == "failed":
                print(f"  [FAIL] #{res['index']:03d} {res['label']}: {res['error']}")
            elif res["index"] % 25 == 0 or res["index"] == len(entries):
                print(f"  [{status_tag}] Progress: {res['index']}/{len(entries)} ({res['label']})")

    manifest = {
        "source_url": INDEX_URL,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "total_links": len(entries),
        "downloaded": sum(1 for r in results if r["status"] in ("downloaded", "cached")),
        "failed": sum(1 for r in results if r["status"] == "failed"),
        "files": results,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDone! {manifest['downloaded']}/{manifest['total_links']} PDFs ready, {manifest['failed']} failed.")
    print(f"Manifest saved to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
