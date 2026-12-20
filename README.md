# KSRTC Karnataka Bus Timings Search Engine

A full-stack search engine indexing official KSRTC Karnataka bus-station-wise timetable PDFs (`ksrtc.karnataka.gov.in`) into a fast SQLite FTS5 database, served via a Node.js Express API and React + Vite web UI.

## Quick Start

```bash
# 1. Start the full-stack app (serves API + built React UI on http://localhost:3001)
npm start

# 2. Development mode (API on :3001 + Vite HMR on :5173)
npm run server   # Terminal 1
npm run client   # Terminal 2

# 3. Re-fetch PDFs, re-parse, and rebuild SQLite DB anytime KSRTC updates timetables
npm run etl

# 4. Run automated API tests (with server running on :3001)
npm run test:api
```

## Project Structure
- `etl/fetch_pdfs.py` — Scrapes & downloads all ~152 official KSRTC bus-station timetable PDFs into `data/pdfs/`.
- `etl/parse_pdfs.py` — Column-header-aware PDF table parser (`pdftotext -layout` + automatic `tesseract` OCR fallback for corrupted-font PDFs).
- `etl/build_db.py` — Builds `data/ksrtc.db` with B-tree indexes and an FTS5 full-text search index.
- `server/` — Node.js Express API using built-in `node:sqlite` (`GET /api/search`, `/api/suggest`, `/api/stations`, `/api/stats`).
- `client/` — React + Vite search UI with autocomplete, From/To/Via/Bus Stand search, Service Type pills, Time Window filters, 12h/24h toggle, CSV export, and Bus Stands directory.
