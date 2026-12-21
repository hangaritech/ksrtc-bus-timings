import React, { useEffect, useState } from "react";
import { Building2, ExternalLink, Phone, Search } from "lucide-react";
import { fetchStations } from "../api.js";

export default function StationsDirectory({ onSelectStation }) {
  const [query, setQuery] = useState("");
  const [stations, setStations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const t = setTimeout(async () => {
      setLoading(true);
      try {
        const data = await fetchStations(query);
        if (!cancelled) setStations(data.stations || []);
      } catch {
        if (!cancelled) setStations([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 150);
    return () => {
      cancelled = true;
      clearTimeout(t);
    };
  }, [query]);

  return (
    <div>
      <div className="search-card">
        <div className="field-group">
          <label className="field-label">
            <Search size={13} /> Filter Bus Stands ({stations.length})
          </label>
          <input
            type="text"
            className="text-input"
            placeholder="Search by bus stand name or division (e.g., Bengaluru, Mysuru, Hassan, Dharmasthala)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      {loading ? (
        <div className="empty-state" style={{ marginTop: 16 }}>
          Loading KSRTC bus stations...
        </div>
      ) : (
        <div className="stations-grid">
          {stations.map((st) => (
            <div key={st.id} className="station-card">
              <div>
                <h3 style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                  <span>{st.name}</span>
                  <span
                    style={{
                      fontSize: "0.66rem",
                      fontWeight: 700,
                      padding: "2px 7px",
                      borderRadius: 999,
                      background: st.corporation === "NWKRTC" ? "#dbeafe" : "#fee2e2",
                      color: st.corporation === "NWKRTC" ? "#1e40af" : "#991b1b",
                    }}
                  >
                    {st.corporation || "KSRTC"}
                  </span>
                </h3>
                <div className="station-card-meta">
                  {st.division && <span>{st.division}</span>}
                  <span>
                    <Building2 size={12} style={{ verticalAlign: "-2px", marginRight: 4 }} />
                    {st.row_count > 0
                      ? `${st.row_count.toLocaleString()} departures indexed`
                      : `PDF unavailable (${st.parse_status})`}
                  </span>
                  {st.contact_phone && (
                    <a href={`tel:${st.contact_phone}`} style={{ color: "#b91c1c", fontWeight: 600 }}>
                      <Phone size={12} style={{ verticalAlign: "-2px", marginRight: 4 }} />
                      {st.contact_phone}
                    </a>
                  )}
                </div>
              </div>

              <div className="station-card-actions">
                <button
                  type="button"
                  className="btn-primary"
                  style={{ padding: "7px 12px", fontSize: "0.8rem" }}
                  disabled={st.row_count === 0}
                  onClick={() => onSelectStation(st)}
                >
                  View Timings
                </button>
                <a
                  href={st.pdf_url}
                  target="_blank"
                  rel="noreferrer"
                  style={{
                    fontSize: "0.78rem",
                    fontWeight: 600,
                    color: "#475569",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 4,
                  }}
                >
                  Official PDF <ExternalLink size={12} />
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
