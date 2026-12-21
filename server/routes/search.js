import { Router } from "express";
import { getDb } from "../db.js";
import { normalizePlace, parseTimeToMinutes } from "../normalize.js";

const router = Router();

/**
 * GET /api/stats
 * Returns dataset summary, counts, service categories, and last sync time.
 */
router.get("/stats", (req, res) => {
  try {
    const db = getDb();
    const totals = db
      .prepare(
        `SELECT
           (SELECT COUNT(*) FROM bus_stations) AS total_stations,
           (SELECT COUNT(*) FROM bus_stations WHERE parse_status = 'ok') AS active_stations,
           (SELECT COUNT(*) FROM bus_schedules) AS total_schedules,
           (SELECT MAX(last_synced_at) FROM bus_stations) AS last_synced_at`
      )
      .get();

    const services = db
      .prepare(
        `SELECT service_category AS category, COUNT(*) AS count
         FROM bus_schedules
         GROUP BY service_category
         ORDER BY count DESC`
      )
      .all();

    res.json({
      ...totals,
      services,
    });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

/**
 * GET /api/stations
 * Lists all KSRTC bus stations with contact phones, PDF URLs, and schedule counts.
 */
router.get("/stations", (req, res) => {
  try {
    const db = getDb();
    const q = (req.query.q || "").trim();
    if (q) {
      const norm = normalizePlace(q);
      const like = `%${norm}%`;
      const rawLike = `%${q.toUpperCase()}%`;
      const rows = db
        .prepare(
          `SELECT id, corporation, name, normalized_name, header_title, division, contact_phone,
                  pdf_url, parse_status, parse_method, row_count, last_synced_at
           FROM bus_stations
           WHERE normalized_name LIKE ? OR UPPER(name) LIKE ? OR UPPER(COALESCE(division, '')) LIKE ?
           ORDER BY row_count DESC, name ASC`
        )
        .all(like, rawLike, rawLike);
      return res.json({ total: rows.length, stations: rows });
    }

    const rows = db
      .prepare(
        `SELECT id, corporation, name, normalized_name, header_title, division, contact_phone,
                pdf_url, parse_status, parse_method, row_count, last_synced_at
         FROM bus_stations
         ORDER BY name ASC`
      )
      .all();
    res.json({ total: rows.length, stations: rows });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

/**
 * GET /api/suggest?field=place|station&q=...
 * Autocomplete suggestions for places or bus stands.
 */
router.get("/suggest", (req, res) => {
  try {
    const db = getDb();
    const field = req.query.field === "station" ? "station" : "place";
    const q = (req.query.q || "").trim();
    const limit = Math.min(Number(req.query.limit) || 12, 30);

    if (field === "station") {
      if (!q) {
        const rows = db
          .prepare(
            `SELECT id, name AS label, normalized_name AS value, row_count AS count
             FROM bus_stations WHERE row_count > 0
             ORDER BY row_count DESC LIMIT ?`
          )
          .all(limit);
        return res.json({ suggestions: rows });
      }
      const norm = normalizePlace(q);
      const rows = db
        .prepare(
          `SELECT id, name AS label, normalized_name AS value, row_count AS count
           FROM bus_stations
           WHERE row_count > 0 AND (normalized_name LIKE ? OR UPPER(name) LIKE ?)
           ORDER BY CASE WHEN normalized_name LIKE ? THEN 0 ELSE 1 END, row_count DESC
           LIMIT ?`
        )
        .all(`%${norm}%`, `%${q.toUpperCase()}%`, `${norm}%`, limit);
      return res.json({ suggestions: rows });
    }

    // Place autocomplete across from_norm + to_norm
    if (!q) {
      const rows = db
        .prepare(
          `SELECT place AS label, place AS value, SUM(cnt) AS count FROM (
             SELECT from_norm AS place, COUNT(*) AS cnt FROM bus_schedules GROUP BY from_norm
             UNION ALL
             SELECT to_norm AS place, COUNT(*) AS cnt FROM bus_schedules GROUP BY to_norm
           )
           WHERE place != ''
           GROUP BY place
           ORDER BY count DESC
           LIMIT ?`
        )
        .all(limit);
      return res.json({ suggestions: rows });
    }

    const norm = normalizePlace(q);
    const prefix = `${norm}%`;
    const contains = `%${norm}%`;
    const rows = db
      .prepare(
        `SELECT place AS label, place AS value, SUM(cnt) AS count FROM (
           SELECT from_norm AS place, COUNT(*) AS cnt FROM bus_schedules WHERE from_norm LIKE ? GROUP BY from_norm
           UNION ALL
           SELECT to_norm AS place, COUNT(*) AS cnt FROM bus_schedules WHERE to_norm LIKE ? GROUP BY to_norm
         )
         WHERE place != ''
         GROUP BY place
         ORDER BY CASE WHEN place LIKE ? THEN 0 ELSE 1 END, count DESC
         LIMIT ?`
      )
      .all(contains, contains, prefix, limit);
    res.json({ suggestions: rows });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

/**
 * GET /api/search
 * Main KSRTC Bus Timings search endpoint.
 * Query params: from, to, via, station, stationId, service, timeFrom, timeTo, q, sort, page, limit
 */
router.get("/search", (req, res) => {
  try {
    const db = getDb();
    const {
      from = "",
      to = "",
      via = "",
      station = "",
      stationId = "",
      service = "",
      corp = "",
      directOnly = "",
      timeFrom = "",
      timeTo = "",
      q = "",
      sort = "time_asc",
    } = req.query;

    const page = Math.max(1, Number(req.query.page) || 1);
    const limit = Math.min(200, Math.max(1, Number(req.query.limit) || 50));
    const offset = (page - 1) * limit;

    const where = [];
    const params = [];
    let matchTypeExpr = "'direct'";
    const matchTypeParams = [];

    const isDirectOnly = directOnly === "true" || directOnly === "1";

    if (from.trim()) {
      const normFrom = normalizePlace(from);
      const likeFrom = `%${normFrom}%`;
      if (isDirectOnly) {
        where.push("s.bus_station_norm LIKE ?");
        params.push(likeFrom);
        matchTypeExpr = "'direct'";
      } else if (to.trim()) {
        // 3 tiers:
        // 1) 'direct'             -> Bus Stand IS From (exact departure time from From)
        // 2) 'origin_other_stand' -> Bus originates at From, but timed at another stand (e.g. Sagara)
        // 3) 'passing'            -> Bus passes via From towards To
        where.push("(s.bus_station_norm LIKE ? OR s.from_norm LIKE ? OR s.via_norm LIKE ?)");
        params.push(likeFrom, likeFrom, likeFrom);
        matchTypeExpr =
          "CASE WHEN s.bus_station_norm LIKE ? THEN 'direct' WHEN s.from_norm LIKE ? THEN 'origin_other_stand' ELSE 'passing' END";
        matchTypeParams.push(likeFrom, likeFrom);
      } else {
        where.push("(s.bus_station_norm LIKE ? OR s.from_norm LIKE ?)");
        params.push(likeFrom, likeFrom);
        matchTypeExpr =
          "CASE WHEN s.bus_station_norm LIKE ? THEN 'direct' ELSE 'origin_other_stand' END";
        matchTypeParams.push(likeFrom);
      }
    }

    if (corp.trim() && corp.toUpperCase() !== "ALL") {
      where.push("s.corporation = ?");
      params.push(corp.trim().toUpperCase());
    }

    if (to.trim()) {
      const normTo = normalizePlace(to);
      const likeTo = `%${normTo}%`;
      // Match destination OR via stops so searching Bengaluru -> Hassan also finds Bengaluru -> Mangaluru via Hassan
      where.push("(s.to_norm LIKE ? OR s.via_norm LIKE ?)");
      params.push(likeTo, likeTo);
    }

    if (via.trim()) {
      const normVia = normalizePlace(via);
      where.push("s.via_norm LIKE ?");
      params.push(`%${normVia}%`);
    }

    if (stationId && /^\d+$/.test(String(stationId))) {
      where.push("s.station_id = ?");
      params.push(Number(stationId));
    } else if (station.trim()) {
      const normSt = normalizePlace(station);
      where.push("(s.bus_station_norm LIKE ? OR UPPER(s.bus_station) LIKE ?)");
      params.push(`%${normSt}%`, `%${station.trim().toUpperCase()}%`);
    }

    if (service.trim()) {
      const cats = service
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean);
      if (cats.length > 0) {
        const placeholders = cats.map(() => "?").join(", ");
        where.push(`s.service_category IN (${placeholders})`);
        params.push(...cats);
      }
    }

    const minFrom = parseTimeToMinutes(timeFrom);
    const minTo = parseTimeToMinutes(timeTo);
    if (minFrom !== null && minTo !== null) {
      if (minFrom <= minTo) {
        where.push("s.departure_minutes BETWEEN ? AND ?");
        params.push(minFrom, minTo);
      } else {
        // Overnight wrap window (e.g., 21:00 to 04:00)
        where.push("(s.departure_minutes >= ? OR s.departure_minutes <= ?)");
        params.push(minFrom, minTo);
      }
    } else if (minFrom !== null) {
      where.push("s.departure_minutes >= ?");
      params.push(minFrom);
    } else if (minTo !== null) {
      where.push("s.departure_minutes <= ?");
      params.push(minTo);
    }

    let joinFts = "";
    if (q.trim()) {
      // Sanitize FTS5 query tokens with prefix wildcard
      const tokens = q
        .trim()
        .replace(/[^\p{L}\p{N}\s-]/gu, " ")
        .split(/\s+/)
        .filter(Boolean)
        .map((t) => `"${t}"*`);
      if (tokens.length > 0) {
        joinFts = "JOIN schedules_fts fts ON fts.rowid = s.id";
        where.push("schedules_fts MATCH ?");
        params.push(tokens.join(" AND "));
      }
    }

    const whereSql = where.length > 0 ? `WHERE ${where.join(" AND ")}` : "";

    const matchPriority =
      matchTypeParams.length > 0
        ? "CASE match_type WHEN 'direct' THEN 0 WHEN 'origin_other_stand' THEN 1 ELSE 2 END, "
        : "";
    let orderBy = `${matchPriority}s.departure_minutes ASC, s.bus_station ASC`;
    if (sort === "time_desc") {
      orderBy = `${matchPriority}s.departure_minutes DESC, s.bus_station ASC`;
    } else if (sort === "service") {
      orderBy = `${matchPriority}s.service_category ASC, s.departure_minutes ASC`;
    }

    const countRow = db
      .prepare(`SELECT COUNT(*) AS total FROM bus_schedules s ${joinFts} ${whereSql}`)
      .get(...params);

    const rows = db
      .prepare(
        `SELECT
           s.id, s.corporation, s.station_id, s.bus_station, s.sl_no,
           s.from_place, s.from_norm, s.to_place, s.to_norm,
           s.via_places, s.service_type, s.service_category,
           s.departure_time, s.departure_minutes,
           st.contact_phone, st.division, st.pdf_url,
           ${matchTypeExpr} AS match_type
         FROM bus_schedules s
         ${joinFts}
         JOIN bus_stations st ON st.id = s.station_id
         ${whereSql}
         ORDER BY ${orderBy}
         LIMIT ? OFFSET ?`
      )
      .all(...matchTypeParams, ...params, limit, offset);

    res.json({
      total: countRow.total,
      page,
      limit,
      totalPages: Math.ceil(countRow.total / limit),
      results: rows,
    });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

export default router;
