"""Day 3 verification. Run from the repo root:  python scripts/verify_day3.py
Starts the API on a temporary database and exercises approve / decline / ask / advisor loops over real HTTP."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the rupee sign breaks cp1252 pipes on Windows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8767
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800, photo_count=2)


def new_brakes():
    return call("POST", "/visits/V-1001/findings", BRAKES)[1]


def notes(aud):
    return [n["message"] for n in call("GET", f"/visits/V-1001/notifications?audience={aud}")[1]]


def main():
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace")
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v3.db", "UPLOAD_DIR": f"{tmp}/uploads", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": ""}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND,
                              env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(40):
            try:
                if call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        check("API starts", up)
        if not up:
            return
        call("POST", "/demo/reset")

        f = new_brakes()
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
        check("Customer approves the ₹1,800 brake pads", s == 200 and r["finding"]["status"] == "APPROVED")
        s, v = call("GET", "/visits/V-1001")
        check("Approved amount counts toward the visit total", v["running_total_inr"] == 1800)
        s, h = call("GET", f"/findings/{f['id']}/decisions")
        check("Decision history is recorded", s == 200 and [(x["actor"], x["decision"]) for x in h] == [("customer", "APPROVE")])

        call("POST", "/demo/reset")
        f = new_brakes()
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "ASK", "note": "Is it urgent?"})
        check("Customer question reaches the advisor", s == 200 and any("Is it urgent?" in m for m in notes("advisor")))
        s, r = call("POST", f"/findings/{f['id']}/advisor-reply", {"message": "Within the week."})
        check("Advisor reply sends the finding back to the customer", s == 200 and r["status"] == "PENDING_APPROVAL")
        check("Customer sees the advisor's answer", any("Within the week." in m for m in notes("customer")))
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
        check("Customer approves after the answer", s == 200 and r["finding"]["status"] == "APPROVED")

        call("POST", "/demo/reset")
        f = new_brakes()
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "DECLINE"})
        check("Declining safety work escalates and shows the warning", s == 200 and r["escalated_to_advisor"] and "safe to drive" in r["customer_message"])
        s, r = call("POST", f"/findings/{f['id']}/advisor-reply", {"message": "Called the customer.", "reopen": True})
        check("Advisor can reopen the declined safety repair", s == 200 and r["status"] == "PENDING_APPROVAL")
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
        check("Customer approves the reopened repair", s == 200 and r["finding"]["status"] == "APPROVED")
        s, _ = call("POST", f"/findings/{f['id']}/advisor-reply", {"message": "late"})
        check("Advisor reply with nothing to answer is refused (409)", s == 409)

        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain verifies after the whole conversation", s == 200 and v["ok"] is True)
        call("POST", "/demo/tamper/V-1001?seq=4")
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Tampering is detected at the exact entry", s == 200 and v["ok"] is False and v["first_bad_seq"] == 4)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    fe = os.path.join(ROOT, "frontend")
    npm = shutil.which("npm")
    if npm and os.path.isdir(os.path.join(fe, "node_modules")):
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 3 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
