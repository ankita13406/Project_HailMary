import React, { useState } from "react";
import { api, evidenceUrl } from "../api.js";
import StatusChip from "./StatusChip.jsx";

// Findings for the visit. Technicians can add photos to a blocked finding and resubmit it.
export default function FindingsList({ findings, role, onChanged }) {
  if (!findings.length) return <section className="card"><div className="eyebrow">FINDINGS</div><p className="muted">No findings yet.</p></section>;
  return (
    <section className="card">
      <div className="eyebrow">FINDINGS</div>
      {findings.map((f) => <FindingRow key={f.id} f={f} role={role} onChanged={onChanged} />)}
    </section>
  );
}

function FindingRow({ f, role, onChanged }) {
  const [evidence, setEvidence] = useState(null);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const toggleEvidence = async () => setEvidence(evidence ? null : await api.listEvidence(f.id));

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
      {evidence && (
        <div className="thumbs">
          {evidence.length === 0 && <span className="muted">No evidence uploaded.</span>}
          {evidence.map((e) => e.kind.includes("video")
            ? <video key={e.id} src={evidenceUrl(e.url)} controls width="160" />
            : <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}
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
