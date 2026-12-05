import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import ProfileCard from "./ProfileCard.jsx";
import FindingsList from "./FindingsList.jsx";
import NotificationFeed from "./NotificationFeed.jsx";
import StatusChip from "./StatusChip.jsx";
import VerificationPanel from "./VerificationPanel.jsx";

const needsAdvisor = (f) => f.status === "CLARIFICATION_REQUESTED" || (f.status === "DECLINED" && f.category === "safety");

export default function AdvisorView({ visit, onChanged }) {
  const attention = visit.findings.filter(needsAdvisor);
  const reviews = visit.findings.filter((f) => f.status === "COMPLETION_REVIEW" || f.status === "EXTRA_DECLINED");
  const rest = visit.findings.filter((f) => !needsAdvisor(f) && !reviews.includes(f) && f.status !== "DRAFT");
  return (
    <>
      <section className="card">
        <div className="eyebrow">NEEDS YOUR ATTENTION ({attention.length})</div>
        {attention.length === 0 && <p className="muted">No open questions or declined safety repairs.</p>}
        {attention.map((f) => <AttentionItem key={f.id} f={f} onChanged={onChanged} />)}
      </section>
      <section className="card">
        <div className="eyebrow">DOCUMENTATION REVIEW ({reviews.length})</div>
        {reviews.length === 0 && <p className="muted">No completion documents need review.</p>}
        {reviews.map((f) => (
          <div className="attention" key={f.id}>
            <div className="row between"><b>{f.repair_id} · {f.title}</b><StatusChip status={f.status} /></div>
            {f.status === "EXTRA_DECLINED" && <p><b>The customer declined the extra charge.</b> Please follow up. The technician can submit a corrected bill.</p>}
            <VerificationPanel v={f.verification} />
          </div>
        ))}
      </section>
      <NotificationFeed visitId={visit.id} audience="advisor" />
      <FindingsList findings={rest} role="advisor" onChanged={onChanged} title="OTHER FINDINGS" showHistory />
      <ProfileCard visitId={visit.id} profile={visit.profile} editable={false} />
    </>
  );
}

function AttentionItem({ f, onChanged }) {
  const [history, setHistory] = useState([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const declined = f.status === "DECLINED";

  useEffect(() => { api.decisions(f.id).then(setHistory).catch(() => {}); }, [f.id, f.status]);
  const question = [...history].reverse().find((h) => h.actor === "customer" && h.decision === "ASK");

  const send = async (reopen) => {
    setBusy(true); setError("");
    try { await api.advisorReply(f.id, message.trim(), reopen); setMessage(""); onChanged(); }
    catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className={`attention ${declined ? "warn" : ""}`}>
      <div className="row between"><b>{f.repair_id} · {f.title} · ₹{f.estimated_cost_inr}</b><StatusChip status={f.status} /></div>
      {declined
        ? <p><b>Customer declined a safety-related repair.</b> Contact them. REPAIRX does not say whether the vehicle is safe to drive.</p>
        : <p><b>Customer question:</b> {question?.note || "(no text)"}</p>}
      <textarea rows="2" placeholder={declined ? "Note about your follow-up" : "Your reply to the customer"} value={message} onChange={(e) => setMessage(e.target.value)} />
      <div className="row wrap">
        <button className="primary" disabled={busy || !message.trim()} onClick={() => send(false)}>{declined ? "Log follow-up" : "Send reply"}</button>
        {declined && <button className="outline" disabled={busy || !message.trim()} onClick={() => send(true)}>Log follow-up and reopen for customer</button>}
        {error && <span className="bad">{error}</span>}
      </div>
    </div>
  );
}
