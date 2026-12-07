import React from "react";

// Small inline logo (shield with a wrench-style check). Uses the theme colour, so no image file is needed.
export default function Logo({ size = 40 }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 48 48" role="img" aria-label="REPAIRX logo">
      <path d="M24 3 6 10v13c0 11 7.5 19.5 18 22 10.5-2.5 18-11 18-22V10L24 3Z" fill="var(--ink)" />
      <path d="M15 24.5 21.5 31 34 17" fill="none" stroke="var(--accent)" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
