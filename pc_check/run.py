"""A short check on your computer, before Episode 6. You need Docker running, and Python.

    python pc_check/run.py            # about 5 minutes, plus the downloads the first time
    python pc_check/run.py --clean    # remove this check's containers and data

It answers two questions: does this season's dbt project run on dbt version 2, and does Marquez 0.51.1 take today's OpenLineage events?
Everything it prints also goes to mabega-check.log on your Desktop.
"""
import os, subprocess, sys, time, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent; DC = ["docker", "compose", "--project-directory", str(HERE), "-f", str(HERE / "docker-compose.yml")]
desk = [p for p in (Path(os.environ.get("OneDrive", "")) / "Desktop", Path.home() / "Desktop", Path.home() / "OneDrive" / "Desktop") if p.is_absolute() and p.is_dir()]
LOG = (desk[0] if desk else HERE) / "mabega-check.log"

def out(line=""):
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(line + "\n")

def cmd(a, show=True, must=True, last=200):
    p = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace"); text = (p.stdout + (p.stderr if p.returncode else "")).strip()
    if show or (must and p.returncode): [out(x) for x in text.splitlines()[-last:]]
    if must and p.returncode: raise RuntimeError(f"{' '.join(a[:2])} ... stopped with code {p.returncode}")
    return p.returncode, text
bench = lambda *a, **k: cmd([*DC, "exec", "-T", "bench", *a], **k)

def step(name, f):
    """One failure never stops the rest."""
    out(f"\n== {name}"); t = time.time()
    try: f(); out(f"   ok, {time.time() - t:.0f} s"); return True
    except Exception as e: out(f"   FAILED: {e}"); out("   " + traceback.format_exc().splitlines()[-1]); return False

def before():
    code, v = cmd(["docker", "info", "--format", "{{.ServerVersion}} {{.MemTotal}} {{.NCPU}}"], show=False, must=False)
    if code: out("Docker isn't answering. Start Docker Desktop, wait until it says it's running, and try again."); sys.exit(1)
    ver, mem, cpu = v.split()[:3]; out(f"   Docker {ver}, {int(mem) / 1e9:.1f} GB, {cpu} CPUs"); 
    if int(mem) < 4.5e9: out("   Docker has less than 4.5 GB. This may be slow, or stop.")

def dbt():
    cmd([*DC, "up", "-d", "bench"], show=False); bench("pip", "install", "-q", "--root-user-action=ignore", "dbt-oss==2.0.15", "duckdb==1.5.6", "pyyaml", last=15)
    bench("python", "/repo/scripts/generate.py", last=2); bench("python", "/repo/pc_check/inside.py", "dbt")

def marquez():
    cmd([*DC, "up", "-d", "db", "marquez", "web"], show=False); time.sleep(5)
    try: bench("python", "/repo/pc_check/inside.py", "marquez")
    finally: cmd(["docker", "stats", "--no-stream", "--format", "   {{.Name}}  {{.MemUsage}}"], must=False)

if __name__ == "__main__":
    if "--clean" in sys.argv: cmd([*DC, "down", "-v", "--remove-orphans"], show=False); print("Removed."); sys.exit()
    LOG.write_text("", encoding="utf-8"); step("Docker", before); a = step("dbt version 2 (dbt-oss)", dbt); b = step("Marquez 0.51.1", marquez)
    if not b: step("Marquez's own messages", lambda: cmd([*DC, "logs", "--tail", "40", "marquez", "web"]))
    out(f"\nDone. dbt 2: {'ran' if a else 'FAILED'}. Marquez: {'ran' if b else 'FAILED'}.\nMarquez's web page: http://localhost:{os.environ.get('MARQUEZ_WEB_PORT', '3050')}\nPlease send back: {LOG}\nFinished with it? python pc_check/run.py --clean")
