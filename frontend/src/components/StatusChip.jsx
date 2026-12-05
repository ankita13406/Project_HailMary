import React from "react";

const LABELS = {
  DRAFT: ["Draft", "grey"],
  AUTO_APPROVED: ["Auto-approved", "dark"],
  PENDING_APPROVAL: ["Needs approval", "accent"],
  APPROVED: ["Approved", "dark"],
  DECLINED: ["Declined", "grey"],
  CLARIFICATION_REQUESTED: ["Question sent", "grey"],
  BLOCKED_NEEDS_PHOTOS: ["Photos needed", "accent"],
  DOCUMENTED: ["Documented", "dark"],
  COMPLETION_INCOMPLETE: ["Incomplete submission", "accent"],
  COMPLETION_REVIEW: ["Review required", "accent"],
  ADDITIONAL_APPROVAL_PENDING: ["Extra approval needed", "accent"],
  EXTRA_DECLINED: ["Extra declined", "grey"],
};

export default function StatusChip({ status }) {
  const [text, tone] = LABELS[status] || [status, "grey"];
  return <span className={`chip ${tone}`}>{text}</span>;
}
