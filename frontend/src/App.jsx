import React, { useCallback, useState } from "react";
import { api } from "./api.js";
import { useRole, usePolling } from "./hooks.js";
import ProfileCard from "./components/ProfileCard.jsx";
import FindingForm from "./components/FindingForm.jsx";
import FindingsList from "./components/FindingsList.jsx";
import CustomerView from "./components/CustomerView.jsx";
import AdvisorView from "./components/AdvisorView.jsx";
import NotificationFeed from "./components/NotificationFeed.jsx";
import AuditPanel from "./components/AuditPanel.jsx";
import ReportView from "./components/ReportView.jsx";
import EtaPanel from "./components/EtaPanel.jsx";
import Logo from "./components/Logo.jsx";
import "./polish.css";

const VISIT = "V-1001";
const ROLES = ["customer", "technician", "advisor"];

export default function App() {
  const [role, setRole] = useRole();
  const [showReport, setShowReport] = useState(false);
  const health = usePolling(api.health, 5000);
  const visit = usePolling(useCallback(() => api.visit(VISIT), []));
  const v = visit.data;

  return (
    <div className="page">
      <header className="no-print">
        <div className="brand">
          <Logo />
          <div>
            <h1>REPAIRX</h1>
            <p className="tag">Your Car. Your Approval. Your Control.</p>
          </div>
        </div>
        <div className="roles">
          {ROLES.map((r) => (
            <button key={r} className={r === role ? "active" : ""} onClick={() => setRole(r)}>{r}</button>
          ))}
        </div>
      </header>

      <section className="card status no-print">
        <span><b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}</span>
        {health.data && <span className="muted"> · AI explanation: {health.data.llm_configured ? "live model" : "template only"}</span>}
        {health.data && (health.data.image_hashing
          ? <span className="muted"> · Reused-photo check: on</span>
          : <span className="bad"> · Reused-photo check: OFF (run pip install -r requirements.txt)</span>)}
        {v && <span className="muted"> · Visit {v.id} · approved extras so far: ₹{v.running_total_inr}</span>}
        <button className="ghost right" onClick={() => setShowReport((s) => !s)}>{showReport ? "Back to screens" : "Repair record"}</button>
        <button className="ghost" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      {!v && <p>Loading...</p>}
      {v && showReport && <ReportView visitId={VISIT} />}
      {v && !showReport && <EtaPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
      {v && !showReport && role === "customer" && <CustomerView visit={v} onChanged={visit.refresh} />}
      {v && !showReport && role === "advisor" && <AdvisorView visit={v} onChanged={visit.refresh} />}
      {v && !showReport && role === "technician" && (
        <>
          <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />
          <FindingForm visitId={VISIT} onDone={visit.refresh} />
          <FindingsList findings={v.findings} role="technician" onChanged={visit.refresh} />
          <NotificationFeed visitId={VISIT} audience="technician" />
        </>
      )}
      {v && !showReport && <AuditPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
      <footer className="site-foot no-print">REPAIRX · Tek Qubit prototype · demo data is simulated</footer>
    </div>
  );
}
