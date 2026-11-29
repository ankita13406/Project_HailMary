import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

const VISIT = "V-1001";
const ROLES = ["customer", "technician", "advisor"];

// Role lives in the URL (?role=customer) so you can open three windows side by side for the demo.
function useRole() {
  const [role, setRole] = useState(new URLSearchParams(window.location.search).get("role") || "customer");
  const change = (r) => {
    const url = new URL(window.location.href);
    url.searchParams.set("role", r);
    window.history.replaceState({}, "", url);
    setRole(r);
  };
  return [role, change];
}

// Poll every 2 seconds. Simple, reliable, looks live in the demo.
function usePolling(fn, ms = 2000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const run = useCallback(async () => {
    try { setData(await fn()); setError(null); } catch (e) { setError(e.message); }
  }, [fn]);
  useEffect(() => { run(); const t = setInterval(run, ms); return () => clearInterval(t); }, [run, ms]);
  return { data, error, refresh: run };
}

export default function App() {
  const [role, setRole] = useRole();
  const health = usePolling(api.health, 5000);
  const visit = usePolling(useCallback(() => api.visit(VISIT), []));

  return (
    <div className="page">
      <header>
        <div>
          <h1>REPAIRX</h1>
          <p className="tag">Your Car. Your Approval. Your Control.</p>
        </div>
        <div className="roles">
          {ROLES.map((r) => (
            <button key={r} className={r === role ? "active" : ""} onClick={() => setRole(r)}>{r}</button>
          ))}
        </div>
      </header>

      <section className="card">
        <b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}
        <button className="ghost" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      <section className="card">
        <h2>{role} view (Day 1 scaffold)</h2>
        {visit.data ? (
          <>
            <p>Visit {visit.data.id} · {visit.data.vehicle}</p>
            <p>Consent profile: routine auto-approve = {String(visit.data.profile.routine_auto_approve)}, limit = ₹{visit.data.profile.spend_limit_inr}, safety work always asks.</p>
            <p>Running total of approved extras: ₹{visit.data.running_total_inr} · Findings: {visit.data.findings.length}</p>
            <p className="note">Next (Day 2+): replace this panel with the real {role} screen. See docs/API_CONTRACT.md.</p>
          </>
        ) : <p>Loading...</p>}
      </section>
    </div>
  );
}
