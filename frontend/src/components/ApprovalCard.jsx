import React, { useEffect, useState } from "react";
import { api, evidenceUrl } from "../api.js";

// The customer's decision screen for ONE finding: reason, evidence, cost, and Approve / Decline / Ask.
export default function ApprovalCard({ f, onDecided }) {
  const [evidence, setEvidence] = useState([]);
  const [history, setHistory] = useState([]);
  const [asking, setAsking] = useState(false);
  const [question, setQuestion] = useState("");
  const [confirmDecline, setConfirmDecline] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const safety = f.category === "safety";
  const ex = f.explanation;

  useEffect(() => { api.listEvidence(f.id).then(setEvidence).catch(() => {}); }, [f.id]);
  // Reload the conversation whenever the status changes (question sent, advisor replied, reopened).
  useEffect(() => { api.decisions(f.id).then(setHistory).catch(() => {}); }, [f.id, f.status]);

  const lastQuestion = [...history].reverse().find((h) => h.actor === "customer" && h.decision === "ASK");
  const lastAdvisor = [...history].reverse().find((h) => h.actor === "advisor");

  const decide = async (decision, note) => {
    setBusy(true); setError("");
    try {
      const r = await api.decide(f.id, decision, note);
      // close the forms: the decision has been recorded
      setAsking(false); setQuestion(""); setConfirmDecline(false);
      api.decisions(f.id).then(setHistory).catch(() => {});
      onDecided(f, decision, r);
    } catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className="approval">
      <div className="row between">
        <div className="eyebrow">APPROVAL NEEDED</div>
        <span className="muted">{f.repair_id}</span>
      </div>
      <h3>{f.title}</h3>
      <div className="row">
        <span className={`tag ${safety ? "safety" : ""}`}>{safety ? "Safety-related" : "Routine"}</span>
        <span className="price">₹{f.estimated_cost_inr}</span>
        <span className="muted">estimate</span>
      </div>

      {ex && (
        <div className="explain">
          <p>{ex.summary}</p>
          <p>{ex.why_recommended}</p>
          <p className="muted small">{ex.limits} ({ex.source === "llm" ? "AI-assisted wording" : "template wording"})</p>
        </div>
      )}
      <p className="reason">{f.policy_reason}</p>

      {evidence.length > 0 && (
        <div className="thumbs">
          {evidence.map((e) => e.kind.includes("video")
            ? <video key={e.id} src={evidenceUrl(e.url)} controls width="180" />
            : <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}

      {f.status === "CLARIFICATION_REQUESTED" && (
        <div className="sent" role="status">
          <b>Question sent to the service advisor.</b>
          {lastQuestion?.note && <div>You asked: “{lastQuestion.note}”</div>}
          <div className="muted">You can wait for the answer, or decide now.</div>
        </div>
      )}
      {f.status === "PENDING_APPROVAL" && lastAdvisor?.note && (
        <div className="sent" role="status">
          <b>Advisor:</b> {lastAdvisor.note}
        </div>
      )}

      {!asking && !confirmDecline && (
        <div className="row wrap">
          <button className="primary" disabled={busy} onClick={() => decide("APPROVE")}>Approve</button>
          <button className="outline" disabled={busy} onClick={() => (safety ? setConfirmDecline(true) : decide("DECLINE"))}>Decline</button>
          <button className="outline" disabled={busy} onClick={() => setAsking(true)}>{f.status === "CLARIFICATION_REQUESTED" ? "Ask another question" : "Ask"}</button>
        </div>
      )}

      {confirmDecline && (
        <div className="warn">
          <p>Declining a safety-related repair: a service advisor will contact you. REPAIRX cannot tell you whether the vehicle is safe to drive.</p>
          <div className="row">
            <button className="primary" disabled={busy} onClick={() => decide("DECLINE")}>Confirm decline</button>
            <button className="outline" onClick={() => setConfirmDecline(false)}>Go back</button>
          </div>
        </div>
      )}

      {asking && (
        <div>
          <textarea rows="2" placeholder="Type your question" value={question} onChange={(e) => setQuestion(e.target.value)} />
          <div className="row">
            <button className="primary" disabled={busy || !question.trim()} onClick={() => decide("ASK", question.trim())}>{busy ? "Sending..." : "Send question"}</button>
            <button className="outline" onClick={() => setAsking(false)}>Cancel</button>
          </div>
        </div>
      )}
      {error && <p className="bad">Problem: {error}</p>}
    </div>
  );
}
