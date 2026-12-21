#!/usr/bin/env python3
"""
Export data/ksrtc.db to a compact static JSON bundle at
client/public/data/ksrtc-data.json for 100% static GitHub Pages deployment.
"""

import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "ksrtc.db"
OUT_PATH = BASE_DIR / "client" / "public" / "data" / "ksrtc-data.json"


def main():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    station_rows = conn.execute(
        """
        SELECT id, corporation, name, normalized_name, division, contact_phone, pdf_url,
               parse_status, row_count, last_synced_at
        FROM bus_stations
        ORDER BY id ASC
        """
    ).fetchall()

    stations = []
    station_idx_map = {}
    last_synced_at = ""
    for idx, r in enumerate(station_rows):
        station_idx_map[r["id"]] = idx
        if r["last_synced_at"] and r["last_synced_at"] > last_synced_at:
            last_synced_at = r["last_synced_at"]
        stations.append(
            [
                r["id"],
                r["name"],
                r["normalized_name"],
                r["division"] or "",
                r["contact_phone"] or "",
                r["pdf_url"],
                r["parse_status"],
                r["row_count"],
                r["corporation"],
            ]
        )

    cat_rows = conn.execute(
        """
        SELECT service_category, COUNT(*) AS cnt
        FROM bus_schedules
        GROUP BY service_category
        ORDER BY cnt DESC
        """
    ).fetchall()
    categories = [r["service_category"] for r in cat_rows]
    cat_idx_map = {c: i for i, c in enumerate(categories)}

    sched_rows = conn.execute(
        """
        SELECT id, station_id, from_place, from_norm, to_place, to_norm,
               via_places, via_norm, service_type, service_category,
               departure_time, departure_minutes
        FROM bus_schedules
        ORDER BY departure_minutes ASC, id ASC
        """
    ).fetchall()

    # Compact array-of-arrays:
    # [id, stIdx, from, fromNorm, to, toNorm, via, viaNorm, svcType, catIdx, depTime, depMin]
    schedules = [
        [
            r["id"],
            station_idx_map[r["station_id"]],
            r["from_place"],
            r["from_norm"],
            r["to_place"],
            r["to_norm"],
            r["via_places"] or "",
            r["via_norm"] or "",
            r["service_type"] or "",
            cat_idx_map.get(r["service_category"], 0),
            r["departure_time"],
            r["departure_minutes"],
        ]
        for r in sched_rows
    ]

    conn.close()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "last_synced_at": last_synced_at,
        "categories": categories,
        "stations": stations,
        "schedules": schedules,
    }
    OUT_PATH.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    size_mb = OUT_PATH.stat().st_size / (1024 * 1024)
    print(f"Exported {len(schedules)} schedules & {len(stations)} stations to {OUT_PATH} ({size_mb:.2f} MB raw)")


if __name__ == "__main__":
    main()
