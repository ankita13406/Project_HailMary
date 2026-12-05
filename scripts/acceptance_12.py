"""The 12 acceptance tests as one table, over real HTTP, on a temporary database (never yours).
Run from the repo root with the backend venv active:   python scripts/acceptance_12.py
Run it TWICE IN A ROW on the machine you present from: the gate is 12 of 12, twice.
Needs Pillow (pip install -r backend/requirements.txt). Exit code 0 only if all 12 pass."""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from io import BytesIO

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = int(os.getenv("ACCEPTANCE_PORT", "8770"))
BASE = f"http://127.0.0.1:{PORT}"
V = "/visits/V-1001"
rows = []


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


def upload(fid, data, stage, kind):
    b = uuid.uuid4().hex
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("stage", stage), ("kind", kind))]
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(f"{BASE}/findings/{fid}/evidence", data=b"".join(parts), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def png(seed, scale=1.0):
    from PIL import Image, ImageDraw
    r = random.Random(seed)
    im = Image.new("RGB", (320, 240), (r.randint(40, 200),) * 3)
    d = ImageDraw.Draw(im)
    for _ in range(25):
        x0, y0 = r.randint(0, 280), r.randint(0, 200)
        d.rectangle([x0, y0, x0 + r.randint(20, 140), y0 + r.randint(20, 110)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)))
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter", technician_note="Cabin air filter is dirty.",
           category="routine", is_replacement=True, estimated_cost_inr=400)
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads", technician_note="Front brake pads worn below service limit.",
              category="safety", is_replacement=True, estimated_cost_inr=1800)
GOOD = dict(actual_cost_inr=1800, part_manufacturer="Brand X", part_number="ABC123", technician_confirmed=True)


def finding(body, seed=None, **over):
    f = call("POST", f"{V}/findings", {**body, **over, "submit": False})[1]
    if seed is not None:
        upload(f["id"], png(seed), "finding", "finding_photo")
    return f


def submit(f):
    return call("POST", f"/findings/{f['id']}/submit")[1]


def approved_brakes(seed=1):
    f = finding(BRAKES, seed)
    submit(f)
    call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
    return f["id"]


def total():
    return call("GET", V)[1]["running_total_inr"]


def reset():
    call("POST", "/demo/reset")


def t01():
    r = submit(finding(AIR, 1))
    return r["status"] == "AUTO_APPROVED" and total() == 400, f"status={r['status']} total={total()}"


def t02():
    submit(finding(AIR, 1))
    r = submit(finding(AIR, 2, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades"))
    return r["status"] == "AUTO_APPROVED" and total() == 900, f"status={r['status']} total={total()}"


def t03():
    submit(finding(AIR, 1))
    submit(finding(AIR, 2, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades"))
    r = submit(finding(AIR, 3, estimated_cost_inr=200, component_code="BULB", title="Bulb"))
    return r["status"] == "PENDING_APPROVAL" and total() == 900, f"status={r['status']} total={total()}"


def t04():
    r = submit(finding(BRAKES, 4, estimated_cost_inr=50))
    return r["status"] == "PENDING_APPROVAL", f"status={r['status']}"


def t05():
    f = finding(BRAKES)
    r = submit(f)
    return r["status"] == "BLOCKED_NEEDS_PHOTOS", f"status={r['status']}"


def t06():
    f = finding(BRAKES, 6)
    submit(f)
    s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "DECLINE"})
    notes = call("GET", f"{V}/notifications?audience=advisor")[1]
    return bool(r and r["escalated_to_advisor"]) and any("declined" in n["message"] for n in notes), f"escalated={r and r['escalated_to_advisor']}"


def t07():
    fid = approved_brakes()
    v = call("POST", f"/findings/{fid}/completion", GOOD)[1]["verification"]
    return v["status"] == "Incomplete Submission", v["status"]


def t08():
    fid = approved_brakes()
    upload(fid, png(2), "completion", "after_photo")
    v = call("POST", f"/findings/{fid}/completion", {**GOOD, "actual_cost_inr": 2100})[1]["verification"]
    return v["status"] == "Additional Approval Required" and v["extra_authorization_inr"] == 300, f"{v['status']} extra={v['extra_authorization_inr']}"


def t09():
    out = []
    for label, scale in (("same photo", 1.0), ("50% resized", 0.5)):
        reset()
        fid = approved_brakes(1)
        upload(fid, png(1, scale), "completion", "after_photo")
        out.append((label, call("POST", f"/findings/{fid}/completion", GOOD)[1]["verification"]["status"]))
    return all(s == "Review Required" for _, s in out), str(out)


def t10():
    approved_brakes()
    ok_before = call("GET", f"{V}/audit/verify")[1]["ok"]
    call("POST", "/demo/tamper/V-1001?seq=4")
    bad = call("GET", f"{V}/audit/verify")[1]
    return ok_before and bad["ok"] is False and bad["first_bad_seq"] == 4, f"before_ok={ok_before} after={bad}"


def snapshot():
    v = call("GET", V)[1]
    return (v["profile"], v["findings"], v["running_total_inr"], call("GET", f"{V}/notifications")[1],
            [(e["seq"], e["event_type"], e["payload"]) for e in call("GET", f"{V}/audit")[1]])


def t11():
    fresh = snapshot()
    fid = approved_brakes()
    upload(fid, png(2), "completion", "after_photo")
    call("POST", f"/findings/{fid}/completion", {**GOOD, "actual_cost_inr": 2100})
    call("PUT", f"{V}/profile", {"spend_limit_inr": 300})
    changed = snapshot() != fresh
    reset()
    return changed and snapshot() == fresh, f"changed_first={changed}"


def t12():
    f = finding(AIR)
    x = f.get("explanation") or {}
    return x.get("source") == "fallback" and bool(x.get("summary")), f"source={x.get('source')}"


TESTS = [
    (1, "Routine 400 is auto-approved", t01), (2, "Further 500 routine auto-approved (total 900)", t02),
    (3, "Further 200 routine goes to customer (total would be 1100)", t03), (4, "50 safety item still asks the customer", t04),
    (5, "Replacement without a photo is blocked", t05), (6, "Declining a safety item alerts the advisor", t06),
    (7, "No after photo -> Incomplete Submission", t07), (8, "2100 vs 1800 -> Additional Approval Required (+300)", t08),
    (9, "Same or resized photo -> Review Required", t09), (10, "Editing one audit row fails verification at that entry", t10),
    (11, "Reset restores the seed data exactly", t11), (12, "No live model -> fallback explanation still appears", t12),
]


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("FAIL  Pillow is not installed. Run: pip install -r backend/requirements.txt")
        return
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/acc.db", "UPLOAD_DIR": f"{tmp}/up", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": "", "PYTHONUTF8": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(60):
            try:
                if call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        if not up:
            print("FAIL  API did not start (is port %d in use?)" % PORT)
            return
        print(f"{'#':>2}  {'RESULT':<6} TEST")
        for n, name, fn in TESTS:
            reset()
            try:
                ok, detail = fn()
            except Exception as e:  # a crash is a FAIL, never a silent pass
                ok, detail = False, f"{type(e).__name__}: {e}"
            rows.append(ok)
            print(f"{n:>2}  {'PASS' if ok else 'FAIL':<6} {name}" + ("" if ok else f"\n        -> {detail}"))
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
    passed = sum(rows)
    print(f"\n{passed} of 12 acceptance tests passed." + ("  GATE: green. Now run it once more." if passed == 12 == len(rows) else "  GATE: NOT green."))
    sys.exit(0 if passed == 12 == len(rows) else 1)
