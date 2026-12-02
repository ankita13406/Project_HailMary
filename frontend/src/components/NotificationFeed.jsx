import React, { useCallback } from "react";
import { api } from "../api.js";
import { usePolling } from "../hooks.js";

const clock = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });

// Live notifications for one audience (customer | technician | advisor).
export default function NotificationFeed({ visitId, audience }) {
  const { data } = usePolling(useCallback(() => api.notifications(visitId, audience), [visitId, audience]));
  const items = (data || []).slice().reverse().slice(0, 8);
  return (
    <section className="card">
      <div className="eyebrow">NOTIFICATIONS ({audience.toUpperCase()})</div>
      {items.length === 0 && <p className="muted">Nothing yet.</p>}
      {items.map((n) => (
        <div className="notice" key={n.id}>
          <span className="muted">{clock(n.created_at)}</span> {n.message}
        </div>
      ))}
    </section>
  );
}
