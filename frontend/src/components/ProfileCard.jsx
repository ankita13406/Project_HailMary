import React, { useEffect, useState } from "react";
import { api } from "../api.js";

// Consent Profile screen. Customers can edit it; other roles see it read-only.
// Safety-related work is ALWAYS sent to the customer: it is shown locked, not as a setting.
export default function ProfileCard({ visitId, profile, editable, onSaved }) {
  const [local, setLocal] = useState(profile);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  // Re-sync only when the server values change (polling returns the same values while you type).
  useEffect(() => { setLocal(profile); }, [profile.spend_limit_inr, profile.routine_auto_approve, profile.replacement_requires_photos]);

  const dirty = JSON.stringify(local) !== JSON.stringify(profile);

  const save = async () => {
    setSaving(true); setMessage("");
    try {
      await api.updateProfile(visitId, {
        spend_limit_inr: Number(local.spend_limit_inr),
        routine_auto_approve: local.routine_auto_approve,
        replacement_requires_photos: local.replacement_requires_photos,
      });
      setMessage("Saved. The change is recorded in the audit log.");
      onSaved && onSaved();
    } catch (e) { setMessage(`Could not save: ${e.message}`); }
    setSaving(false);
  };

  return (
    <section className="card">
      <div className="eyebrow">SERVICE CONSENT PROFILE</div>
      <p className="muted">Set at check-in, editable any time.</p>

      <div className="rule">
        <div>
          <div className="label">ROUTINE WORK, WITHIN LIMIT</div>
          <div className="value">{local.routine_auto_approve ? "Auto-approve" : "Ask me first"}</div>
        </div>
        <input type="checkbox" className="switch" disabled={!editable} checked={local.routine_auto_approve}
          onChange={(e) => setLocal({ ...local, routine_auto_approve: e.target.checked })} aria-label="Auto-approve routine work" />
      </div>

      <div className="rule">
        <div>
          <div className="label">SAFETY-RELATED WORK</div>
          <div className="value">Always ask me <span className="lock">fixed</span></div>
        </div>
      </div>

      <div className="rule">
        <div>
          <div className="label">ANY REPLACEMENT</div>
          <div className="value">{local.replacement_requires_photos ? "Photos required" : "Photos optional"}</div>
        </div>
        <input type="checkbox" className="switch" disabled={!editable} checked={local.replacement_requires_photos}
          onChange={(e) => setLocal({ ...local, replacement_requires_photos: e.target.checked })} aria-label="Require photos for replacements" />
      </div>

      <div className="rule last">
        <div>
          <div className="label">ADDITIONAL SPEND LIMIT (PER VISIT, TOTAL)</div>
          <div className="value">
            ₹{" "}
            <input type="number" min="0" step="100" className="money" disabled={!editable} value={local.spend_limit_inr}
              onChange={(e) => setLocal({ ...local, spend_limit_inr: e.target.value })} aria-label="Spend limit in rupees" />
          </div>
        </div>
      </div>

      {editable ? (
        <div className="row">
          <button className="primary" disabled={!dirty || saving} onClick={save}>{saving ? "Saving..." : "Save profile"}</button>
          <span className="muted">{message}</span>
        </div>
      ) : (
        <p className="muted">Only the customer can change these rules.</p>
      )}
    </section>
  );
}
