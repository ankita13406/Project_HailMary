import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import VerificationPanel from "./VerificationPanel.jsx";

// Technician: submit proof that the approved work was done. Photos are uploaded first, then the details.
export default function CompletionForm({ f, onDone }) {
  const [cost, setCost] = useState(f.approved_amount_inr ?? f.estimated_cost_inr);
  const [maker, setMaker] = useState("");
  const [partNo, setPartNo] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [afterFile, setAfterFile] = useState(null);
  const [removedFile, setRemovedFile] = useState(null);
  const [existing, setExisting] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => { api.completion(f.id).then((c) => setExisting(c.evidence)).catch(() => {}); }, [f.id, f.status]);
  const hasAfter = existing.some((e) => e.kind === "after_photo");

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      if (afterFile) await api.uploadEvidence(f.id, afterFile, "after_photo", "completion");
      if (removedFile) await api.uploadEvidence(f.id, removedFile, "removed_part_photo", "completion");
      const r = await api.submitCompletion(f.id, {
        actual_cost_inr: Number(cost), part_manufacturer: maker.trim() || null, part_number: partNo.trim() || null,
        technician_confirmed: confirmed,
      });
      setResult(r.verification);
      setAfterFile(null); setRemovedFile(null);
      e.target.reset();
      onDone && onDone();
    } catch (err) { setError(err.message); }
    setBusy(false);
  };

  return (
    <form className="completion form" onSubmit={submit}>
      <div className="eyebrow">SUBMIT COMPLETION PROOF</div>
      <p className="muted">{hasAfter ? `After photo already uploaded (${existing.filter((x) => x.kind === "after_photo").length}).` : "No after photo uploaded yet."}</p>
      <div className="row wrap">
        <label>Final cost (₹)<input type="number" min="1" value={cost} onChange={(e) => setCost(e.target.value)} required /></label>
        <label>Part manufacturer<input value={maker} onChange={(e) => setMaker(e.target.value)} placeholder="e.g. Brand X" /></label>
        <label>Part number<input value={partNo} onChange={(e) => setPartNo(e.target.value)} placeholder="e.g. ABC123" /></label>
      </div>
      <label>After photo (the finished work)<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setAfterFile(e.target.files[0] || null)} /></label>
      <label>Removed old part photo (optional)<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setRemovedFile(e.target.files[0] || null)} /></label>
      <label className="check"><input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} /> I confirm the approved work is complete</label>
      <div className="row"><button className="primary" disabled={busy}>{busy ? "Submitting..." : "Submit completion proof"}</button></div>
      {error && <p className="bad">Problem: {error}</p>}
      {result && <VerificationPanel v={result} />}
    </form>
  );
}
