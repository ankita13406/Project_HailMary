import React, { useCallback, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../hooks.js";

const TONE = { delayed: "accent", waiting_customer: "grey", on_track: "dark", done: "dark", no_work: "grey" };
const BUTTONS = [
  ["part_delayed", "Part delayed"], ["part_arrived", "Part arrived"],
  ["customer_slow", "Customer slow to respond"], ["customer_replied", "Customer replied"],
];

function readyText(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  const sameDay = d.toDateString() === new Date().toDateString();
  const t = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return sameDay ? `about ${t} today` : `about ${d.toLocaleDateString([], { day: "numeric", month: "short" })}, ${t}`;
}

// Rules-based estimated ready time. The buttons only exist in demo mode and are recorded in the audit log.
export default function EtaPanel({ visitId, demoMode }) {
  const { data: eta, refresh } = usePolling(useCallback(() => api.eta(visitId), [visitId]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  if (!eta) return null;

  const press = async (event) => {
    setBusy(true); setError(null);
    try { await api.simulate(visitId, event); refresh(); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  return (
    <section className="card eta" aria-label="Estimated ready time">
      <div className="eyebrow">ESTIMATED READY TIME</div>
      <div className="row wrap">
        <span className={`chip ${TONE[eta.state] || "grey"}`}>{eta.headline}</span>
        {eta.ready_at && <span className="muted">Ready {readyText(eta.ready_at)}</span>}
      </div>
      <ul className="history">{eta.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>
      <p className="muted small">{eta.note}</p>
      {demoMode && (
        <div className="row wrap no-print">
          <span className="label">DEMO SIMULATION</span>
          {BUTTONS.map(([ev, label]) => <button key={ev} className="ghost" disabled={busy} onClick={() => press(ev)}>{label}</button>)}
          {error && <span className="bad">{error}</span>}
        </div>
      )}
    </section>
  );
}
