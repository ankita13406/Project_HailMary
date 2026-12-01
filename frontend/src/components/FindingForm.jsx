import React, { useState } from "react";
import { api } from "../api.js";
import StatusChip from "./StatusChip.jsx";

// Quick-fill presets for the demo. Everything stays editable.
const PRESETS = [
  { code: "CABIN_AIR_FILTER", label: "Cabin air filter", category: "routine", replacement: true, cost: 400, note: "Cabin air filter is dirty." },
  { code: "BRAKE_PAD_FRONT", label: "Front brake pads", category: "safety", replacement: true, cost: 1800, note: "Front brake pads worn below service limit." },
  { code: "WIPER_BLADES", label: "Wiper blades", category: "routine", replacement: true, cost: 500, note: "Wiper blades are torn and smear the glass." },
];

const blank = (p) => ({ component_code: p.code, title: `Replace ${p.label.toLowerCase()}`, technician_note: p.note,
  category: p.category, is_replacement: p.replacement, estimated_cost_inr: p.cost });

export default function FindingForm({ visitId, onDone }) {
  const [form, setForm] = useState(blank(PRESETS[0]));
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const set = (k, v) => setForm({ ...form, [k]: v });

  const send = async (e) => {
    e.preventDefault();
    setBusy(true); setError(""); setResult(null);
    try {
      const draft = await api.createDraft(visitId, { ...form, estimated_cost_inr: Number(form.estimated_cost_inr) });
      for (const f of files) {
        await api.uploadEvidence(draft.id, f, f.type.startsWith("video") ? "finding_video" : "finding_photo");
      }
      const submitted = await api.submitFinding(draft.id);
      setResult(submitted);
      setFiles([]);
      e.target.reset();
      onDone && onDone();
    } catch (err) { setError(err.message); }
    setBusy(false);
  };

  return (
    <section className="card">
      <div className="eyebrow">LOG A FINDING</div>
      <div className="row wrap">
        <span className="muted">Quick fill:</span>
        {PRESETS.map((p) => (
          <button type="button" key={p.code} className="ghost" onClick={() => { setForm(blank(p)); setResult(null); setError(""); }}>{p.label}</button>
        ))}
      </div>

      <form onSubmit={send} className="form">
        <label>Component code<input value={form.component_code} onChange={(e) => set("component_code", e.target.value.toUpperCase().replace(/\s+/g, "_"))} required /></label>
        <label>Title<input value={form.title} onChange={(e) => set("title", e.target.value)} required /></label>
        <label>Technician's note<textarea rows="2" value={form.technician_note} onChange={(e) => set("technician_note", e.target.value)} required /></label>
        <div className="row wrap">
          <label>Category
            <select value={form.category} onChange={(e) => set("category", e.target.value)}>
              <option value="routine">Routine</option>
              <option value="safety">Safety-related</option>
            </select>
          </label>
          <label>Estimated cost (₹)
            <input type="number" min="1" value={form.estimated_cost_inr} onChange={(e) => set("estimated_cost_inr", e.target.value)} required />
          </label>
          <label className="check"><input type="checkbox" checked={form.is_replacement} onChange={(e) => set("is_replacement", e.target.checked)} /> Replacement</label>
        </div>
        <label>Photos / video of the existing part
          <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4" onChange={(e) => setFiles([...e.target.files])} />
        </label>
        {files.length > 0 && <p className="muted">{files.length} file(s) selected: {files.map((f) => f.name).join(", ")}</p>}
        <button className="primary" disabled={busy}>{busy ? "Sending..." : "Send to policy engine"}</button>
      </form>

      {error && <p className="bad">Problem: {error}</p>}
      {result && <FindingResult f={result} />}
    </section>
  );
}

export function FindingResult({ f }) {
  return (
    <div className="result">
      <div className="row"><b>{f.repair_id}</b> <StatusChip status={f.status} /></div>
      <p>{f.policy_reason}</p>
      {f.status === "BLOCKED_NEEDS_PHOTOS" && <p className="bad">Add a photo of the existing part, then submit again from the list below.</p>}
      {f.explanation && (
        <div className="explain">
          <div className="eyebrow">PLAIN-LANGUAGE EXPLANATION ({f.explanation.source === "llm" ? "AI-assisted" : "template"})</div>
          <p>{f.explanation.summary}</p>
          <p>{f.explanation.why_recommended}</p>
          <p className="muted">{f.explanation.limits}</p>
        </div>
      )}
    </div>
  );
}
