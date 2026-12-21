import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowLeftRight,
  ArrowRight,
  Building2,
  Bus,
  Clock,
  Download,
  ExternalLink,
  MapPin,
  Navigation,
  Phone,
  RotateCcw,
  Search,
} from "lucide-react";
import AutocompleteInput from "./components/AutocompleteInput.jsx";
import StationsDirectory from "./components/StationsDirectory.jsx";
import { fetchSearch, fetchStats } from "./api.js";

const TIME_PRESETS = [
  { id: "all", label: "All Day", from: "", to: "" },
  { id: "early", label: "Early (00–06)", from: "00:00", to: "05:59" },
  { id: "morning", label: "Morning (06–12)", from: "06:00", to: "11:59" },
  { id: "afternoon", label: "Afternoon (12–17)", from: "12:00", to: "16:59" },
  { id: "evening", label: "Evening (17–21)", from: "17:00", to: "20:59" },
  { id: "night", label: "Night (21–24)", from: "21:00", to: "23:59" },
];

function formatTime(hhmm, use12h) {
  if (!hhmm) return "--:--";
  if (!use12h) return hhmm;
  const [hStr, mStr] = hhmm.split(":");
  const h = Number(hStr);
  const suffix = h >= 12 ? "PM" : "AM";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${mStr} ${suffix}`;
}

function getServiceBadgeClass(category) {
  const c = (category || "").toLowerCase();
  if (c.includes("express") || c.includes("non-stop") || c.includes("ashwamedha")) return "svc-express";
  if (c.includes("rajahamsa") || c.includes("pallakki") || c.includes("ambaari")) return "svc-rajahamsa";
  if (c.includes("airavat") || c.includes("volvo") || c.includes("flybus") || c.includes("ev")) return "svc-airavat";
  if (c.includes("sleeper")) return "svc-sleeper";
  if (c.includes("sarige")) return "svc-sarige";
  if (c.includes("ordinary") || c.includes("city")) return "svc-ordinary";
  return "svc-other";
}

function splitViaStops(via) {
  if (!via) return [];
  return via
    .split(/[-,/]+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function App() {
  const [activeTab, setActiveTab] = useState("search");
  const [stats, setStats] = useState(null);

  // Search filters
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [via, setVia] = useState("");
  const [station, setStation] = useState("");
  const [q, setQ] = useState("");
  const [selectedServices, setSelectedServices] = useState([]);
  const [corp, setCorp] = useState("ALL");
  const [directOnly, setDirectOnly] = useState(false);
  const [timePreset, setTimePreset] = useState("all");
  const [timeFrom, setTimeFrom] = useState("");
  const [timeTo, setTimeTo] = useState("");
  const [sort, setSort] = useState("time_asc");
  const [use12h, setUse12h] = useState(true);
  const [page, setPage] = useState(1);

  // Results
  const [data, setData] = useState({ total: 0, totalPages: 0, results: [] });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchStats()
      .then(setStats)
      .catch(() => {});
  }, []);

  const runSearch = useCallback(
    async (overridePage) => {
      const targetPage = overridePage ?? page;
      setLoading(true);
      try {
        const json = await fetchSearch({
          from: from.trim(),
          to: to.trim(),
          via: via.trim(),
          station: station.trim(),
          q: q.trim(),
          service: selectedServices.join(","),
          corp,
          directOnly: directOnly ? "true" : "",
          timeFrom,
          timeTo,
          sort,
          page: targetPage,
          limit: 50,
        });
        setData(json);
      } catch {
        setData({ total: 0, totalPages: 0, results: [] });
      } finally {
        setLoading(false);
      }
    },
    [from, to, via, station, q, selectedServices, corp, directOnly, timeFrom, timeTo, sort, page]
  );

  // Auto-search when filters or page change (debounced)
  useEffect(() => {
    if (activeTab !== "search") return;
    const t = setTimeout(() => {
      runSearch(page);
    }, 180);
    return () => clearTimeout(t);
  }, [activeTab, from, to, via, station, q, selectedServices, corp, directOnly, timeFrom, timeTo, sort, page, runSearch]);

  const nowMinutes = useMemo(() => {
    const d = new Date();
    return d.getHours() * 60 + d.getMinutes();
  }, [data.results]);

  const nextBusId = useMemo(() => {
    if (sort !== "time_asc" || !data.results?.length) return null;
    const upcoming = data.results.find((r) => r.departure_minutes >= nowMinutes);
    return upcoming ? upcoming.id : null;
  }, [data.results, nowMinutes, sort]);

  const handleSwap = () => {
    setFrom(to);
    setTo(from);
    setPage(1);
  };

  const handleReset = () => {
    setFrom("");
    setTo("");
    setVia("");
    setStation("");
    setQ("");
    setSelectedServices([]);
    setCorp("ALL");
    setDirectOnly(false);
    setTimePreset("all");
    setTimeFrom("");
    setTimeTo("");
    setSort("time_asc");
    setPage(1);
  };

  const toggleService = (cat) => {
    setPage(1);
    setSelectedServices((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat]
    );
  };

  const handlePresetClick = (preset) => {
    setTimePreset(preset.id);
    setTimeFrom(preset.from);
    setTimeTo(preset.to);
    setPage(1);
  };

  const handleExportCsv = () => {
    if (!data.results.length) return;
    const headers = [
      "Departure Time",
      "Bus Stand",
      "From",
      "To",
      "Via",
      "Service / Bus Name",
      "Category",
      "Station Phone",
    ];
    const rows = data.results.map((r) => [
      r.departure_time,
      r.bus_station,
      r.from_place,
      r.to_place,
      r.via_places || "",
      r.service_type || "",
      r.service_category || "",
      r.contact_phone || "",
    ]);
    const csv = [headers, ...rows]
      .map((row) => row.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(","))
      .join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `ksrtc-timings-${from || "all"}-${to || "all"}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const topServices = useMemo(() => {
    if (!stats?.services) return [];
    return stats.services.slice(0, 12);
  }, [stats]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-icon">
              <Bus size={24} />
            </div>
            <div>
              <h1>Karnataka RTC Bus Timings (KSRTC &amp; NWKRTC)</h1>
              <div className="brand-sub">
                {stats
                  ? `${stats.total_schedules.toLocaleString()} departures indexed across ${stats.active_stations} official KSRTC & NWKRTC Bus Stands`
                  : "Official KSRTC & NWKRTC Karnataka Bus Stand Timetable Search Engine"}
              </div>
            </div>
          </div>

          <div className="topbar-controls">
            <button
              type="button"
              className={`tab-btn ${activeTab === "search" ? "active" : ""}`}
              onClick={() => setActiveTab("search")}
            >
              <Search size={15} /> Search Timings
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === "stations" ? "active" : ""}`}
              onClick={() => setActiveTab("stations")}
            >
              <Building2 size={15} /> Bus Stands ({stats?.total_stations || 152})
            </button>
            <button
              type="button"
              className="tab-btn"
              onClick={() => setUse12h((v) => !v)}
              title="Toggle 12-hour / 24-hour clock"
            >
              <Clock size={15} /> {use12h ? "12h" : "24h"}
            </button>
          </div>
        </div>
      </header>

      <main className="main-container">
        {activeTab === "stations" ? (
          <StationsDirectory
            onSelectStation={(st) => {
              setStation(st.name);
              setFrom("");
              setTo("");
              setVia("");
              setPage(1);
              setActiveTab("search");
            }}
          />
        ) : (
          <>
            <form
              className="search-card"
              onSubmit={(e) => {
                e.preventDefault();
                setPage(1);
                runSearch(1);
              }}
            >
              <div className="search-grid">
                <AutocompleteInput
                  label="From"
                  icon={MapPin}
                  placeholder="e.g., Bengaluru, Mysuru, Hassan"
                  value={from}
                  onChange={(v) => {
                    setFrom(v);
                    setPage(1);
                  }}
                  field="place"
                />

                <button
                  type="button"
                  className="swap-btn"
                  onClick={handleSwap}
                  title="Swap From and To"
                >
                  <ArrowLeftRight size={17} />
                </button>

                <AutocompleteInput
                  label="To"
                  icon={Navigation}
                  placeholder="e.g., Dharmasthala, Mangaluru"
                  value={to}
                  onChange={(v) => {
                    setTo(v);
                    setPage(1);
                  }}
                  field="place"
                />

                <AutocompleteInput
                  label="Via"
                  icon={MapPin}
                  placeholder="Optional stop (e.g., Sakaleshpura)"
                  value={via}
                  onChange={(v) => {
                    setVia(v);
                    setPage(1);
                  }}
                  field="place"
                />

                <AutocompleteInput
                  label="Bus Stand"
                  icon={Building2}
                  placeholder="Any KSRTC Bus Stand"
                  value={station}
                  onChange={(v) => {
                    setStation(v);
                    setPage(1);
                  }}
                  field="station"
                />
              </div>

              <div className="search-secondary">
                <div className="time-presets">
                  {TIME_PRESETS.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className={`chip-btn ${timePreset === p.id ? "active" : ""}`}
                      onClick={() => handlePresetClick(p)}
                    >
                      {p.label}
                    </button>
                  ))}
                  <div className="custom-time-row">
                    <span>Custom:</span>
                    <input
                      type="time"
                      className="time-input"
                      value={timeFrom}
                      onChange={(e) => {
                        setTimePreset("custom");
                        setTimeFrom(e.target.value);
                        setPage(1);
                      }}
                    />
                    <span>–</span>
                    <input
                      type="time"
                      className="time-input"
                      value={timeTo}
                      onChange={(e) => {
                        setTimePreset("custom");
                        setTimeTo(e.target.value);
                        setPage(1);
                      }}
                    />
                  </div>
                </div>

                <div className="action-btns">
                  <input
                    type="text"
                    className="text-input"
                    style={{ width: 190, padding: "8px 11px", fontSize: "0.84rem" }}
                    placeholder="Keyword (e.g. Airavat)"
                    value={q}
                    onChange={(e) => {
                      setQ(e.target.value);
                      setPage(1);
                    }}
                  />
                  <button type="button" className="btn-ghost" onClick={handleReset}>
                    <RotateCcw size={15} /> Reset
                  </button>
                  <button type="submit" className="btn-primary">
                    <Search size={16} /> Search
                  </button>
                </div>
              </div>

              {topServices.length > 0 && (
                <div className="service-strip">
                  <button
                    type="button"
                    className={`service-pill ${selectedServices.length === 0 ? "active" : ""}`}
                    onClick={() => {
                      setSelectedServices([]);
                      setPage(1);
                    }}
                  >
                    All Bus Types
                  </button>
                  {topServices.map((s) => (
                    <button
                      key={s.category}
                      type="button"
                      className={`service-pill ${
                        selectedServices.includes(s.category) ? "active" : ""
                      }`}
                      onClick={() => toggleService(s.category)}
                    >
                      {s.category}
                      <span className="pill-cnt">{s.count.toLocaleString()}</span>
                    </button>
                  ))}
                </div>
              )}
            </form>

            <div className="results-toolbar">
              <div className="results-count">
                {loading ? (
                  "Searching KSRTC schedules..."
                ) : (
                  <>
                    Showing <strong>{data.results.length}</strong> of{" "}
                    <strong>{(data.total || 0).toLocaleString()}</strong> matching bus timings
                  </>
                )}
              </div>

              <div className="toolbar-right">
                <label
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 6,
                    fontSize: "0.82rem",
                    fontWeight: 600,
                    color: "#334155",
                    background: "#fff",
                    border: "1px solid #e2e8f0",
                    borderRadius: 8,
                    padding: "6px 10px",
                    cursor: "pointer",
                  }}
                  title="Show only departures directly timed at the searched From Bus Stand"
                >
                  <input
                    type="checkbox"
                    checked={directOnly}
                    onChange={(e) => {
                      setDirectOnly(e.target.checked);
                      setPage(1);
                    }}
                  />
                  Direct from Bus Stand only
                </label>
                <select
                  className="select-input"
                  value={corp}
                  onChange={(e) => {
                    setCorp(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="ALL">All Corporations (KSRTC + NWKRTC)</option>
                  <option value="KSRTC">KSRTC Only</option>
                  <option value="NWKRTC">NWKRTC Only</option>
                </select>
                <select
                  className="select-input"
                  value={sort}
                  onChange={(e) => {
                    setSort(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="time_asc">Sort: Earliest Departure</option>
                  <option value="time_desc">Sort: Latest Departure</option>
                  <option value="service">Sort: Bus Type</option>
                </select>

                <button
                  type="button"
                  className="btn-ghost"
                  style={{ padding: "7px 12px", fontSize: "0.8rem" }}
                  onClick={handleExportCsv}
                  disabled={!data.results.length}
                >
                  <Download size={14} /> Export CSV
                </button>
              </div>
            </div>

            {!loading && data.results.length === 0 ? (
              <div className="empty-state">
                <Bus size={34} style={{ opacity: 0.4, marginBottom: 8 }} />
                <div style={{ fontWeight: 700, color: "#334155", marginBottom: 4 }}>
                  No matching KSRTC bus timings found
                </div>
                <div style={{ fontSize: "0.85rem" }}>
                  Try broadening your time window, clearing the Via filter, or searching nearby towns.
                </div>
              </div>
            ) : (
              <>
                <div className="timing-note">
                  <Clock size={15} style={{ flexShrink: 0 }} />
                  <span>
                    <strong>Timing Note:</strong> <strong>Departure Time</strong> is the scheduled
                    departure from the listed <strong>Departs From (Bus Stand)</strong>. The{" "}
                    <strong>Full Bus Route</strong> column shows the bus&apos;s starting origin and
                    final destination.
                  </span>
                </div>

                <div className="table-wrap">
                  <table className="schedule-table">
                    <thead>
                      <tr>
                        <th>Departure Time</th>
                        <th>Departs From (Bus Stand)</th>
                        <th>Full Bus Route (Origin → Destination)</th>
                        <th>Via Stops</th>
                        <th>Bus Name / Type</th>
                        <th>Contact &amp; PDF</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.results.map((r) => {
                        const viaStops = splitViaStops(r.via_places);
                        const isNext = r.id === nextBusId;
                        const primaryBusName =
                          r.service_category && r.service_category !== "Other"
                            ? r.service_category
                            : r.service_type || "KSRTC Bus";
                        const showRawCode =
                          r.service_type &&
                          r.service_type.toLowerCase() !== primaryBusName.toLowerCase();

                        return (
                          <tr key={r.id} className={isNext ? "row-next" : ""}>
                            <td className="cell-time">
                              <div className="dep-time">{formatTime(r.departure_time, use12h)}</div>
                              <div className="dep-stand-sub">from {r.bus_station}</div>
                              {isNext && <span className="next-tag">Next bus</span>}
                            </td>

                            <td className="cell-stand">
                              <div className="stand-name">
                                <Building2 size={14} style={{ color: "#b91c1c", flexShrink: 0 }} />
                                <span>{r.bus_station}</span>
                                <span
                                  style={{
                                    fontSize: "0.66rem",
                                    fontWeight: 700,
                                    padding: "1px 6px",
                                    borderRadius: 999,
                                    background: r.corporation === "NWKRTC" ? "#dbeafe" : "#fee2e2",
                                    color: r.corporation === "NWKRTC" ? "#1e40af" : "#991b1b",
                                  }}
                                >
                                  {r.corporation || "KSRTC"}
                                </span>
                              </div>
                              {r.match_type === "origin_other_stand" && (
                                <span
                                  className="passing-tag"
                                  style={{ background: "#fef3c7", color: "#92400e" }}
                                >
                                  Timed at {r.bus_station} (originates {r.from_place})
                                </span>
                              )}
                              {r.match_type === "passing" && (
                                <span className="passing-tag">Passes via {from}</span>
                              )}
                            </td>

                            <td className="cell-route">
                              <div className="route-headline">
                                <span>{r.from_place}</span>
                                <ArrowRight size={14} className="route-arrow" />
                                <span>{r.to_place}</span>
                              </div>
                            </td>

                            <td className="cell-via">
                              {viaStops.length > 0 ? (
                                <div className="via-row">
                                  {viaStops.map((stop, idx) => (
                                    <span key={idx} className="via-chip">
                                      {stop}
                                    </span>
                                  ))}
                                </div>
                              ) : (
                                <span style={{ color: "#94a3b8", fontSize: "0.78rem" }}>—</span>
                              )}
                            </td>

                            <td className="cell-service">
                              <span
                                className={`svc-badge ${getServiceBadgeClass(r.service_category)}`}
                              >
                                {primaryBusName}
                              </span>
                              {showRawCode && <span className="svc-sub">Code: {r.service_type}</span>}
                            </td>

                            <td className="cell-source">
                              <div className="source-links">
                                <a href={r.pdf_url} target="_blank" rel="noreferrer">
                                  Source PDF <ExternalLink size={12} />
                                </a>
                                {r.contact_phone && (
                                  <a href={`tel:${r.contact_phone}`}>
                                    <Phone size={12} /> {r.contact_phone}
                                  </a>
                                )}
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            )}

            {data.totalPages > 1 && (
              <div className="pagination">
                <button
                  type="button"
                  className="btn-ghost"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  Previous
                </button>
                <span style={{ fontSize: "0.86rem", color: "#475569" }}>
                  Page <strong>{page}</strong> of <strong>{data.totalPages}</strong>
                </span>
                <button
                  type="button"
                  className="btn-ghost"
                  disabled={page >= data.totalPages}
                  onClick={() => setPage((p) => Math.min(data.totalPages, p + 1))}
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </main>

      <footer className="footer">
        Data sourced from official KSRTC Karnataka Bus Station Timetable PDFs (
        <a
          href="https://ksrtc.karnataka.gov.in/new-page/Bus%20station%20wise%20services/en"
          target="_blank"
          rel="noreferrer"
          style={{ color: "#b91c1c", fontWeight: 600 }}
        >
          ksrtc.karnataka.gov.in
        </a>
        ). Always verify live departures on{" "}
        <a href="https://ksrtc.in" target="_blank" rel="noreferrer" style={{ color: "#b91c1c" }}>
          ksrtc.in
        </a>{" "}
        or KSRTC Helpline 080-26252625.
      </footer>
    </div>
  );
}
