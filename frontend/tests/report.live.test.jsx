// @vitest-environment jsdom
import React from "react";
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

const BASE = "http://localhost:8000";
const BRAKES = { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
  category: "safety", is_replacement: true, estimated_cost_inr: 1800 };
const GOOD = { actual_cost_inr: 1800, part_manufacturer: "Brand X", part_number: "ABC123", technician_confirmed: true };
const json = (path, method, body) => fetch(`${BASE}${path}`, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) }).then((r) => r.json());

// jsdom's FormData cannot be sent by Node's fetch, so fixtures build the multipart body by hand.
async function rawUpload(findingId, stage, kind, salt) {
  const b = "----vitest" + Math.random().toString(16).slice(2);
  const payload = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), Buffer.from(`photo-${salt}-`.repeat(8))]);
  const head = Buffer.from(`--${b}\r\nContent-Disposition: form-data; name="stage"\r\n\r\n${stage}\r\n--${b}\r\nContent-Disposition: form-data; name="kind"\r\n\r\n${kind}\r\n--${b}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\nContent-Type: application/octet-stream\r\n\r\n`);
  const r = await fetch(`${BASE}/findings/${findingId}/evidence`, { method: "POST", headers: { "Content-Type": `multipart/form-data; boundary=${b}` },
    body: Buffer.concat([head, payload, Buffer.from(`\r\n--${b}--\r\n`)]) });
  if (r.status !== 201) throw new Error(`upload failed ${r.status}`);
}
async function approvedBrakes() {
  const d = await json("/visits/V-1001/findings", "POST", { ...BRAKES, submit: false });
  await rawUpload(d.id, "finding", "finding_photo", "before");
  await json(`/findings/${d.id}/submit`, "POST");
  await json(`/findings/${d.id}/decision`, "POST", { decision: "APPROVE" });
  return d;
}
const open = (role) => { window.history.replaceState({}, "", `/?role=${role}`); return render(<App />); };
const T = { timeout: 15000 };

beforeEach(async () => { cleanup(); await api.reset(); });

describe("repair record report", () => {
  it("an empty visit shows the sample label, the not-certified line and no repairs", async () => {
    open("customer");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText("SAMPLE REPAIR RECORD", {}, T);
    expect(screen.getAllByText(/Documented, not independently certified/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/No repairs on this visit yet/).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: "Back to screens" }));
    await screen.findByText("ESTIMATED READY TIME", {}, T);
  });

  it("a documented repair shows approved vs actual, before and after photos and the checks", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", GOOD);
    open("customer");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText("Replace front brake pads", {}, T);
    await waitFor(() => expect(screen.getAllByText("Documentation Complete").length).toBeGreaterThan(0), T);
    expect(screen.getAllByText("₹1800").length).toBeGreaterThanOrEqual(2);          // approved and actual
    expect(screen.getAllByAltText(/^BEFORE:/).length).toBe(1);
    expect(screen.getAllByAltText(/^AFTER:/).length).toBe(1);
    expect(screen.getAllByText(/Part: Brand X · ABC123/).length).toBe(1);
    expect(screen.getAllByText(/Documentation check only/).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Print / save as PDF" })).toBeTruthy();
    expect((await api.report("V-1001")).totals.approved_total_inr).toBe(1800);
  });

  it("shows the extra 300 when the final bill was 2100", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, actual_cost_inr: 2100 });
    open("customer");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText("DIFFERENCE", {}, T);
    expect(screen.getAllByText("+₹300").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Additional Approval Required").length).toBeGreaterThan(0);
  });

  it("the record says so when an audit entry was altered", async () => {
    await approvedBrakes();
    await json("/demo/tamper/V-1001?seq=3", "POST");
    open("advisor");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText(/altered at entry 3/, {}, T);
  });
});

describe("estimated ready time", () => {
  it("the part-delayed button moves the estimate and the customer is told", async () => {
    await approvedBrakes();
    open("technician");
    await screen.findByText(/On track: about 3 h to finish/, {}, T);
    fireEvent.click(screen.getByRole("button", { name: "Part delayed" }));
    await screen.findByText(/Delayed: about 1 d 3 h to finish/, {}, T);
    expect((await api.eta("V-1001")).minutes).toBe(1620);
    fireEvent.click(screen.getByRole("button", { name: "Part arrived" }));
    await screen.findByText(/On track: about 3 h to finish/, {}, T);
  });
});
