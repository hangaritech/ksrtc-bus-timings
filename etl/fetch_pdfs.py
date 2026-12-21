#!/usr/bin/env python3
"""
Scrape and download all official Karnataka RTC bus-station-wise timetable PDFs:
  - KSRTC  : https://ksrtc.karnataka.gov.in/new-page/Bus%20station%20wise%20services/en
  - NWKRTC : https://nwkrtc.karnataka.gov.in/52/Bus%20Time%20Table/en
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

SOURCES = [
    {
        "corporation": "KSRTC",
        "index_url": "https://ksrtc.karnataka.gov.in/new-page/Bus%20station%20wise%20services/en",
        "prefix": "",
    },
    {
        "corporation": "NWKRTC",
        "index_url": "https://nwkrtc.karnataka.gov.in/52/Bus%20Time%20Table/en",
        "prefix": "NWKRTC_",
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

EXCLUDE_KEYWORDS = [
    "/rti/",
    "rti%20act",
    "4%281%29",
    "4(1)",
    "cc_179",
    "casual",
    "chartered",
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


def fetch_source_links(source):
    corp = source["corporation"]
    index_url = source["index_url"]
    req = urllib.request.Request(index_url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    seen = set()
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
        if corp == "NWKRTC" and "time" not in href_lower:
            continue

        full_url = urllib.parse.urljoin(index_url, raw_href)
        parsed = urllib.parse.urlsplit(full_url)
        safe_path = urllib.parse.quote(urllib.parse.unquote(parsed.path), safe="/:@!$&'()*+,;=-._~")
        full_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, safe_path, parsed.query, parsed.fragment))

        key = (corp, label.upper(), full_url)
        if key in seen:
            continue
        seen.add(key)

        entries.append(
            {
                "corporation": corp,
                "prefix": source["prefix"],
                "label": label,
                "url": full_url,
            }
        )

    return entries


def sanitize_filename(idx, prefix, label, url):
    url_basename = os.path.basename(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", label.strip()).strip("_")
    if not stem:
        stem = Path(url_basename).stem
    return f"{idx:03d}_{prefix}{stem}.pdf"


def download_one(item):
    idx, entry = item
    corp = entry["corporation"]
    label = entry["label"]
    url = entry["url"]
    filename = sanitize_filename(idx, entry["prefix"], label, url)
    local_path = PDF_DIR / filename

    if local_path.exists() and local_path.stat().st_size > 1000:
        with open(local_path, "rb") as f:
            head = f.read(5)
        if head == b"%PDF-":
            return {
                "index": idx,
                "corporation": corp,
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
                    "corporation": corp,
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
        "corporation": corp,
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
    all_entries = []
    for src in SOURCES:
        print(f"Fetching {src['corporation']} PDF index from {src['index_url']}...")
        links = fetch_source_links(src)
        print(f"  Found {len(links)} {src['corporation']} timetable PDFs.")
        all_entries.extend(links)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for res in pool.map(download_one, enumerate(all_entries, start=1)):
            results.append(res)
            if res["status"] == "failed":
                print(f"  [FAIL] #{res['index']:03d} [{res['corporation']}] {res['label']}: {res['error']}")
            elif res["index"] % 30 == 0 or res["index"] == len(all_entries):
                print(
                    f"  [{res['status'].upper()}] Progress: {res['index']}/{len(all_entries)} "
                    f"({res['corporation']} - {res['label']})"
                )

    manifest = {
        "sources": [s["index_url"] for s in SOURCES],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "total_links": len(all_entries),
        "downloaded": sum(1 for r in results if r["status"] in ("downloaded", "cached")),
        "failed": sum(1 for r in results if r["status"] == "failed"),
        "files": results,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDone! {manifest['downloaded']}/{manifest['total_links']} PDFs ready, {manifest['failed']} failed.")
    print(f"Manifest saved to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
