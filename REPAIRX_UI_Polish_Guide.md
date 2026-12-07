# REPAIRX UI polish (for the teammate to apply and push herself)

**What it does:** a small visual refresh that keeps your colour theme. It adds a logo (drawn in code, so no image file), an orange line under the header, smoother hover and focus effects on buttons and cards, a footer, and a better phone layout. **No logic changes.** All backend and test code is untouched.

## Steps (on HER laptop, signed in to HER GitHub account)
1. Check this is her own identity, so the commit shows her name:
```powershell
git config user.name "Her Real Name"
git config user.email "her-github-email@example.com"
```
2. Make sure `main` has Day 5 merged first, then update it and branch:
```powershell
cd Project_HailMary
git checkout main
git pull
git checkout -b ui-polish
```
3. Save this file in the repo folder next to `extract_guide.py`, then:
```powershell
python extract_guide.py REPAIRX_UI_Polish_Guide.md --force
git status
```
**Verify:** 3 files: `App.jsx` modified, and `Logo.jsx` and `polish.css` new.
4. Look at it in the browser (`npm run dev` in `frontend`, API running). Check the header, the logo, the footer, and that all three role windows still work.
5. Run the checks (stop any running API first):
```powershell
python scripts\verify_all.py
```
**Verify:** no FAIL lines.
6. Commit and push from HER account:
```powershell
git add .
git commit -m "UI polish: logo, header accent, hover and focus styles, footer, mobile layout"
git push -u origin ui-polish
```
7. Open a pull request on GitHub and merge it into `main`. She should do the merge herself, then run `python scripts\verify_all.py` on `main` again.

**Verify the credit is right:** `git log -3 --format="%an | %s"` should show her name on the commit.

## 5. All the code

### `frontend/src/components/Logo.jsx`

```jsx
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
```

### `frontend/src/polish.css`

```css
/* UI polish. Visual only: same colours (they come from the variables in styles.css), same behaviour. */
.page { animation: rx-fade .35s ease-out both; }
@keyframes rx-fade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

header { padding-bottom: 14px; border-bottom: 3px solid var(--accent); }
.brand { display: flex; align-items: center; gap: 12px; }
.brand h1 { line-height: 1; }
.logo { flex: none; filter: drop-shadow(0 2px 4px rgba(0,0,0,.18)); }

.card { transition: box-shadow .2s ease, transform .2s ease; }
.card:hover { box-shadow: 0 6px 18px rgba(0,0,0,.09); }
.eyebrow { display: inline-block; border-left: 3px solid var(--accent); padding-left: 8px; }

.roles button, button.primary, button.ghost, button.outline { transition: background .15s ease, color .15s ease, transform .1s ease, box-shadow .15s ease; }
.roles button:hover:not(.active) { background: #EDEEF0; }
button.primary:hover:not(:disabled) { background: var(--accent-dark); }
button.ghost:hover:not(:disabled) { background: #FFF5F1; }
button:active:not(:disabled) { transform: translateY(1px); }
button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible { outline: 3px solid rgba(214, 74, 31, .35); outline-offset: 2px; }

.chip { letter-spacing: .3px; box-shadow: 0 1px 2px rgba(0,0,0,.12); }
.price { letter-spacing: .3px; }
.thumbs img, .photocol img { transition: transform .2s ease; }
.thumbs img:hover, .photocol img:hover { transform: scale(1.03); }

.site-foot { margin: 24px 0 8px; padding-top: 12px; border-top: 1px solid var(--line); text-align: center; color: var(--muted); font-size: 13px; }

@media (max-width: 640px) { header { flex-direction: column; align-items: flex-start; gap: 10px; } .roles button { margin: 0 8px 0 0; } }
@media (prefers-reduced-motion: reduce) { .page { animation: none; } * { transition: none !important; } }
```

### `frontend/src/App.jsx`

```jsx
import React, { useCallback, useState } from "react";
import { api } from "./api.js";
import { useRole, usePolling } from "./hooks.js";
import ProfileCard from "./components/ProfileCard.jsx";
import FindingForm from "./components/FindingForm.jsx";
import FindingsList from "./components/FindingsList.jsx";
import CustomerView from "./components/CustomerView.jsx";
import AdvisorView from "./components/AdvisorView.jsx";
import NotificationFeed from "./components/NotificationFeed.jsx";
import AuditPanel from "./components/AuditPanel.jsx";
import ReportView from "./components/ReportView.jsx";
import EtaPanel from "./components/EtaPanel.jsx";
import Logo from "./components/Logo.jsx";
import "./polish.css";

const VISIT = "V-1001";
const ROLES = ["customer", "technician", "advisor"];

export default function App() {
  const [role, setRole] = useRole();
  const [showReport, setShowReport] = useState(false);
  const health = usePolling(api.health, 5000);
  const visit = usePolling(useCallback(() => api.visit(VISIT), []));
  const v = visit.data;

  return (
    <div className="page">
      <header className="no-print">
        <div className="brand">
          <Logo />
          <div>
            <h1>REPAIRX</h1>
            <p className="tag">Your Car. Your Approval. Your Control.</p>
          </div>
        </div>
        <div className="roles">
          {ROLES.map((r) => (
            <button key={r} className={r === role ? "active" : ""} onClick={() => setRole(r)}>{r}</button>
          ))}
        </div>
      </header>

      <section className="card status no-print">
        <span><b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}</span>
        {health.data && <span className="muted"> · AI explanation: {health.data.llm_configured ? "live model" : "template only"}</span>}
        {health.data && (health.data.image_hashing
          ? <span className="muted"> · Reused-photo check: on</span>
          : <span className="bad"> · Reused-photo check: OFF (run pip install -r requirements.txt)</span>)}
        {v && <span className="muted"> · Visit {v.id} · approved extras so far: ₹{v.running_total_inr}</span>}
        <button className="ghost right" onClick={() => setShowReport((s) => !s)}>{showReport ? "Back to screens" : "Repair record"}</button>
        <button className="ghost" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      {!v && <p>Loading...</p>}
      {v && showReport && <ReportView visitId={VISIT} />}
      {v && !showReport && <EtaPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
      {v && !showReport && role === "customer" && <CustomerView visit={v} onChanged={visit.refresh} />}
      {v && !showReport && role === "advisor" && <AdvisorView visit={v} onChanged={visit.refresh} />}
      {v && !showReport && role === "technician" && (
        <>
          <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />
          <FindingForm visitId={VISIT} onDone={visit.refresh} />
          <FindingsList findings={v.findings} role="technician" onChanged={visit.refresh} />
          <NotificationFeed visitId={VISIT} audience="technician" />
        </>
      )}
      {v && !showReport && <AuditPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
      <footer className="site-foot no-print">REPAIRX · Tek Qubit prototype · demo data is simulated</footer>
    </div>
  );
}
```
