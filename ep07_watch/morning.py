"""Runs where Prometheus and the Collector can be reached: three nights, then every question in Episode 7."""
import json, os, subprocess, sys, time, urllib.parse as up, urllib.request as ur
HERE = os.path.dirname(os.path.abspath(__file__)); U = os.environ["PROMETHEUS"]; o = ur.build_opener(ur.ProxyHandler({})); fails = []
def run(*a):
    r = subprocess.run([sys.executable, f"{HERE}/{a[0]}", *a[1:]], capture_output=True, text=True); print(r.stdout.rstrip()); 
    if r.returncode: print(r.stderr[-1500:]); fails.append(a[0])
def ask(q):
    r = json.load(o.open(f"{U}/api/v1/query?" + up.urlencode({"query": q})))["data"]["result"]; print(f"   {q}\n      -> {[(x['metric'].get('clinic', ''), round(float(x['value'][1]), 1)) for x in r][:5] or 'nothing'}")
def head(s): print(f"\n-- {s}", flush=True)
if __name__ == "__main__":
    for i in range(40):
        try: o.open(f"{U}/-/ready"); break
        except Exception: time.sleep(3)
    if "--late" not in sys.argv:
        head("Three nights"); [run("watch.py", d) for d in ("2026-11-13", "2026-11-17", "2026-11-19")]; done = time.time(); time.sleep(5)
        head("Metrics: is something wrong?"); [ask(q) for q in ("mabega_files_due", "mabega_files_arrived", "mabega_files_due - mabega_files_arrived", "mabega_files_refused", "time() - mabega_night_last_success_seconds")]
        head("The trace: where did the time go?"); run("look.py", "trace"); head("Logs: what happened to this file?"); run("look.py", "logs", "nothing"); run("look.py", "logs", "aside"); run("look.py", "why", "claims_C17.csv")
        head("A label for every claim"); run("labels.py"); time.sleep(2); [ask(q) for q in ("count(labels_by_clinic)", "count(labels_by_claim)")]
        head("The job ended. A few minutes later"); time.sleep(max(0, 330 - (time.time() - done))); print(f"   {time.time() - done:.0f} s after"); [ask(q) for q in ("mabega_files_due - mabega_files_arrived", "time() - mabega_night_last_success_seconds", "time() - last_over_time(mabega_night_last_success_seconds[2d])")]
    else: head("Two months of arrivals: which rule notices?"); run("detect.py")
    print("\nEverything worked" if not fails else f"\nFAILED: {fails}"); sys.exit(bool(fails))
