"""REPAIRX full verification. Save as scripts/verify_all.py, then run from the repo root with the backend venv active:
    python scripts/verify_all.py
Runs: backend tests, the Day 1-3 HTTP checks, the frontend build, the frontend screen tests (against its OWN temporary
API and database, never yours), and a Git safety check (no secrets or junk tracked, nothing unpushed).
Exit code 0 = no FAIL (WARN and SKIP do not fail the run)."""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
FRONTEND = os.path.join(ROOT, "frontend")
NPM = shutil.which("npm")
IS_WIN = os.name == "nt"
rows = []


def report(status, name, detail=""):
    rows.append(status)
    print(f"{status:<5} {name}" + (f"  ({detail})" if detail else ""))


def run(cmd, cwd, env=None, timeout=600):
    # Force UTF-8 for the child process and for reading its output. Without this, Windows pipes use cp1252,
    # which cannot print the rupee sign used in the check names, and the child crashes.
    child_env = {**(env if env is not None else os.environ), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(cmd, cwd=cwd, env=child_env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, shell=IS_WIN and cmd[0] == NPM)


def last_line(text):
    lines = [l for l in (text or "").strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


def port_free(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


SECRET_PATTERNS = [
    (re.compile(r"LLM_API_KEY[ \t]*=[ \t]*(?!paste|your|<|x{3})\S{8,}"), "LLM_API_KEY with a value"),
    (re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"), "Anthropic-style key"),
    (re.compile(r"sk-[A-Za-z0-9]{24,}"), "OpenAI-style key"),
    (re.compile(r"AIza[0-9A-Za-z_-]{30,}"), "Google-style key"),
    (re.compile(r"postgresql(\+\w+)?://[^\s:@/]+:(?!YOUR_PASSWORD|PASSWORD|password|pw\b|repairx\b)[^\s@/]{4,}@"), "database URL with a password"),
]
JUNK = re.compile(r"(^|/)(\.env|node_modules|\.venv|uploads)(/|$)|\.db$|\.sqlite3?$|\.pem$")


def check_git():
    if not shutil.which("git") or git("rev-parse", "--is-inside-work-tree").returncode != 0:
        print("SKIP  Git checks (not a Git repository, or git not installed)")
        return
    tracked = git("ls-files").stdout.splitlines()
    junk = [f for f in tracked if JUNK.search(f) and not f.endswith(".env.example")]
    report("PASS" if not junk else "FAIL", "No secrets files or junk are tracked by Git", ", ".join(junk[:5]))
    hits = []
    for f in tracked:
        if f.endswith((".png", ".jpg", ".jpeg", ".webp", ".mp4", ".zip", ".lock")) or "package-lock" in f:
            continue
        try:
            text = open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for pat, label in SECRET_PATTERNS:
            if pat.search(text):
                hits.append(f"{f}: {label}")
    report("PASS" if not hits else "FAIL", "No API keys or database passwords inside tracked files", "; ".join(hits[:3]))
    dirty = git("status", "--porcelain").stdout.strip()
    report("PASS" if not dirty else "WARN", "Everything is committed", "uncommitted changes: run git add . and git commit" if dirty else "")
    sb = git("status", "-sb").stdout.splitlines()[0] if git("status", "-sb").stdout else ""
    if "..." not in sb:
        report("WARN", "Branch is pushed to GitHub", "no upstream: run git push -u origin <branch>")
    elif "ahead" in sb:
        report("WARN", "Branch is pushed to GitHub", "commits not pushed yet: run git push")
    else:
        report("PASS", "Branch is pushed to GitHub", sb)


def main():
    report("PASS" if sys.version_info >= (3, 10) else "FAIL", "Python 3.10 or newer", sys.version.split()[0])

    p = run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], BACKEND)
    report("PASS" if p.returncode == 0 else "FAIL", "Backend test suite", last_line(p.stdout))

    for day in (1, 2, 3, 4, 5):
        script = os.path.join(ROOT, "scripts", f"verify_day{day}.py")
        if not os.path.exists(script):
            print(f"SKIP  Day {day} HTTP checks (scripts/verify_day{day}.py missing)")
            continue
        r = run([sys.executable, script], ROOT)
        ok = r.returncode == 0
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
        reason = "; ".join(fails[:3]) or last_line(r.stderr) or last_line(r.stdout)   # always show WHY it failed
        report("PASS" if ok else "FAIL", f"Day {day} HTTP checks", reason if not ok else "")

    if not NPM or not os.path.isdir(os.path.join(FRONTEND, "node_modules")):
        print("SKIP  Frontend build and tests (run `npm install` in frontend/ first)")
    else:
        b = run([NPM, "run", "build"], FRONTEND)
        report("PASS" if b.returncode == 0 else "FAIL", "Frontend build", last_line(b.stderr))
        if not port_free(8000):
            print("SKIP  Frontend screen tests: something is already using port 8000 (probably your running API).")
            print("      The tests reset the database, so they refuse to run against it. Stop your API and run this again.")
        else:
            tmp = tempfile.mkdtemp()
            env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/all.db", "UPLOAD_DIR": f"{tmp}/up", "DEMO_MODE": "1",
                   "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": ""}
            api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"], cwd=BACKEND, env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                up = False
                for _ in range(40):
                    try:
                        urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2)
                        up = True
                        break
                    except Exception:
                        time.sleep(0.25)
                if not up:
                    report("FAIL", "Temporary API for frontend tests started")
                else:
                    t = run([NPM, "test"], FRONTEND, env={**os.environ, "VITE_API_URL": "http://localhost:8000"})
                    out = (t.stdout or "") + "\n" + (t.stderr or "")
                    summary = [l.strip() for l in out.splitlines() if l.strip().startswith("Tests") and ("passed" in l or "failed" in l)]
                    why = [l.strip() for l in out.splitlines()
                           if l.strip().startswith(("×", "FAIL")) or "TestingLibraryElementError" in l or "AssertionError" in l or "ECONNREFUSED" in l]
                    detail = (summary[-1] if summary else last_line(out)) + ("  |  " + "  ;  ".join(why[:3]) if t.returncode != 0 and why else "")
                    report("PASS" if t.returncode == 0 else "FAIL", "Frontend screen tests", detail)
            finally:
                api.terminate()
                try:
                    api.wait(timeout=5)
                except Exception:
                    api.kill()
                shutil.rmtree(tmp, ignore_errors=True)

    check_git()


if __name__ == "__main__":
    main()
    fails, warns = rows.count("FAIL"), rows.count("WARN")
    print()
    if fails:
        print(f"{fails} CHECK(S) FAILED. Do not move on until these are fixed.")
    elif warns:
        print(f"No failures, but {warns} warning(s) above (usually: commit or push). Fix them, then run again.")
    else:
        print("ALL CHECKS PASSED. Safe to move to the next day.")
    sys.exit(1 if fails else 0)
