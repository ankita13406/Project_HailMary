import React, { useCallback } from "react";
import { api, evidenceUrl } from "../api.js";
import { usePolling } from "../hooks.js";
import StatusChip from "./StatusChip.jsx";
import VerificationPanel from "./VerificationPanel.jsx";

const inr = (n) => (n == null ? "-" : `₹${n}`);
const short = (h) => (h ? `${h.slice(0, 10)}…` : "");

function Photos({ title, items }) {
  return (
    <div className="photocol">
      <div className="label">{title}</div>
      {items.length === 0 && <p className="muted small">No photo on record.</p>}
      {items.map((p) => (
        <figure key={p.id} className="shot">
          <img src={evidenceUrl(p.url)} alt={`${title}: ${p.filename}`} />
          <figcaption className="mono small">SHA-256 {short(p.sha256)}</figcaption>
        </figure>
      ))}
    </div>
  );
}

function Repair({ r }) {
  const diff = r.cost_difference_inr;
  return (
    <section className="card repair">
      <div className="row between">
        <div>
          <div className="eyebrow">{r.repair_id} · {r.category.toUpperCase()}</div>
          <h3 style={{ margin: "2px 0" }}>{r.title}</h3>
        </div>
        <StatusChip status={r.status} />
      </div>
      <p className="muted">{r.status_label}</p>
      {r.explanation?.summary && <p>{r.explanation.summary}</p>}

      <div className="amounts">
        <div><div className="label">APPROVED</div><div className="price">{inr(r.approved_amount_inr)}</div></div>
        <div><div className="label">ACTUAL</div><div className={`price ${diff > 0 ? "accent" : ""}`}>{inr(r.actual_cost_inr)}</div></div>
        {diff != null && diff !== 0 && <div><div className="label">DIFFERENCE</div><div className="price accent">{diff > 0 ? "+" : ""}{inr(diff)}</div></div>}
      </div>
      {r.part && (r.part.part_number || r.part.manufacturer) && (
        <p className="small">Part: {r.part.manufacturer || "?"} · {r.part.part_number || "?"}</p>
      )}

      <div className="photos">
        <Photos title="BEFORE" items={r.before_photos} />
        <Photos title="AFTER" items={r.after_photos} />
      </div>

      <VerificationPanel v={r.verification} />

      {r.decisions.length > 0 && (
        <>
          <div className="label">WHO DECIDED WHAT</div>
          <ul className="history">
            {r.decisions.map((d, i) => (
              <li key={i}>{d.actor}: {d.decision.replaceAll("_", " ").toLowerCase()}{d.amount_inr ? ` (₹${d.amount_inr})` : ""}{d.note ? ` - "${d.note}"` : ""}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

// The customer's repair record. Read-only. It documents; it never certifies the work.
export default function ReportView({ visitId }) {
  const { data: rep, error } = usePolling(useCallback(() => api.report(visitId), [visitId]));
  if (error) return <p className="bad">Could not load the record ({error})</p>;
  if (!rep) return <p>Loading the repair record...</p>;
  const t = rep.totals;
  return (
    <div className="report">
      <section className="card">
        <div className="row between">
          <div>
            <div className="eyebrow">SAMPLE REPAIR RECORD</div>
            <h2 style={{ margin: "2px 0" }}>{rep.visit.vehicle}</h2>
            <p className="muted small">Visit {rep.visit.id} · {rep.visit.customer_name} · generated {new Date(rep.generated_at).toLocaleString()}</p>
          </div>
          <button className="primary no-print" onClick={() => window.print()}>Print / save as PDF</button>
        </div>
        <p className="warn">{rep.disclaimer}</p>
        <p className={rep.integrity.ok ? "ok" : "bad"} role="status">
          {rep.integrity.ok ? "✓ " : "✗ "}{rep.integrity.statement}{rep.integrity.ok ? ` (${rep.integrity.entries} entries)` : ""}
        </p>
        <div className="amounts">
          <div><div className="label">APPROVED TOTAL</div><div className="price">{inr(t.approved_total_inr)}</div></div>
          <div><div className="label">DOCUMENTED ACTUAL</div><div className="price">{inr(t.actual_documented_total_inr)}</div></div>
          <div><div className="label">REPAIRS DOCUMENTED</div><div className="price">{t.documented_count} of {t.documented_count + t.open_count}</div></div>
        </div>
      </section>
      {rep.repairs.length === 0 && <section className="card"><p className="muted">No repairs on this visit yet.</p></section>}
      {rep.repairs.map((r) => <Repair key={r.repair_id} r={r} />)}
    </div>
  );
}
