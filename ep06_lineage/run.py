"""Episode 6: one night through Airflow, Spark and dbt, with the lineage drawn by Marquez. You need Docker running, and Python.

    python ep06_lineage/run.py            # about 10 minutes, plus the downloads the first time (about 2 GB)
    python ep06_lineage/run.py --clean    # remove this demo's containers, image and data

Everything it prints also goes to mabega-ep06.log on your Desktop. It leaves Marquez's page open for you to look at.
"""
import os, subprocess, sys, time, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent; DC = ["docker", "compose", "--project-directory", str(HERE), "-f", str(HERE / "docker-compose.yml")]
desk = [p for p in (Path(os.environ.get("OneDrive", "")) / "Desktop", Path.home() / "Desktop", Path.home() / "OneDrive" / "Desktop") if p.is_absolute() and p.is_dir()]
LOG = (desk[0] if desk else HERE) / "mabega-ep06.log"

def out(line=""):
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(line + "\n")

def cmd(a, show=True, must=True, last=200):
    p = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL); text = (p.stdout + (p.stderr if p.returncode else "")).strip()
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
    if int(mem) < 5.5e9: out("   Docker has less than 5.5 GB. This may be slow, or stop.")
    names = [x for x in cmd(["docker", "ps", "--format", "{{.Names}}"], show=False)[1].split() if not x.startswith("mabega-ep06")]
    if names: out("   Also running, and using memory: " + ", ".join(names))

def build(): cmd([*DC, "down", "-v", "--remove-orphans"], show=False, must=False); out("   building the image. The first time this takes several minutes"); cmd([*DC, "build", "bench"], show=False, last=40)
def start(): cmd([*DC, "up", "-d"], show=False); bench("/opt/dbt/bin/python", "/repo/scripts/generate.py", last=2)
def versions():
    for e, names in (("airflow", "apache-airflow |openlineage"), ("dbt", "dbt-core |dbt-duckdb |openlineage"), ("spark", "pyspark ")): bench("sh", "-c", f"/opt/{e}/bin/pip list 2>/dev/null | grep -E '{names}' | tr -s ' ' | sed 's/^/   /'", must=False)
def night():
    p = subprocess.Popen([*DC, "exec", "-T", "bench", "python", "/repo/ep06_lineage/night.py", "--truth"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    for l in p.stdout: out(l.rstrip())
    if p.wait(): raise RuntimeError("one or more parts failed; see above")
def memory(): cmd(["docker", "stats", "--no-stream", "--format", "   {{.Name}}  {{.MemUsage}}"])

if __name__ == "__main__":
    if "--clean" in sys.argv: cmd([*DC, "down", "-v", "--remove-orphans", "--rmi", "local"], show=False); print("Removed."); sys.exit()
    LOG.write_text("", encoding="utf-8"); step("Docker", before)
    ok = step("Build", build) and step("Start, and make the data", start)
    if ok: step("Versions", versions); ok = step("The night, twice", night); step("Memory", memory)
    if not ok: step("Marquez's own messages", lambda: cmd([*DC, "logs", "--tail", "40", "marquez", "web"]))
    out(f"\nDone: {'everything worked' if ok else 'something FAILED'}.\nThe map: http://localhost:{os.environ.get('MARQUEZ_WEB_PORT', '3050')}\nPlease send back: {LOG}\nFinished with it? python ep06_lineage/run.py --clean")
