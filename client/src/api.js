/**
 * Unified API client supporting both:
 *  - Local Express + SQLite backend (/api/*)
 *  - 100% Static GitHub Pages mode (in-browser search over ./data/ksrtc-data.json)
 */

const PLACE_ALIASES = {
  BANGALORE: "BENGALURU",
  BANGLORE: "BENGALURU",
  BANGAIORE: "BENGALURU",
  BANGLOUR: "BENGALURU",
  BANGAGALORE: "BENGALURU",
  BANGALURU: "BENGALURU",
  BENGALORE: "BENGALURU",
  "BENGALURU KBS": "BENGALURU",
  "BENGALURU MRBS": "BENGALURU",
  "BENGALURU MYSORE ROAD": "BENGALURU",
  "KEMPEGOWDA BUS STAND": "BENGALURU",
  MAJESTIC: "BENGALURU",
  MYSORE: "MYSURU",
  "MYSORE RURAL": "MYSURU",
  MANGALORE: "MANGALURU",
  TUMKUR: "TUMAKURU",
  TUMAKUR: "TUMAKURU",
  HUBLI: "HUBBALLI",
  BELGAUM: "BELAGAVI",
  SHIMOGA: "SHIVAMOGGA",
  SHIMOGGA: "SHIVAMOGGA",
  SHIVAMOGA: "SHIVAMOGGA",
  SHIVAMOGG: "SHIVAMOGGA",
  SHIVMOGGA: "SHIVAMOGGA",
  SHIMOA: "SHIVAMOGGA",
  YELLAPUR: "YELLAPURA",
  YELLAPURA: "YELLAPURA",
  YALLAPUR: "YELLAPURA",
  YALLAPURA: "YELLAPURA",
  YALLPURA: "YELLAPURA",
  YALLPUR: "YELLAPURA",
  YLP: "YELLAPURA",
  SRS: "SIRSI",
  BNG: "BENGALURU",
  BLR: "BENGALURU",
  MNG: "MANGALURU",
  MYSOUR: "MYSURU",
  MYS: "MYSURU",
  KMT: "KUMTA",
  DND: "DANDELI",
  DANDALI: "DANDELI",
  HBL: "HUBBALLI",
  DWR: "DHARWAD",
  DWD: "DHARWAD",
  BGM: "BELAGAVI",
  BELGAM: "BELAGAVI",
  KWR: "KARWAR",
  BTL: "BHATKAL",
  ANK: "ANKOLA",
  HYL: "HALIYAL",
  GDG: "GADAGA",
  GJD: "GAJENDRAGAD",
  HNG: "HUNGUND",
  KST: "KUSHTAGI",
  BGK: "BAGALKOT",
  VJP: "VIJAYAPURA",
  HVR: "HAVERI",
  RNB: "RANEBENNURU",
  CKD: "CHIKKODI",
  ATN: "ATHANI",
  KOLLAPUR: "KOLHAPUR",
  BAGALKOTE: "BAGALKOT",
  GULBARGA: "KALABURAGI",
  KALBURGI: "KALABURAGI",
  BELLARY: "BALLARI",
  BIJAPUR: "VIJAYAPURA",
  VIJAYAPUR: "VIJAYAPURA",
  HOSPET: "HOSAPETE",
  CHIKMAGALUR: "CHIKKAMAGALURU",
  CHIKKAMAGALUR: "CHIKKAMAGALURU",
  CHIKBALLAPUR: "CHIKKABALLAPURA",
  CHICKBALLAPUR: "CHIKKABALLAPURA",
  CHIKKABALLAPUR: "CHIKKABALLAPURA",
  CHICKBALLAPURA: "CHIKKABALLAPURA",
  DHARMASTALA: "DHARMASTHALA",
  DHARMSTHALA: "DHARMASTHALA",
  KOLARA: "KOLAR",
  CHANRAYPATTANA: "CHANNARAYAPATNA",
  CHANNARAYAPATTANA: "CHANNARAYAPATNA",
  "C R PATNA": "CHANNARAYAPATNA",
  "CR PATNA": "CHANNARAYAPATNA",
  SAKLESHPURA: "SAKALESHPURA",
  SAKALESHPUR: "SAKALESHPURA",
  SAKLESHPUR: "SAKALESHPURA",
  ARSIKERE: "ARASIKERE",
  CHAMARAJNAGAR: "CHAMARAJANAGARA",
  CHAMRAJNAGAR: "CHAMARAJANAGARA",
  CHAMARAJANAGAR: "CHAMARAJANAGARA",
  GOWRIBIDNUR: "GOWRIBIDANUR",
  GAURIBIDANUR: "GOWRIBIDANUR",
  DODDABALLAPUR: "DODDABALLAPURA",
  CHINTHAMANI: "CHINTAMANI",
  CHANNAPATNA: "CHANNAPATTANA",
  GUNDLUPET: "GUNDLUPETE",
  NANJANGUD: "NANJANGUDU",
  KUNDAPUR: "KUNDAPURA",
  PUTTUR: "PUTTURU",
  SULLIA: "SULLYA",
  SUBRAHMANYA: "KUKKE SUBRAHMANYA",
  KUKKESUBRAHMANYA: "KUKKE SUBRAHMANYA",
  DAVANGERE: "DAVANAGERE",
  DAVANAGAERE: "DAVANAGERE",
  CHITRADURG: "CHITRADURGA",
  HOLENARSIPURA: "HOLENARASIPURA",
  HOLENARASIPUR: "HOLENARASIPURA",
  ARKALGUD: "ARAKALAGUDU",
  ARAKALAGUD: "ARAKALAGUDU",
  SOMWARPET: "SOMAVARAPETE",
  SOMVARAPETE: "SOMAVARAPETE",
  MERCARA: "MADIKERI",
  CALICUT: "KOZHIKODE",
  CACILUT: "KOZHIKODE",
  CANNANORE: "KANNUR",
  TRIVANDRUM: "THIRUVANANTHAPURAM",
  TRICHUR: "THRISSUR",
  COCHIN: "ERNAKULAM",
  POONA: "PUNE",
  BOMBAY: "MUMBAI",
  MADRAS: "CHENNAI",
  HYDRABAD: "HYDERABAD",
  TIRUPATHI: "TIRUPATI",
  SHIDALAGHATA: "SIDLAGHATTA",
  SHIDLAGHATTA: "SIDLAGHATTA",
  RAMANAGAR: "RAMANAGARA",
  KANAKAPUR: "KANAKAPURA",
  PANDAVAPUR: "PANDAVAPURA",
  SRIRANGAPATNA: "SRIRANGAPATTANA",
  "K R NAGAR": "KR NAGARA",
  "K.R.NAGAR": "KR NAGARA",
  "K R PET": "KR PETE",
  "K.R.PET": "KR PETE",
  "H D KOTE": "HD KOTE",
  "H.D.KOTE": "HD KOTE",
  "B C ROAD": "BC ROAD",
  "B.C.ROAD": "BC ROAD",
  ALUR: "ALURU",
  BELURU: "BELUR",
  BANAVARA: "BANAWARA",
  BANGARPET: "BANGARPETE",
  MULBAGAL: "MULABAGILU",
  MULBAGALU: "MULABAGILU",
  SRINIVASAPUR: "SRINIVASAPURA",
  MALUR: "MALURU",
  SHIKARIPUR: "SHIKARIPURA",
  SAGAR: "SAGARA",
  BHADRAVATI: "BHADRAVATHI",
  HARIHAR: "HARIHARA",
  RANEBENNUR: "RANEBENNURU",
  GADAG: "GADAGA",
  KOPPAL: "KOPPALA",
  RAICHUR: "RAICHURU",
  YADGIR: "YADAGIRI",
};

function normalizePlace(raw) {
  if (!raw) return "";
  let s = String(raw).toUpperCase().trim();
  s = s.replace(/\s*-\s*\d+\s*$/, "");
  s = s.replace(/\b(NEW\s+)?BUS\s*(STAND|STATION)\b/g, "");
  s = s.replace(/\bBS$/g, "");
  s = s.replace(/[.,;:()/_]+/g, " ");
  s = s.replace(/\s+/g, " ").trim();
  return PLACE_ALIASES[s] || s;
}

function parseTimeToMinutes(raw) {
  if (!raw) return null;
  const m = String(raw).trim().match(/^(\d{1,2})[:.](\d{2})$/);
  if (!m) return null;
  const hh = Number(m[1]);
  const mm = Number(m[2]);
  if (hh === 24 && mm === 0) return 1439;
  if (hh < 0 || hh > 23 || mm < 0 || mm > 59) return null;
  return hh * 60 + mm;
}

const FORCE_STATIC = import.meta.env.VITE_STATIC_MODE === "true";

let modePromise = null;
let staticStorePromise = null;

async function detectMode() {
  if (FORCE_STATIC) return "static";
  if (!modePromise) {
    modePromise = fetch("/api/health")
      .then((r) => (r.ok ? "server" : "static"))
      .catch(() => "static");
  }
  return modePromise;
}

async function getStaticStore() {
  if (!staticStorePromise) {
    staticStorePromise = fetch("./data/ksrtc-data.json")
      .then((r) => {
        if (!r.ok) throw new Error("Failed to load static KSRTC data");
        return r.json();
      })
      .then((raw) => {
        const categories = raw.categories || [];
        const stations = (raw.stations || []).map((st) => ({
          id: st[0],
          name: st[1],
          normalized_name: st[2],
          division: st[3] || null,
          contact_phone: st[4] || null,
          pdf_url: st[5],
          parse_status: st[6],
          row_count: st[7],
          corporation: st[8] || "KSRTC",
          last_synced_at: raw.last_synced_at,
        }));

        const catCounts = new Map();
        const placeCounts = new Map();

        const schedules = (raw.schedules || []).map((row) => {
          const st = stations[row[1]];
          const cat = categories[row[9]] || "Other";
          catCounts.set(cat, (catCounts.get(cat) || 0) + 1);
          if (row[3]) placeCounts.set(row[3], (placeCounts.get(row[3]) || 0) + 1);
          if (row[5]) placeCounts.set(row[5], (placeCounts.get(row[5]) || 0) + 1);

          return {
            id: row[0],
            corporation: st.corporation,
            station_id: st.id,
            bus_station: st.name,
            bus_station_norm: st.normalized_name,
            from_place: row[2],
            from_norm: row[3],
            to_place: row[4],
            to_norm: row[5],
            via_places: row[6],
            via_norm: row[7],
            service_type: row[8],
            service_category: cat,
            departure_time: row[10],
            departure_minutes: row[11],
            contact_phone: st.contact_phone,
            division: st.division,
            pdf_url: st.pdf_url,
            _searchText: `${st.corporation} ${st.name} ${row[2]} ${row[4]} ${row[6]} ${row[8]} ${cat}`.toUpperCase(),
          };
        });

        const topPlaces = Array.from(placeCounts.entries())
          .map(([label, count]) => ({ label, value: label, count }))
          .sort((a, b) => b.count - a.count);

        const services = Array.from(catCounts.entries())
          .map(([category, count]) => ({ category, count }))
          .sort((a, b) => b.count - a.count);

        const stats = {
          total_stations: stations.length,
          active_stations: stations.filter((s) => s.parse_status === "ok").length,
          total_schedules: schedules.length,
          last_synced_at: raw.last_synced_at,
          services,
        };

        return { stations, schedules, topPlaces, stats };
      });
  }
  return staticStorePromise;
}

export async function fetchStats() {
  if ((await detectMode()) === "server") {
    const r = await fetch("/api/stats");
    return r.json();
  }
  const store = await getStaticStore();
  return store.stats;
}

export async function fetchStations(q = "") {
  if ((await detectMode()) === "server") {
    const r = await fetch(`/api/stations?q=${encodeURIComponent(q)}`);
    return r.json();
  }
  const store = await getStaticStore();
  const trimmed = q.trim();
  if (!trimmed) {
    const sorted = [...store.stations].sort((a, b) => a.name.localeCompare(b.name));
    return { total: sorted.length, stations: sorted };
  }
  const norm = normalizePlace(trimmed);
  const up = trimmed.toUpperCase();
  const filtered = store.stations
    .filter(
      (s) =>
        s.normalized_name.includes(norm) ||
        s.name.toUpperCase().includes(up) ||
        (s.division || "").toUpperCase().includes(up)
    )
    .sort((a, b) => b.row_count - a.row_count || a.name.localeCompare(b.name));
  return { total: filtered.length, stations: filtered };
}

export async function fetchSuggest(field = "place", q = "", limit = 10) {
  if ((await detectMode()) === "server") {
    const r = await fetch(
      `/api/suggest?field=${encodeURIComponent(field)}&q=${encodeURIComponent(q)}&limit=${limit}`
    );
    return r.json();
  }
  const store = await getStaticStore();
  const trimmed = q.trim();
  const norm = normalizePlace(trimmed);

  if (field === "station") {
    const up = trimmed.toUpperCase();
    const list = store.stations
      .filter((s) => s.row_count > 0)
      .filter((s) => !trimmed || s.normalized_name.includes(norm) || s.name.toUpperCase().includes(up))
      .sort((a, b) => {
        const aPre = norm && a.normalized_name.startsWith(norm) ? 0 : 1;
        const bPre = norm && b.normalized_name.startsWith(norm) ? 0 : 1;
        return aPre - bPre || b.row_count - a.row_count;
      })
      .slice(0, limit)
      .map((s) => ({ id: s.id, label: s.name, value: s.normalized_name, count: s.row_count }));
    return { suggestions: list };
  }

  const list = store.topPlaces
    .filter((p) => !norm || p.value.includes(norm))
    .sort((a, b) => {
      const aPre = norm && a.value.startsWith(norm) ? 0 : 1;
      const bPre = norm && b.value.startsWith(norm) ? 0 : 1;
      return aPre - bPre || b.count - a.count;
    })
    .slice(0, limit);
  return { suggestions: list };
}

export async function fetchSearch(paramsObj) {
  if ((await detectMode()) === "server") {
    const params = new URLSearchParams();
    Object.entries(paramsObj).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v).trim() !== "") {
        params.set(k, String(v));
      }
    });
    const r = await fetch(`/api/search?${params.toString()}`);
    return r.json();
  }

  const store = await getStaticStore();
  const {
    from = "",
    to = "",
    via = "",
    station = "",
    service = "",
    corp = "",
    directOnly = false,
    timeFrom = "",
    timeTo = "",
    q = "",
    sort = "time_asc",
    page = 1,
    limit = 50,
  } = paramsObj;

  const normFrom = normalizePlace(from);
  const normTo = normalizePlace(to);
  const normVia = normalizePlace(via);
  const normSt = normalizePlace(station);
  const corpUp = corp.trim().toUpperCase();
  const stUp = station.trim().toUpperCase();
  const cats = service
    ? service
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean)
    : [];
  const minFrom = parseTimeToMinutes(timeFrom);
  const minTo = parseTimeToMinutes(timeTo);
  const qTokens = q
    .trim()
    .toUpperCase()
    .split(/\s+/)
    .filter(Boolean);

  const matched = [];
  for (let i = 0; i < store.schedules.length; i++) {
    const s = store.schedules[i];
    if (corpUp && corpUp !== "ALL" && s.corporation !== corpUp) continue;

    const isDirectOnly = directOnly === true || directOnly === "true" || directOnly === "1";
    let matchType = "direct";
    if (normFrom) {
      const isDirectStand = s.bus_station_norm.includes(normFrom);
      const isOrigin = s.from_norm.includes(normFrom);
      if (isDirectStand) {
        matchType = "direct";
      } else if (isDirectOnly) {
        continue;
      } else if (isOrigin) {
        matchType = "origin_other_stand";
      } else if (normTo && s.via_norm.includes(normFrom)) {
        matchType = "passing";
      } else {
        continue;
      }
    }

    if (normTo && !s.to_norm.includes(normTo) && !s.via_norm.includes(normTo)) continue;
    if (normVia && !s.via_norm.includes(normVia)) continue;
    if (
      normSt &&
      !s.bus_station_norm.includes(normSt) &&
      !s.bus_station.toUpperCase().includes(stUp)
    ) {
      continue;
    }
    if (cats.length > 0 && !cats.includes(s.service_category)) continue;

    if (minFrom !== null && minTo !== null) {
      if (minFrom <= minTo) {
        if (s.departure_minutes < minFrom || s.departure_minutes > minTo) continue;
      } else if (s.departure_minutes < minFrom && s.departure_minutes > minTo) {
        continue;
      }
    } else if (minFrom !== null && s.departure_minutes < minFrom) {
      continue;
    } else if (minTo !== null && s.departure_minutes > minTo) {
      continue;
    }

    if (qTokens.length > 0 && !qTokens.every((t) => s._searchText.includes(t))) continue;

    matched.push({ ...s, match_type: matchType });
  }

  const tierRank = { direct: 0, origin_other_stand: 1, passing: 2 };
  const hasPriority = Boolean(normFrom);
  matched.sort((a, b) => {
    if (hasPriority && a.match_type !== b.match_type) {
      return (tierRank[a.match_type] ?? 2) - (tierRank[b.match_type] ?? 2);
    }
    if (sort === "time_desc") {
      return b.departure_minutes - a.departure_minutes || a.bus_station.localeCompare(b.bus_station);
    }
    if (sort === "service") {
      return (
        a.service_category.localeCompare(b.service_category) ||
        a.departure_minutes - b.departure_minutes
      );
    }
    return a.departure_minutes - b.departure_minutes || a.bus_station.localeCompare(b.bus_station);
  });

  const p = Math.max(1, Number(page) || 1);
  const lim = Math.min(200, Math.max(1, Number(limit) || 50));
  const start = (p - 1) * lim;

  return {
    total: matched.length,
    page: p,
    limit: lim,
    totalPages: Math.ceil(matched.length / lim),
    results: matched.slice(start, start + lim),
  };
}
