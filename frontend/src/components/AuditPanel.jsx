import React, { useCallback, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../hooks.js";

const detail = (p) => Object.entries(p).filter(([k]) => k !== "tampered").slice(0, 3).map(([k, v]) => `${k}: ${v}`).join(" · ");

// Shows the tamper-evident record. Verify checks every hash; the demo button silently edits entry 3.
export default function AuditPanel({ visitId, demoMode }) {
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const { data: entries, refresh } = usePolling(useCallback(() => (open ? api.audit(visitId) : Promise.resolve([])), [visitId, open]));

  const verify = async () => { setBusy(true); setResult(await api.verifyAudit(visitId)); setBusy(false); refresh(); };
  const tamper = async () => { setBusy(true); await api.tamper(visitId, 3); setResult(await api.verifyAudit(visitId)); setBusy(false); refresh(); };

  return (
    <section className="card">
      <div className="row between">
        <div className="eyebrow">TAMPER-EVIDENT RECORD</div>
        <button className="link" onClick={() => setOpen(!open)}>{open ? "Hide entries" : "Show entries"}</button>
      </div>
      <p className="muted">Each entry includes the hash of the one before it, so changing an old entry breaks the chain from that point. This shows records were not altered afterwards; it does not prove the repair itself.</p>
      <div className="row wrap">
        <button className="primary" disabled={busy} onClick={verify}>Verify record</button>
        {demoMode && <button className="outline" disabled={busy} onClick={tamper}>Demo: tamper with entry 3</button>}
        {result && (result.ok
          ? <span className="ok" role="status">Record intact ({result.checked} entries checked)</span>
          : <span className="bad" role="status">Record altered at entry {result.first_bad_seq}</span>)}
      </div>
      {open && (
        <table className="audit">
          <thead><tr><th>#</th><th>Event</th><th>Details</th><th>Hash</th></tr></thead>
          <tbody>
            {(entries || []).map((e) => (
              <tr key={e.seq} className={e.payload.tampered ? "tampered" : ""}>
                <td>{e.seq}</td><td>{e.event_type}</td><td>{detail(e.payload)}</td><td className="mono">{e.entry_hash.slice(0, 10)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
