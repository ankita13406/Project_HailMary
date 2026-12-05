// @vitest-environment jsdom
import React from "react";
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

const BASE = "http://localhost:8000";
const BRAKES = { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
  category: "safety", is_replacement: true, estimated_cost_inr: 1800 };
const json = (path, method, body) => fetch(`${BASE}${path}`, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) }).then((r) => r.json());

// jsdom's FormData cannot be sent by Node's fetch, so fixtures build the multipart body by hand.
async function rawUpload(findingId, stage, kind, salt) {
  const b = "----vitest" + Math.random().toString(16).slice(2);
  const payload = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), Buffer.from(`photo-${salt}-`.repeat(8))]);
  const head = Buffer.from(`--${b}\r\nContent-Disposition: form-data; name="stage"\r\n\r\n${stage}\r\n--${b}\r\nContent-Disposition: form-data; name="kind"\r\n\r\n${kind}\r\n--${b}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\nContent-Type: application/octet-stream\r\n\r\n`);
  const body = Buffer.concat([head, payload, Buffer.from(`\r\n--${b}--\r\n`)]);
  const r = await fetch(`${BASE}/findings/${findingId}/evidence`, { method: "POST", headers: { "Content-Type": `multipart/form-data; boundary=${b}` }, body });
  if (r.status !== 201) throw new Error(`upload failed ${r.status}`);
}
async function approvedBrakes() {
  const d = await json("/visits/V-1001/findings", "POST", { ...BRAKES, submit: false });
  await rawUpload(d.id, "finding", "finding_photo", "before");
  await json(`/findings/${d.id}/submit`, "POST");
  await json(`/findings/${d.id}/decision`, "POST", { decision: "APPROVE" });
  return d;
}
const GOOD = { actual_cost_inr: 1800, part_manufacturer: "Brand X", part_number: "ABC123", technician_confirmed: true };
const open = (role) => { window.history.replaceState({}, "", `/?role=${role}`); return render(<App />); };
const finding = async (id) => (await api.visit("V-1001")).findings.find((f) => f.id === id);

beforeEach(async () => { cleanup(); await api.reset(); });

describe("customer: extra approval when the final bill is higher", () => {
  it("shows approved vs final vs extra, and approving documents the work", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, actual_cost_inr: 2100 });
    open("customer");
    await screen.findByText("EXTRA APPROVAL NEEDED (1)", {}, { timeout: 15000 });
    expect(screen.getAllByText("₹300").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/cannot treat this as approved unless you approve it/).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: "Approve extra ₹300" }));
    await waitFor(async () => expect((await finding(d.id)).status).toBe("DOCUMENTED"), { timeout: 15000 });
    expect((await finding(d.id)).approved_amount_inr).toBe(2100);
    expect((await api.visit("V-1001")).running_total_inr).toBe(2100);
  });

  it("declining the extra alerts the advisor and nothing extra is approved", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, actual_cost_inr: 2100 });
    open("customer");
    await screen.findByText("EXTRA APPROVAL NEEDED (1)", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline extra" }));
    await waitFor(async () => expect((await finding(d.id)).status).toBe("EXTRA_DECLINED"), { timeout: 15000 });
    expect((await api.visit("V-1001")).running_total_inr).toBe(1800);
    expect((await api.notifications("V-1001", "advisor")).some((n) => /declined the extra/.test(n.message))).toBe(true);
  });
});

describe("technician: completion proof form", () => {
  it("an unconfirmed submission without an after photo is reported as incomplete, then completes once fixed", async () => {
    const d = await approvedBrakes();
    open("technician");
    await screen.findByText("SUBMIT COMPLETION PROOF", {}, { timeout: 15000 });
    expect(screen.getAllByText(/No after photo uploaded yet/).length).toBeGreaterThan(0);
    fireEvent.change(screen.getByPlaceholderText("e.g. Brand X"), { target: { value: "Brand X" } });
    fireEvent.change(screen.getByPlaceholderText("e.g. ABC123"), { target: { value: "ABC123" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit completion proof" }));
    await screen.findAllByText("Incomplete Submission", {}, { timeout: 15000 });   // form result and findings list
    expect((await screen.findAllByText(/Missing mandatory evidence: after_photo/)).length).toBeGreaterThan(0);
    expect((await finding(d.id)).status).toBe("COMPLETION_INCOMPLETE");

    await rawUpload(d.id, "completion", "after_photo", "after");          // technician adds the photo
    fireEvent.click(screen.getByLabelText(/I confirm the approved work is complete/));
    fireEvent.click(screen.getByRole("button", { name: "Submit completion proof" }));
    await waitFor(async () => expect((await finding(d.id)).status).toBe("DOCUMENTED"), { timeout: 15000 });
    await screen.findAllByText("Documentation Complete", {}, { timeout: 15000 });
    expect(screen.getAllByText(/does not inspect the work or certify the repair/).length).toBeGreaterThan(0);
  });
});

describe("advisor: documentation review", () => {
  it("a part number that is not valid for the component shows up for review with the reason", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, part_number: "ZZZ999" });
    open("advisor");
    await screen.findByText("DOCUMENTATION REVIEW (1)", {}, { timeout: 15000 });
    expect((await screen.findAllByText(/Part number ZZZ999 is not listed/)).length).toBeGreaterThan(0);   // panel and notification
    expect((await screen.findAllByText("Review Required")).length).toBeGreaterThan(0);
  });
});
