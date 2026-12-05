"""Day 1 verification. Run from the repo root:  python scripts/verify_day1.py
Starts the API on a temporary database, exercises the core flow over real HTTP, and prints PASS/FAIL.
Needs: Python 3.10+, backend dependencies installed (pip install -r backend/requirements.txt)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the rupee sign breaks cp1252 pipes on Windows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


def main():
    check("Python 3.10 or newer", sys.version_info >= (3, 10), sys.version.split()[0])

    # 1. unit + API tests
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    # 2. real server
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/verify.db", "DEMO_MODE": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
                              cwd=BACKEND, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(40):
            try:
                if call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        check("API starts and /health answers", up)
        if not up:
            return

        call("POST", "/demo/reset")
        air = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
                   technician_note="Cabin air filter is dirty.", category="routine",
                   is_replacement=True, estimated_cost_inr=400, photo_count=1)
        brakes = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
                      technician_note="Front brake pads worn below service limit.", category="safety",
                      is_replacement=True, estimated_cost_inr=1800, photo_count=2)

        s, f1 = call("POST", "/visits/V-1001/findings", air)
        check("Routine ₹400 is auto-approved", s == 201 and f1["status"] == "AUTO_APPROVED")
        s, f2 = call("POST", "/visits/V-1001/findings", brakes)
        check("Safety ₹1,800 is sent to the customer", s == 201 and f2["status"] == "PENDING_APPROVAL")
        s, f3 = call("POST", "/visits/V-1001/findings", {**air, "photo_count": 0, "title": "No photo"})
        check("Replacement without photo is blocked", s == 201 and f3["status"] == "BLOCKED_NEEDS_PHOTOS")
        s, r = call("POST", f"/findings/{f2['id']}/decision", {"decision": "DECLINE"})
        check("Declining a safety repair escalates to an advisor", s == 200 and r["escalated_to_advisor"])
        s, notes = call("GET", "/visits/V-1001/notifications?audience=advisor")
        check("Advisor notification exists", s == 200 and len(notes) >= 1)
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain verifies before tampering", s == 200 and v["ok"] is True)
        call("POST", "/demo/tamper/V-1001?seq=3")
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Tampering is detected at the exact entry", s == 200 and v["ok"] is False and v["first_bad_seq"] == 3)
        call("POST", "/demo/reset")
        s, v = call("GET", "/visits/V-1001")
        check("Reset restores the clean demo state", s == 200 and v["findings"] == [] and v["running_total_inr"] == 0)
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain verifies after reset", s == 200 and v["ok"] is True)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    # 3. frontend build (only if Node is installed and dependencies are installed)
    fe = os.path.join(ROOT, "frontend")
    npm = shutil.which("npm")
    if npm and os.path.isdir(os.path.join(fe, "node_modules")):
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first, then re-run this script)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 1 gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
