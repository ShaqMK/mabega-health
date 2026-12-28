"""Runs inside the bench container: one night through Airflow, Spark and dbt, twice, and then the questions."""
import collections, json, os, re, subprocess, sys, time, urllib.error, urllib.parse as up, urllib.request as ur
HERE = os.path.dirname(os.path.abspath(__file__)); AF, DATA_PY = os.environ["AIRFLOW_BIN"], os.environ["DBT_BIN"]; URL = os.environ["OPENLINEAGE_URL"]
o = ur.build_opener(ur.ProxyHandler({})); get = lambda p: json.load(o.open(URL + "/api/v1/" + p, timeout=30)); q = lambda s: up.quote(s, safe="")
db = f"duckdb://{os.environ['MABEGA_DB']}"; fails = []
def sh(*a, **env): return subprocess.run(a, capture_output=True, text=True, env={**os.environ, **env}, cwd=HERE)
def say(*a, **env): r = sh(*a, **env); print((r.stdout + (r.stderr[-1500:] if r.returncode else "")).rstrip()); r.returncode and fails.append(a[1])
def ask(*a): t = time.time(); say(f"{DATA_PY}/python", "ask.py", *a); print(f"      ({time.time() - t:.1f} s)")
def part(name, f):
    print(f"\n-- {name}", flush=True); t = time.time()
    try: f()
    except Exception as e: fails.append(name); print("   FAILED:", type(e).__name__, str(e)[:300])
    print(f"   {time.time() - t:.0f} s", flush=True)
def ready():
    for i in range(60):
        try: get("namespaces"); print(f"   Marquez answers after about {i * 3} s"); return
        except Exception as e: last = e; time.sleep(3)
    raise RuntimeError(f"Marquez didn't answer: {last}")
def night(declare):
    r = sh(f"{AF}/airflow", "dags", "test", "mabega_nightly", DECLARE=declare); text = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr); keep = [l for l in text.splitlines() if re.search(r"Done\. PASS|rows: \d|in the warehouse|DagRun Finished|Failed to emit", l)]
    for l in keep: print("  ", re.sub(r"^\S+Z \[\w+ *\] ", "", l)[:150].split(" [airflow")[0].split(", logical_date")[0].rstrip())
    if "state=success" not in text and "DagRun failed" in text or "Done. PASS" not in text: print("\n".join(text.splitlines()[-60:])[:6000]); raise RuntimeError("the night failed")
def pictures():
    evs = get("events/lineage?limit=1000")["events"]; print("   events:", len(evs), dict(collections.Counter("dbt" if "dbt" in e["producer"] else "Spark" if "spark" in e["producer"] else "Airflow" if "airflow" in e["producer"] else "by hand" for e in evs)), dict(collections.Counter(e["eventType"] for e in evs)))
    g = get("lineage?depth=20&nodeId=" + q(f"dataset:{db}:mabega.main.claims"))["graph"]; print("   on Marquez's map with claims:", sorted(x["id"].split("/")[-1].split(".")[-1] for x in g if x["type"] == "DATASET"))
def columns():
    for t in ("stg_claims", "claims"):
        try: r = get("column-lineage?withDownstream=true&nodeId=" + q(f"datasetField:{db}:mabega.main.{t}:amount_ksh")); print(f"   Marquez's column answer for {t}.amount_ksh:", sorted(x["id"].split("main.")[-1] for x in r["graph"]))
        except urllib.error.HTTPError as e: print(f"   Marquez's column answer for {t}.amount_ksh: HTTP {e.code}", e.read()[:160])
def green():
    for j in get("namespaces/mabega/jobs?limit=200")["jobs"]:
        if j.get("latestRun") and j["outputs"]: print("  ", j["latestRun"]["state"], j["name"].replace("dbt-run-reports.mabega.main.reports.", "dbt "))
def web():
    u = os.environ.get("MARQUEZ_WEB")
    if not u: print("   no web page here"); return
    for i in range(20):
        try: print("   web page:", o.open(u, timeout=20).status); return
        except Exception as e: last = e; time.sleep(3)
    raise RuntimeError(last)
def total(): say(f"{DATA_PY}/python", "-c", "import duckdb, os; c = duckdb.connect(os.environ['MABEGA_DB'], read_only=True); print('   finance report:', [(str(a)[:10], int(b)) for a, b in c.execute('select * from finance_report').fetchall()]); print('   16 November:', c.execute(\"select count(*), sum(amount_ksh) from claims where file_day = '2026-11-16'\").fetchone())")
if __name__ == "__main__":
    part("Marquez", ready); part("The evening before", lambda: say(f"{DATA_PY}/python", "history.py")); part("Airflow's own database", lambda: sh(f"{AF}/airflow", "db", "migrate"))
    part("Night 1: the Python step says nothing", lambda: night("no")); part("landing is wrong. Which reports?", lambda: ask("landing"))
    part("Night 2: the Python step says what it reads and writes", lambda: night("yes"))
    part("landing is wrong. Which reports?", lambda: ask("landing")); part("claims.amount_ksh is wrong. Which reports?", lambda: ask("claims", "amount_ksh")); part("payments is wrong", lambda: ask("payments"))
    part("What the map holds", pictures); part("Did every job succeed?", green); part("And the money", total); part("Marquez's own column answers", columns)
    part("Kilonzo's spreadsheet, by hand", lambda: (say(f"{AF}/python", "sheet.py"), ask("finance_report"), ask("landing"))); part("The web page", web)
    if "--truth" in sys.argv: part("The map against the truth, 20 mistakes", lambda: say(f"{DATA_PY}/python", "truth.py"))
    print("\nEverything worked" if not fails else f"\nFAILED: {fails}"); sys.exit(bool(fails))
