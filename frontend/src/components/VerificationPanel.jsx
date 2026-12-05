import React from "react";

const TONE = {
  "Documentation Complete": "dark",
  "Review Required": "accent",
  "Additional Approval Required": "accent",
  "Incomplete Submission": "grey",
};
const CHECKS = [
  ["repair_matches", "Completed work matches what was approved"],
  ["evidence_complete", "Required evidence submitted"],
  ["cost_matches", "Final cost within the approved amount"],
  ["part_documented", "Part details documented and valid"],
  ["no_duplicate_images", "No reused or near-identical images"],
];

// Shows the result of the documentation checks. It never says the repair itself was inspected or certified.
export default function VerificationPanel({ v }) {
  if (!v) return null;
  return (
    <div className="verif">
      <div className="row"><b>Proof of repair:</b> <span className={`chip ${TONE[v.status] || "grey"}`}>{v.status}</span></div>
      <ul className="checks">
        {CHECKS.map(([key, label]) => (
          <li key={key} className={v.checks[key] ? "yes" : "no"}><span aria-hidden="true">{v.checks[key] ? "✓" : "✗"}</span> {label}</li>
        ))}
      </ul>
      {v.reasons.length > 0 && <ul className="reasons">{v.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}
      <p className="muted small">Documentation check only. REPAIRX does not inspect the work or certify the repair or the vehicle.</p>
    </div>
  );
}
