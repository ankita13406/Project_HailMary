import React, { useState } from "react";
import ProfileCard from "./ProfileCard.jsx";
import ApprovalCard from "./ApprovalCard.jsx";
import ExtraApprovalCard from "./ExtraApprovalCard.jsx";
import FindingsList from "./FindingsList.jsx";
import NotificationFeed from "./NotificationFeed.jsx";

const WAITING = ["PENDING_APPROVAL", "CLARIFICATION_REQUESTED"];
const EXTRA = "ADDITIONAL_APPROVAL_PENDING";

export default function CustomerView({ visit, onChanged }) {
  const [flash, setFlash] = useState(null);
  const waiting = visit.findings.filter((f) => WAITING.includes(f.status));
  const extras = visit.findings.filter((f) => f.status === EXTRA);
  const rest = visit.findings.filter((f) => !WAITING.includes(f.status) && f.status !== EXTRA && f.status !== "DRAFT");

  const decided = (f, decision, result) => {
    setFlash({ id: f.id, text: `${f.repair_id}: ${result.customer_message}`, warn: result.escalated_to_advisor });
    onChanged();
  };

  return (
    <>
      <ProfileCard visitId={visit.id} profile={visit.profile} editable onSaved={onChanged} />
      {flash && (
        <div className={`flash ${flash.warn ? "warn" : ""}`} role="status">
          {flash.text} <button className="link" onClick={() => setFlash(null)}>Dismiss</button>
        </div>
      )}
      <section className="card">
        <div className="eyebrow">WAITING FOR YOUR DECISION ({waiting.length})</div>
        {waiting.length === 0 && <p className="muted">Nothing needs your approval right now.</p>}
        {waiting.map((f) => <ApprovalCard key={f.id} f={f} onDecided={decided} />)}
      </section>
      {extras.length > 0 && (
        <section className="card">
          <div className="eyebrow">EXTRA APPROVAL NEEDED ({extras.length})</div>
          {extras.map((f) => (
            <ExtraApprovalCard key={f.id} f={f} onDecided={(g, d) => {
              setFlash({ id: g.id, text: d === "APPROVE" ? `${g.repair_id}: Extra approved. The documents are being re-checked.` : `${g.repair_id}: Extra declined. The dealership has been told.`, warn: false });
              onChanged();
            }} />
          ))}
        </section>
      )}
      <FindingsList findings={rest} role="customer" onChanged={onChanged} title="DECIDED AND AUTO-APPROVED" showHistory />
      <NotificationFeed visitId={visit.id} audience="customer" />
    </>
  );
}
