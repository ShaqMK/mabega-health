"""Episode 8: November's alarms through the real Alertmanager, and Kilonzo's health page in Grafana. You need Docker running, and Python.

    python ep08_alerts/run.py            # about 20 minutes, plus the downloads the first time. Run it after 09:00, so that today's files count as missing
    python ep08_alerts/run.py --clean    # remove this demo's containers, image and data

Everything it prints also goes to mabega-ep08.log on your Desktop. It leaves the pages open for you to look at.
"""
import os, subprocess, sys, time, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent; DC = ["docker", "compose", "--project-directory", str(HERE), "-f", str(HERE / "docker-compose.yml")]
desk = [p for p in (Path(os.environ.get("OneDrive", "")) / "Desktop", Path.home() / "Desktop", Path.home() / "OneDrive" / "Desktop") if p.is_absolute() and p.is_dir()]
LOG = (desk[0] if desk else HERE) / "mabega-ep08.log"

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
    if int(mem) < 4.5e9: out("   Docker has less than 4.5 GB. This may be slow, or stop.")
    names = [x for x in cmd(["docker", "ps", "--format", "{{.Names}}"], show=False)[1].split() if not x.startswith("mabega-ep08")]
    if names: out("   Also running, and using memory: " + ", ".join(names))

def build(): cmd([*DC, "down", "-v", "--remove-orphans"], show=False, must=False); out("   building the image. The first time this takes several minutes"); cmd([*DC, "build", "bench", "mailbox"], show=False, last=40)
def start(): cmd([*DC, "up", "-d"], show=False); bench("python", "/repo/scripts/generate.py", last=2)
def findings():
    """November's findings, from Episodes 2 to 5. pc_check/ep07_ep08.py hands them over, to save time"""
    f = os.environ.get("MABEGA_FINDINGS")
    if f and os.path.isdir(f): cmd([*DC, "cp", f, "bench:/work/data/"], show=False); out("   taken from the Episode 7 run"); return
    for e in ("ep02_tests/run.py", "ep03_door/run.py", "ep04_contract/run.py", "ep05_compare/compare.py"): out(f"   {e}"); bench("python", f"/repo/{e}", show=False)
def fresh():                                                      # with an empty memory: Alertmanager never repeats a message it remembers sending
    cmd([*DC, "up", "-d", "--force-recreate", "--renew-anon-volumes", "--no-deps", "alertmanager", "plain"], show=False); time.sleep(6)
R = lambda how, am="alertmanager": cmd([*DC, "exec", "-T", "-e", f"ALERTMANAGER=http://{am}:9093", "bench", "python", "/repo/ep08_alerts/replay.py", how])
def rules():
    bench("python", "/repo/ep08_alerts/check_rules.py"); bench("python", "/repo/ep08_alerts/october.py"); cmd([*DC, "exec", "-T", "prometheus", "promtool", "check", "config", "/etc/mabega/prometheus.yml"]); cmd([*DC, "exec", "-T", "alertmanager", "amtool", "check-config", "/etc/mabega/alertmanager.yml"])
def replay():
    cmd([*DC, "stop", "prometheus"], show=False)                  # its own alarms would be counted too
    try: fresh(); R("plain", "plain"); fresh(); R("file", "plain"); fresh(); R("ours"); fresh(); R("quiet")
    finally: fresh(); cmd([*DC, "start", "prometheus"], show=False); time.sleep(30)
def live():
    bench("sh", "-c", ": > /signals/mail.jsonl"); bench("python", "/repo/ep07_watch/watch.py", "2026-11-19"); out("   waiting 60 s"); time.sleep(60)
    bench("python", "-c", "import json, urllib.request as u, collections as c; print('   firing:', dict(c.Counter(a['labels']['alertname'] + ' ' + a['state'] for a in json.load(u.urlopen('http://prometheus:9090/api/v1/alerts'))['data']['alerts']))); M = [json.loads(l) for l in open('/signals/mail.jsonl')]; print('   messages:', len(M)); [print('  ', m['to'], m['subject'], '|', m['text'].strip()) for m in M]")
def page():
    bench("sh", "-c", "python /repo/ep08_alerts/page_history.py > /signals/page.om"); cmd([*DC, "exec", "-T", "prometheus", "promtool", "tsdb", "create-blocks-from", "openmetrics", "/signals/page.om", "/prometheus"], show=False)
    cmd([*DC, "restart", "prometheus"], show=False); time.sleep(10); bench("python", "/repo/ep08_alerts/check_page.py")
def memory(): cmd(["docker", "stats", "--no-stream", "--format", "   {{.Name}}  {{.MemUsage}}"])

if __name__ == "__main__":
    if "--clean" in sys.argv: cmd([*DC, "down", "-v", "--remove-orphans", "--rmi", "local"], show=False); print("Removed."); sys.exit()
    LOG.write_text("", encoding="utf-8"); step("Docker", before); ok = step("Build", build) and step("Start, and make the data", start) and step("November's findings", findings)
    if ok: ok = all([step("The rules", rules), step("November, four ways", replay), step("Live: a morning with no files", live), step("Kilonzo's page", page)]); step("Memory", memory)
    if not ok: step("The containers' own messages", lambda: cmd([*DC, "logs", "--tail", "40", "grafana", "alertmanager", "prometheus", "mailbox"]))
    out(f"\nDone: {'everything worked' if ok else 'something FAILED'}.\nKilonzo's page: http://localhost:{os.environ.get('GRAFANA_PORT', '3060')}/d/health\nPlease send back: {LOG}, and a screenshot of that page\nFinished with it? python ep08_alerts/run.py --clean"); sys.exit(not ok)
