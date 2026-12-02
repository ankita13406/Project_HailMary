// @vitest-environment jsdom
import React from "react";
import { describe, it, expect } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

describe("screens render against the live API", () => {
  it("customer view shows the locked safety rule, the limit and API status", async () => {
    window.history.replaceState({}, "", "/?role=customer");
    await api.reset();
    render(<App />);
    await waitFor(() => expect(screen.getByText(/SERVICE CONSENT PROFILE/)).toBeTruthy(), { timeout: 5000 });
    expect(screen.getByText(/Always ask me/)).toBeTruthy();
    expect(screen.getByText(/fixed/)).toBeTruthy();
    expect(screen.getByDisplayValue("1000")).toBeTruthy();
    await waitFor(() => expect(screen.getByText(/connected/)).toBeTruthy());
    cleanup();
  });
  it("customer can change the limit and save it", async () => {
    window.history.replaceState({}, "", "/?role=customer");
    await api.reset();
    render(<App />);
    const box = await screen.findByLabelText("Spend limit in rupees", {}, { timeout: 5000 });
    fireEvent.change(box, { target: { value: "700" } });
    fireEvent.click(screen.getByText("Save profile"));
    await waitFor(async () => expect((await api.visit("V-1001")).profile.spend_limit_inr).toBe(700), { timeout: 5000 });
    cleanup();
  });
  it("technician view shows the form and lists findings with status chips", async () => {
    window.history.replaceState({}, "", "/?role=technician");
    await api.reset();
    await fetch("http://localhost:8000/visits/V-1001/findings", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
        category: "safety", is_replacement: true, estimated_cost_inr: 1800, photo_count: 2 }) });
    render(<App />);
    await waitFor(() => expect(screen.getByText(/LOG A FINDING/)).toBeTruthy(), { timeout: 5000 });
    await waitFor(() => expect(screen.getByText("Needs approval")).toBeTruthy(), { timeout: 5000 });
    expect(screen.getByText(/Replace front brake pads/)).toBeTruthy();
    expect(screen.getByText("Quick fill:")).toBeTruthy();
    cleanup();
  });
  it("advisor view is read-only for the profile", async () => {
    window.history.replaceState({}, "", "/?role=advisor");
    render(<App />);
    await screen.findByText(/Only the customer can change these rules/, {}, { timeout: 5000 });
    expect(screen.queryByText("Save profile")).toBeNull();
    cleanup();
  });
});
