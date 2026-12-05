"""Day 4 verification. Run from the repo root:  python scripts/verify_day4.py
Starts the API on a temporary database and walks the Proof-of-Repair flows over real HTTP with real generated images.
Needs Pillow (pip install -r backend/requirements.txt)."""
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
PORT = 8768
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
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
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def make_image(seed):
    from PIL import Image, ImageDraw
    r = random.Random(seed)
    im = Image.new("RGB", (320, 240), (r.randint(40, 200),) * 3)
    d = ImageDraw.Draw(im)
    for _ in range(25):
        x0, y0 = r.randint(0, 280), r.randint(0, 200)
        d.rectangle([x0, y0, x0 + r.randint(20, 140), y0 + r.randint(20, 110)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    return im


def png(seed, scale=1.0, fmt="PNG"):
    im = make_image(seed)
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)))
    out = BytesIO()
    im.save(out, fmt, **({"quality": 60} if fmt == "JPEG" else {}))
    return out.getvalue()


BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800)
GOOD = dict(actual_cost_inr=1800, part_manufacturer="Brand X", part_number="ABC123", technician_confirmed=True)


def approved_brakes(seed=1):
    f = call("POST", "/visits/V-1001/findings", {**BRAKES, "submit": False})[1]
    upload(f["id"], png(seed), "finding", "finding_photo")
    call("POST", f"/findings/{f['id']}/submit")
    call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
    return f["id"]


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

    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v4.db", "UPLOAD_DIR": f"{tmp}/uploads", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": "", "PYTHONUTF8": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

        # test 7: missing after photo, then fixed
        call("POST", "/demo/reset")
        fid = approved_brakes()
        s, r = call("POST", f"/findings/{fid}/completion", GOOD)
        check("Test 7: no after photo -> Incomplete Submission", s == 200 and r["verification"]["status"] == "Incomplete Submission")
        upload(fid, png(2), "completion", "after_photo")
        s, r = call("POST", f"/findings/{fid}/completion", GOOD)
        check("Adding a different after photo -> Documentation Complete", r["verification"]["status"] == "Documentation Complete")

        # test 8: cost overrun
        call("POST", "/demo/reset")
        fid = approved_brakes()
        upload(fid, png(2), "completion", "after_photo")
        s, r = call("POST", f"/findings/{fid}/completion", {**GOOD, "actual_cost_inr": 2100})
        v = r["verification"]
        check("Test 8: final cost 2100 vs 1800 -> Additional Approval Required, extra 300",
              v["status"] == "Additional Approval Required" and v["extra_authorization_inr"] == 300)
        check("The extra 300 is NOT counted until the customer approves", call("GET", "/visits/V-1001")[1]["running_total_inr"] == 1800)
        s, r = call("POST", f"/findings/{fid}/extra-decision", {"decision": "APPROVE"})
        check("Customer approves the extra -> documentation completes at 2100",
              r["verification"]["status"] == "Documentation Complete" and r["finding"]["approved_amount_inr"] == 2100)

        # test 9: reused / resized / re-saved photos
        for label, make in (("the same photo", lambda: png(1)), ("a 50% resized copy", lambda: png(1, 0.5)),
                            ("a re-saved JPEG copy", lambda: png(1, 1.0, "JPEG"))):
            call("POST", "/demo/reset")
            fid = approved_brakes(seed=1)
            e = upload(fid, make(), "completion", "after_photo")
            s, r = call("POST", f"/findings/{fid}/completion", GOOD)
            check(f"Test 9: {label} reused as the after photo -> Review Required",
                  r["verification"]["status"] == "Review Required" and bool(e["similar_images"]))
        call("POST", "/demo/reset")
        fid = approved_brakes(seed=1)
        e = upload(fid, png(2), "completion", "after_photo")
        s, r = call("POST", f"/findings/{fid}/completion", GOOD)
        check("A genuinely different photo is not flagged", e["similar_images"] == [] and r["verification"]["status"] == "Documentation Complete")

        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain (evidence, completion, verification entries) verifies", s == 200 and v["ok"] is True)
        n = len(call("GET", "/visits/V-1001/audit")[1])
        call("POST", f"/demo/tamper/V-1001?seq={n}")
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Tampering with the last entry is detected", s == 200 and v["ok"] is False and v["first_bad_seq"] == n)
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
    print("\n" + ("ALL CHECKS PASSED. Day 4 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
