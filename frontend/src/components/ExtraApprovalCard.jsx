import React, { useEffect, useState } from "react";
import { api, evidenceUrl } from "../api.js";

// The customer decides about an extra amount (or changed work) found at completion. Not approved unless approved here.
export default function ExtraApprovalCard({ f, onDecided }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api.completion(f.id).then(setData).catch(() => {}); }, [f.id, f.status]);
  const extra = f.verification?.extra_authorization_inr || 0;
  const actual = data?.completion?.actual_cost_inr;

  const decide = async (decision) => {
    setBusy(true); setError("");
    try { await api.extraDecision(f.id, decision); onDecided(f, decision); }
    catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className="approval">
      <div className="row between"><div className="eyebrow">EXTRA APPROVAL NEEDED</div><span className="muted">{f.repair_id}</span></div>
      <h3>{f.title}</h3>
      {extra > 0 ? (
        <div className="amounts">
          <div><div className="label">YOU APPROVED</div><div className="price">₹{f.approved_amount_inr}</div></div>
          <div><div className="label">FINAL BILL</div><div className="price">₹{actual ?? "..."}</div></div>
          <div><div className="label">EXTRA TO APPROVE</div><div className="price accent">₹{extra}</div></div>
        </div>
      ) : (
        <p><b>The completed work differs from what you approved.</b></p>
      )}
      <p className="reason">The dealership cannot treat this as approved unless you approve it.</p>
      {f.verification?.reasons?.length > 0 && <ul className="reasons">{f.verification.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}
      {data?.evidence?.length > 0 && (
        <div className="thumbs">
          {data.evidence.map((e) => <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}
      <div className="row wrap">
        <button className="primary" disabled={busy} onClick={() => decide("APPROVE")}>{extra > 0 ? `Approve extra ₹${extra}` : "Approve changed work"}</button>
        <button className="outline" disabled={busy} onClick={() => decide("DECLINE")}>Decline extra</button>
      </div>
      {error && <p className="bad">Problem: {error}</p>}
    </div>
  );
}
