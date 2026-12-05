// @vitest-environment jsdom
import React from "react";
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

const BASE = "http://localhost:8000";
const BRAKES = { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
  category: "safety", is_replacement: true, estimated_cost_inr: 1800, photo_count: 2 };
const create = async (body = BRAKES) => (await fetch(`${BASE}/visits/V-1001/findings`, { method: "POST",
  headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
const open = (role) => { window.history.replaceState({}, "", `/?role=${role}`); return render(<App />); };
const status = async (id) => (await api.visit("V-1001")).findings.find((f) => f.id === id).status;

beforeEach(async () => { cleanup(); await api.reset(); });

describe("customer approval card", () => {
  it("shows reason, cost and Approve / Decline / Ask, and Approve records the decision", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    expect(screen.getAllByText("Replace front brake pads").length).toBeGreaterThan(0);
    expect(screen.getAllByText("₹1800").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Safety-related work always needs/).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await screen.findByText(/Approved\. The decision has been recorded/, {}, { timeout: 15000 });
    expect(await status(f.id)).toBe("APPROVED");
    expect((await api.visit("V-1001")).running_total_inr).toBe(1800);
  });

  it("declining a safety repair needs a confirmation, warns, and escalates to the advisor", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline" }));
    expect(await status(f.id)).toBe("PENDING_APPROVAL");          // nothing sent yet: confirmation first
    await screen.findByText(/cannot tell you whether the vehicle is safe to drive/);
    fireEvent.click(screen.getByRole("button", { name: "Confirm decline" }));
    await waitFor(async () => expect(await status(f.id)).toBe("DECLINED"), { timeout: 15000 });
    await screen.findAllByText(/advisor will contact you/, {}, { timeout: 15000 });   // banner and notification list
    const adv = await api.notifications("V-1001", "advisor");
    expect(adv.some((n) => /declined safety-related repair/.test(n.message))).toBe(true);
  });

  it("customer can go back from the decline confirmation without declining", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline" }));
    fireEvent.click(await screen.findByRole("button", { name: "Go back" }));
    expect(screen.getByRole("button", { name: "Approve" })).toBeTruthy();
    expect(await status(f.id)).toBe("PENDING_APPROVAL");
  });
});

describe("ask a question, advisor replies, customer decides", () => {
  it("full loop across the two roles", async () => {
    const f = await create();
    const customer = open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    fireEvent.change(screen.getByPlaceholderText("Type your question"), { target: { value: "Is it urgent?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send question" }));
    await waitFor(async () => expect(await status(f.id)).toBe("CLARIFICATION_REQUESTED"), { timeout: 15000 });
    // the question box closes and the card confirms what was sent (regression: it used to stay open)
    await waitFor(() => expect(screen.queryByPlaceholderText("Type your question")).toBeNull(), { timeout: 15000 });
    await screen.findByText(/Question sent to the service advisor/, {}, { timeout: 15000 });
    await screen.findByText(/You asked: .Is it urgent\?./, {}, { timeout: 15000 });
    // and the customer's own notification list confirms it too
    await screen.findByText(/Your question about Replace front brake pads was sent to the service advisor/, {}, { timeout: 15000 });
    customer.unmount();

    open("advisor");
    await screen.findAllByText(/Is it urgent\?/, {}, { timeout: 15000 });          // attention item and notification list
    fireEvent.change(screen.getByPlaceholderText("Your reply to the customer"), { target: { value: "Yes, within the week." } });
    fireEvent.click(screen.getByRole("button", { name: "Send reply" }));
    await waitFor(async () => expect(await status(f.id)).toBe("PENDING_APPROVAL"), { timeout: 15000 });
    cleanup();

    open("customer");
    await screen.findAllByText(/Yes, within the week\./, {}, { timeout: 15000 });   // in the notification feed and on the card
    await screen.findByText(/Advisor:/, {}, { timeout: 15000 });
    fireEvent.click(await screen.findByRole("button", { name: "Approve" }));
    await waitFor(async () => expect(await status(f.id)).toBe("APPROVED"), { timeout: 15000 });
  });

  it("advisor can log a follow-up and reopen a declined safety repair", async () => {
    const f = await create();
    await api.decide(f.id, "DECLINE");
    open("advisor");
    await screen.findByText(/Customer declined a safety-related repair/, {}, { timeout: 15000 });
    fireEvent.change(screen.getByPlaceholderText("Note about your follow-up"), { target: { value: "Called, will rethink." } });
    fireEvent.click(screen.getByRole("button", { name: "Log follow-up and reopen for customer" }));
    await waitFor(async () => expect(await status(f.id)).toBe("PENDING_APPROVAL"), { timeout: 15000 });
  });
});

describe("tamper-evident record panel", () => {
  it("verify says intact, the demo tamper button breaks it at entry 3", async () => {
    await create();
    open("customer");
    await screen.findByText("TAMPER-EVIDENT RECORD", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Verify record" }));
    await screen.findByText(/Record intact/, {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Demo: tamper with entry 3" }));
    await screen.findByText(/Record altered at entry 3/, {}, { timeout: 15000 });
  });
});
