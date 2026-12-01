import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import ProfileCard from "./components/ProfileCard.jsx";
import FindingForm from "./components/FindingForm.jsx";
import FindingsList from "./components/FindingsList.jsx";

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
  const v = visit.data;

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

      <section className="card status">
        <span><b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}</span>
        {health.data && <span className="muted"> · AI explanation: {health.data.llm_configured ? "live model" : "template only"}</span>}
        {v && <span className="muted"> · Visit {v.id} · approved extras so far: ₹{v.running_total_inr}</span>}
        <button className="ghost right" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      {!v && <p>Loading...</p>}
      {v && (
        <>
          {role === "customer" && <ProfileCard visitId={VISIT} profile={v.profile} editable onSaved={visit.refresh} />}
          {role === "technician" && (
            <>
              <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />
              <FindingForm visitId={VISIT} onDone={visit.refresh} />
            </>
          )}
          {role === "advisor" && <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />}
          <FindingsList findings={v.findings} role={role} onChanged={visit.refresh} />
          <p className="note">Next (Day 3): customer approval cards and the advisor alert view.</p>
        </>
      )}
    </div>
  );
}
