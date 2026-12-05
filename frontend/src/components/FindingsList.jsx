import React, { useState } from "react";
import { api, evidenceUrl } from "../api.js";
import StatusChip from "./StatusChip.jsx";
import VerificationPanel from "./VerificationPanel.jsx";
import CompletionForm from "./CompletionForm.jsx";

// the technician can submit completion proof from these statuses
const CAN_COMPLETE = ["AUTO_APPROVED", "APPROVED", "COMPLETION_INCOMPLETE", "EXTRA_DECLINED"];

// Findings for the visit. Technicians can add photos to a blocked finding and resubmit it.
export default function FindingsList({ findings, role, onChanged, title = "FINDINGS", showHistory = false }) {
  if (!findings.length) return <section className="card"><div className="eyebrow">{title}</div><p className="muted">Nothing here yet.</p></section>;
  return (
    <section className="card">
      <div className="eyebrow">{title}</div>
      {findings.map((f) => <FindingRow key={f.id} f={f} role={role} onChanged={onChanged} showHistory={showHistory} />)}
    </section>
  );
}

const ACTORS = { customer: "Customer", system: "System", advisor: "Advisor" };

function FindingRow({ f, role, onChanged, showHistory }) {
  const [history, setHistory] = useState(null);
  const [evidence, setEvidence] = useState(null);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const toggleEvidence = async () => setEvidence(evidence ? null : await api.listEvidence(f.id));
  const toggleHistory = async () => setHistory(history ? null : await api.decisions(f.id));

  const resubmit = async () => {
    setBusy(true); setError("");
    try {
      for (const file of files) await api.uploadEvidence(f.id, file, file.type.startsWith("video") ? "finding_video" : "finding_photo");
      await api.submitFinding(f.id);
      setFiles([]); onChanged && onChanged();
    } catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className="finding">
      <div className="row between">
        <div><b>{f.repair_id}</b> · {f.title} · ₹{f.estimated_cost_inr}</div>
        <StatusChip status={f.status} />
      </div>
      <p className="muted">{f.category === "safety" ? "Safety-related" : "Routine"} · {f.photo_count} photo(s) · {f.policy_reason}</p>
      <button className="link" onClick={toggleEvidence}>{evidence ? "Hide evidence" : "Show evidence"}</button>
      {showHistory && <>{" · "}<button className="link" onClick={toggleHistory}>{history ? "Hide decision history" : "Decision history"}</button></>}
      {history && (
        <ul className="history">
          {history.length === 0 && <li className="muted">No decisions recorded.</li>}
          {history.map((h) => (
            <li key={h.id}><b>{ACTORS[h.actor] || h.actor}</b>: {h.decision}{h.amount_inr ? ` ₹${h.amount_inr}` : ""}{h.note ? ` (${h.note})` : ""} <span className="muted">{new Date(h.created_at).toLocaleTimeString()}</span></li>
          ))}
        </ul>
      )}
      {evidence && (
        <div className="thumbs">
          {evidence.length === 0 && <span className="muted">No evidence uploaded.</span>}
          {evidence.map((e) => e.kind.includes("video")
            ? <video key={e.id} src={evidenceUrl(e.url)} controls width="160" />
            : <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}
      <VerificationPanel v={f.verification} />
      {role === "technician" && CAN_COMPLETE.includes(f.status) && <CompletionForm f={f} onDone={onChanged} />}
      {role === "technician" && f.status === "BLOCKED_NEEDS_PHOTOS" && (
        <div className="row wrap">
          <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4" onChange={(e) => setFiles([...e.target.files])} />
          <button className="primary" disabled={busy || files.length === 0} onClick={resubmit}>{busy ? "Sending..." : "Upload and submit again"}</button>
          {error && <span className="bad">{error}</span>}
        </div>
      )}
    </div>
  );
}
