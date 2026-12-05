// Single place for API calls. Add new calls here so screens stay thin.
export const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function errorText(res) {
  try {
    const body = await res.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail || body);
  } catch {
    return `${res.status} ${res.statusText}`;
  }
}

async function req(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) throw new Error(await errorText(res));
  return res.json();
}

export const evidenceUrl = (url) => `${BASE}${url}`;

export const api = {
  health: () => req("/health"),
  reset: () => req("/demo/reset", { method: "POST" }),
  visit: (id) => req(`/visits/${id}`),
  updateProfile: (id, body) => req(`/visits/${id}/profile`, { method: "PUT", body: JSON.stringify(body) }),
  // Technician flow: create a draft, upload evidence, then submit (runs the consent policy).
  createDraft: (id, body) => req(`/visits/${id}/findings`, { method: "POST", body: JSON.stringify({ ...body, submit: false }) }),
  uploadEvidence: async (findingId, file, kind = "finding_photo", stage = "finding") => {
    const form = new FormData(); // no Content-Type header: the browser sets the multipart boundary
    form.append("file", file);
    form.append("stage", stage);
    form.append("kind", kind);
    const res = await fetch(`${BASE}/findings/${findingId}/evidence`, { method: "POST", body: form });
    if (!res.ok) throw new Error(await errorText(res));
    return res.json();
  },
  submitFinding: (findingId) => req(`/findings/${findingId}/submit`, { method: "POST" }),
  listEvidence: (findingId) => req(`/findings/${findingId}/evidence`),
  decisions: (findingId) => req(`/findings/${findingId}/decisions`),
  // Day 4: completion proof, verification result, extra approval
  submitCompletion: (findingId, body) => req(`/findings/${findingId}/completion`, { method: "POST", body: JSON.stringify(body) }),
  completion: (findingId) => req(`/findings/${findingId}/completion`),
  extraDecision: (findingId, decision, note) =>
    req(`/findings/${findingId}/extra-decision`, { method: "POST", body: JSON.stringify({ decision, note }) }),
  advisorReply: (findingId, message, reopen = false) =>
    req(`/findings/${findingId}/advisor-reply`, { method: "POST", body: JSON.stringify({ message, reopen }) }),
  decide: (findingId, decision, note) =>
    req(`/findings/${findingId}/decision`, { method: "POST", body: JSON.stringify({ decision, note }) }),
  // Day 5: repair record report, rules-based ETA, demo simulation buttons
  report: (id) => req(`/visits/${id}/report`),
  eta: (id) => req(`/visits/${id}/eta`),
  simulate: (id, event) => req(`/visits/${id}/simulate`, { method: "POST", body: JSON.stringify({ event }) }),
  notifications: (id, audience) => req(`/visits/${id}/notifications${audience ? `?audience=${audience}` : ""}`),
  audit: (id) => req(`/visits/${id}/audit`),
  verifyAudit: (id) => req(`/visits/${id}/audit/verify`),
  tamper: (id, seq) => req(`/demo/tamper/${id}?seq=${seq}`, { method: "POST" }),
};
