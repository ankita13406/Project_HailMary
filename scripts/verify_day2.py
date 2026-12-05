"""Day 2 verification. Run from the repo root:  python scripts/verify_day2.py
Starts the API on a temporary database + upload folder and checks the real upload flow over HTTP."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the rupee sign breaks cp1252 pipes on Windows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8766
BASE = f"http://127.0.0.1:{PORT}"
PNG = b"\x89PNG\r\n\x1a\n" + b"verify-day2-photo" * 4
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


def get_bytes(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return r.read()


def upload(fid, data, name="photo.png", kind="finding_photo", stage="finding"):
    b = uuid.uuid4().hex
    parts = []
    for k, v in (("stage", stage), ("kind", kind)):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                 f'Content-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(f"{BASE}/findings/{fid}/evidence", data=b"".join(parts), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, None


def main():
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace")
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v2.db", "UPLOAD_DIR": f"{tmp}/uploads", "DEMO_MODE": "1",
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
        air = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
                   technician_note="Cabin air filter is dirty.", category="routine", is_replacement=True,
                   estimated_cost_inr=400, submit=False)
        s, f = call("POST", "/visits/V-1001/findings", air)
        check("Draft finding is created, not yet evaluated", s == 201 and f["status"] == "DRAFT")
        check("Explanation is attached (template when no LLM key)", f["explanation"]["source"] in ("fallback", "llm"))
        s, r = call("POST", f"/findings/{f['id']}/submit")
        check("Replacement without a real photo is blocked", s == 200 and r["status"] == "BLOCKED_NEEDS_PHOTOS")
        s, e1 = upload(f["id"], PNG)
        check("Photo upload accepted", s == 201)
        check("Stored hash equals the file's SHA-256", e1 and e1["sha256"] == hashlib.sha256(PNG).hexdigest())
        s, e2 = upload(f["id"], PNG, name="same.png")
        check("Same file twice gives the same SHA-256 and is flagged", s == 201 and e2["sha256"] == e1["sha256"] and e2["exact_duplicate_of"])
        check("File can be downloaded unchanged", get_bytes(e1["url"]) == PNG)
        s, _ = upload(f["id"], b"this is not an image", "fake.png")
        check("Non-image file is rejected (415)", s == 415)
        s, r = call("POST", f"/findings/{f['id']}/submit")
        check("After a real photo, the ₹400 routine finding is auto-approved", s == 200 and r["status"] == "AUTO_APPROVED")
        s, _ = upload(f["id"], PNG + b"x")
        check("Evidence is frozen after submission (409)", s == 409)
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain (incl. evidence entries) verifies", s == 200 and v["ok"] is True)
        s, ev = call("GET", f"/findings/{f['id']}/evidence")
        check("Evidence list shows both uploads", s == 200 and len(ev) == 2)
        s, h = call("GET", "/health")
        check("Health reports LLM status", s == 200 and "llm_configured" in h)
        call("POST", "/demo/reset")
        left = [n for n in os.listdir(f"{tmp}/uploads") if n.startswith("finding_")] if os.path.isdir(f"{tmp}/uploads") else []
        check("Reset removes uploaded files", left == [])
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
    print("\n" + ("ALL CHECKS PASSED. Day 2 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
