#!/usr/bin/env python3
"""
Build the SQLite database (data/ksrtc.db) with FTS5 full-text search index
from data/parsed_schedules.json.
"""

import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PARSED_PATH = DATA_DIR / "parsed_schedules.json"
DB_PATH = DATA_DIR / "ksrtc.db"

SCHEMA_SQL = """
DROP TABLE IF EXISTS schedules_fts;
DROP TABLE IF EXISTS bus_schedules;
DROP TABLE IF EXISTS bus_stations;

CREATE TABLE bus_stations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  corporation TEXT NOT NULL DEFAULT 'KSRTC',
  name TEXT NOT NULL,
  normalized_name TEXT NOT NULL,
  header_title TEXT,
  division TEXT,
  contact_phone TEXT,
  pdf_url TEXT NOT NULL,
  pdf_filename TEXT NOT NULL UNIQUE,
  parse_status TEXT NOT NULL,
  parse_method TEXT NOT NULL,
  row_count INTEGER DEFAULT 0,
  last_synced_at TEXT NOT NULL
);

CREATE TABLE bus_schedules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  corporation TEXT NOT NULL DEFAULT 'KSRTC',
  station_id INTEGER NOT NULL REFERENCES bus_stations(id),
  bus_station TEXT NOT NULL,
  bus_station_norm TEXT NOT NULL,
  sl_no TEXT,
  from_place TEXT NOT NULL,
  from_norm TEXT NOT NULL,
  to_place TEXT NOT NULL,
  to_norm TEXT NOT NULL,
  via_places TEXT,
  via_norm TEXT,
  service_type TEXT,
  service_category TEXT,
  departure_time TEXT NOT NULL,
  departure_minutes INTEGER NOT NULL
);

CREATE INDEX idx_sched_corp ON bus_schedules(corporation);
CREATE INDEX idx_sched_station_id ON bus_schedules(station_id);
CREATE INDEX idx_sched_station_norm ON bus_schedules(bus_station_norm);
CREATE INDEX idx_sched_from_norm ON bus_schedules(from_norm);
CREATE INDEX idx_sched_to_norm ON bus_schedules(to_norm);
CREATE INDEX idx_sched_service_cat ON bus_schedules(service_category);
CREATE INDEX idx_sched_dep_min ON bus_schedules(departure_minutes);

CREATE VIRTUAL TABLE schedules_fts USING fts5(
  bus_station,
  from_place,
  to_place,
  via_places,
  service_type,
  service_category,
  content='bus_schedules',
  content_rowid='id'
);
"""


def enrich_missing_via(schedules):
    """
    Cross-enrich rows that lack a Via column (common in NWKRTC PDFs like YLP.pdf & SRS.pdf)
    using the most frequent known via_places for the same (from_norm, to_norm) route
    (or its reverse direction if no forward entry has via).
    """
    forward_counts = defaultdict(Counter)
    for r in schedules:
        vp = (r.get("via_places") or "").strip()
        vn = (r.get("via_norm") or "").strip()
        fn, tn = r.get("from_norm", ""), r.get("to_norm", "")
        if vp and vn and fn and tn and fn != tn:
            forward_counts[(fn, tn)][(vp, vn)] += 1

    best_forward = {pair: cnt.most_common(1)[0][0] for pair, cnt in forward_counts.items()}

    enriched = 0
    for r in schedules:
        if (r.get("via_places") or "").strip():
            continue
        fn, tn = r.get("from_norm", ""), r.get("to_norm", "")
        if not fn or not tn or fn == tn:
            continue
        match = best_forward.get((fn, tn))
        if match:
            r["via_places"], r["via_norm"] = match
            enriched += 1
        else:
            rev = best_forward.get((tn, fn))
            if rev:
                vp_rev, vn_rev = rev
                # Reverse the via stop order for the return direction
                r["via_places"] = " - ".join(reversed([p.strip() for p in vp_rev.replace(",", "-").split("-") if p.strip()]))
                r["via_norm"] = " | ".join(reversed([p.strip() for p in vn_rev.split("|") if p.strip()]))
                enriched += 1
    return enriched


def main():
    payload = json.loads(PARSED_PATH.read_text(encoding="utf-8"))
    stations = payload["stations"]
    schedules = payload["schedules"]
    synced_at = payload.get("generated_at") or datetime.now(timezone.utc).isoformat()

    enriched_count = enrich_missing_via(schedules)
    print(f"Cross-enriched missing Via stops on {enriched_count} schedules from matching routes.")

    tmp_db = DATA_DIR / "ksrtc.db.tmp"
    if tmp_db.exists():
        tmp_db.unlink()

    conn = sqlite3.connect(str(tmp_db))
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.executescript(SCHEMA_SQL)

    station_id_map = {}
    with conn:
        for s in stations:
            cur = conn.execute(
                """
                INSERT INTO bus_stations (
                  corporation, name, normalized_name, header_title, division, contact_phone,
                  pdf_url, pdf_filename, parse_status, parse_method, row_count, last_synced_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    s.get("corporation", "KSRTC"),
                    s["name"],
                    s["normalized_name"],
                    s.get("header_title"),
                    s.get("division"),
                    s.get("contact_phone"),
                    s["pdf_url"],
                    s["pdf_filename"],
                    s["parse_status"],
                    s.get("parse_method", "none"),
                    s.get("row_count", 0),
                    synced_at,
                ),
            )
            station_id_map[s["pdf_filename"]] = cur.lastrowid

        schedule_tuples = [
            (
                r.get("corporation", "KSRTC"),
                station_id_map[r["pdf_filename"]],
                r["bus_station"],
                r["bus_station_norm"],
                r.get("sl_no", ""),
                r["from_place"],
                r["from_norm"],
                r["to_place"],
                r["to_norm"],
                r.get("via_places", ""),
                r.get("via_norm", ""),
                r.get("service_type", ""),
                r.get("service_category", "Other"),
                r["departure_time"],
                r["departure_minutes"],
            )
            for r in schedules
            if r["pdf_filename"] in station_id_map
        ]

        conn.executemany(
            """
            INSERT INTO bus_schedules (
              corporation, station_id, bus_station, bus_station_norm, sl_no,
              from_place, from_norm, to_place, to_norm,
              via_places, via_norm, service_type, service_category,
              departure_time, departure_minutes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            schedule_tuples,
        )

        # Populate FTS5 index
        conn.execute(
            """
            INSERT INTO schedules_fts(
              rowid, bus_station, from_place, to_place, via_places, service_type, service_category
            )
            SELECT id, bus_station, from_place, to_place, via_places, service_type, service_category
            FROM bus_schedules;
            """
        )

    conn.execute("ANALYZE;")
    conn.execute("VACUUM;")
    conn.close()

    tmp_db.replace(DB_PATH)
    print(f"Built SQLite database: {DB_PATH}")
    print(f"  bus_stations : {len(stations)}")
    print(f"  bus_schedules: {len(schedule_tuples)}")
    print(f"  DB size      : {DB_PATH.stat().st_size / (1024*1024):.2f} MB")


if __name__ == "__main__":
    main()
