"""Day 5 verification. Run from the repo root:  python scripts/verify_day5.py
Runs the backend tests, then on a temporary database checks the report, the ETA and the simulation buttons over real HTTP,
then runs the 12-test acceptance table, then builds the frontend. Needs Pillow."""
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
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acceptance_12 as acc  # reuse its helpers (call, upload, png, ...)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8769
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        check("Pillow is installed", False, "run: pip install -r backend/requirements.txt")
        return
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    acc.BASE = f"http://127.0.0.1:{PORT}"
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v5.db", "UPLOAD_DIR": f"{tmp}/up", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": "", "PYTHONUTF8": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(60):
            try:
                if acc.call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        check("API starts", up)
        if not up:
            return
        call, V = acc.call, acc.V

        call("POST", "/demo/reset")
        s, r = call("GET", f"{V}/report")
        check("Empty visit report works and says it is not a certification",
              s == 200 and r["repairs"] == [] and "not independently certified" in r["disclaimer"] and r["integrity"]["ok"])

        fid = acc.approved_brakes(1)
        acc.upload(fid, acc.png(2), "completion", "after_photo")
        call("POST", f"/findings/{fid}/completion", acc.GOOD)
        s, r = call("GET", f"{V}/report")
        rep = r["repairs"][0] if s == 200 and r["repairs"] else {}
        check("Report: approved 1800, actual 1800, Documentation Complete, before + after photo",
              rep.get("approved_amount_inr") == 1800 and rep.get("actual_cost_inr") == 1800
              and rep.get("status_label") == "Documentation Complete" and len(rep["before_photos"]) == 1 and len(rep["after_photos"]) == 1)
        check("Report totals match the visit header", r["totals"]["approved_total_inr"] == call("GET", V)[1]["running_total_inr"] == 1800)
        with urllib.request.urlopen(acc.BASE + rep["after_photos"][0]["url"], timeout=15) as img:
            check("The after photo can be downloaded", img.status == 200 and img.read(4) == b"\x89PNG")

        call("POST", "/demo/reset")
        acc.approved_brakes(1)
        s, e = call("GET", f"{V}/eta")
        check("ETA before any delay: on track, 180 minutes", s == 200 and e["state"] == "on_track" and e["minutes"] == 180, str(e))
        s, e = call("POST", f"{V}/simulate", {"event": "part_delayed"})
        check("'Part delayed' adds 24 hours", s == 200 and e["state"] == "delayed" and e["minutes"] == 1620, str(e))
        notes = call("GET", f"{V}/notifications?audience=customer")[1]
        check("The customer is told about the delay", any("Delayed" in n["message"] for n in notes))
        s, e = call("POST", f"{V}/simulate", {"event": "part_arrived"})
        check("'Part arrived' puts the ETA back", e["state"] == "on_track" and e["minutes"] == 180)
        check("The audit chain is still valid after simulation events", call("GET", f"{V}/audit/verify")[1]["ok"] is True)
        n = len(call("GET", f"{V}/audit")[1])
        call("POST", f"/demo/tamper/V-1001?seq={n}")
        s, r = call("GET", f"{V}/report")
        check("After tampering, the report itself says the record was altered",
              r["integrity"]["ok"] is False and r["integrity"]["first_bad_seq"] == n)
        call("POST", "/demo/reset")
        check("Reset clears the simulation", call("GET", f"{V}/eta")[1]["simulation"] == {"part_delayed": False, "customer_slow": False})
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    a = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "acceptance_12.py")], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
    last = (a.stdout.strip().splitlines() or [""])[-1]
    check("All 12 acceptance tests pass", a.returncode == 0, last)
    print("      " + last.replace(" Now run it once more.", ""))

    fe, npm = os.path.join(ROOT, "frontend"), shutil.which("npm")
    if npm and os.path.isdir(os.path.join(fe, "node_modules")):
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r]
    print("\n" + ("ALL CHECKS PASSED. Day 5 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
