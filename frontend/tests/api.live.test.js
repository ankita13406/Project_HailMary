// @vitest-environment node
import { describe, it, expect, beforeAll } from "vitest";
import { api } from "../src/api.js";

const PNG = new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a, ...Array(40).fill(7)]);
const png = (name = "brake.png") => new File([PNG], name, { type: "image/png" });
beforeAll(async () => { await api.reset(); });

describe("api.js against the live API (real multipart upload)", () => {
  it("draft -> blocked -> upload -> submit auto-approves a routine replacement", async () => {
    const d = await api.createDraft("V-1001", { component_code: "CABIN_AIR_FILTER", title: "Replace cabin air filter",
      technician_note: "Cabin air filter is dirty.", category: "routine", is_replacement: true, estimated_cost_inr: 400 });
    expect(d.status).toBe("DRAFT");
    expect((await api.submitFinding(d.id)).status).toBe("BLOCKED_NEEDS_PHOTOS");
    const e = await api.uploadEvidence(d.id, png(), "finding_photo");
    expect(e.sha256).toHaveLength(64);
    expect((await api.submitFinding(d.id)).status).toBe("AUTO_APPROVED");
    expect(await api.listEvidence(d.id)).toHaveLength(1);
  });
  it("surfaces the server's error text for a bad upload", async () => {
    const d = await api.createDraft("V-1001", { component_code: "X", title: "t", technician_note: "n", category: "routine", estimated_cost_inr: 10 });
    await expect(api.uploadEvidence(d.id, new File([new Uint8Array([1,2,3])], "fake.png", { type: "image/png" }))).rejects.toThrow(/unsupported file type/);
  });
  it("saves the consent profile", async () => {
    expect((await api.updateProfile("V-1001", { spend_limit_inr: 1500 })).spend_limit_inr).toBe(1500);
    await api.updateProfile("V-1001", { spend_limit_inr: 1000 });
  });

  it("completion proof end to end with real multipart uploads, then an extra approval", async () => {
    const mk = async (cost) => {
      const d = await api.createDraft("V-1001", { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads",
        technician_note: "Front brake pads worn below service limit.", category: "safety", is_replacement: true, estimated_cost_inr: 1800 });
      await api.uploadEvidence(d.id, new File([new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a, ...Array(30).fill(cost % 250)])], "before.png"), "finding_photo");
      await api.submitFinding(d.id);
      await api.decide(d.id, "APPROVE");
      await api.uploadEvidence(d.id, new File([new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a, ...Array(30).fill((cost + 9) % 250)])], "after.png"), "after_photo", "completion");
      return d;
    };
    const good = { actual_cost_inr: 1800, part_manufacturer: "Brand X", part_number: "ABC123", technician_confirmed: true };
    const a = await mk(1800);
    expect((await api.submitCompletion(a.id, good)).verification.status).toBe("Documentation Complete");
    const b = await mk(2100);
    const over = await api.submitCompletion(b.id, { ...good, actual_cost_inr: 2100 });
    expect(over.verification.status).toBe("Additional Approval Required");
    expect(over.verification.extra_authorization_inr).toBe(300);
    const done = await api.extraDecision(b.id, "APPROVE");
    expect(done.verification.status).toBe("Documentation Complete");
    expect((await api.completion(b.id)).evidence).toHaveLength(1);
  });
});
