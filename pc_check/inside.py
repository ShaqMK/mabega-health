"""Runs inside the bench container. python inside.py dbt | marquez"""
import json, os, re, shutil, subprocess, sys, time, urllib.parse as up, urllib.request as ur
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); WORK = os.environ.get("CHECK_WORK", "/work"); API = os.environ.get("MARQUEZ_API", "http://marquez:5000") + "/api/v1/"
sys.path.insert(0, f"{REPO}/pipeline")

def dbt():
    import duckdb, load_plain
    print("  ", " ".join(subprocess.run(["dbt", "--version"], capture_output=True, text=True).stdout.split())[:200])
    proj = f"{WORK}/dbt"; shutil.rmtree(proj, ignore_errors=True); shutil.copytree(f"{REPO}/ep02_tests/dbt", proj)
    for name, v in (("stop", {"severity": "error", "quarantine": False}), ("warn", {"severity": "warn", "quarantine": False}), ("set aside", {"severity": "warn"})):
        db = f"{WORK}/check.duckdb"; [os.remove(p) for p in (db, db + ".wal") if os.path.exists(p)]
        load_plain.load(f"{load_plain.DATA}/landing", db=db)[0].close()
        r = subprocess.run(["dbt", "build", "--profiles-dir", ".", "--vars", json.dumps(v)], cwd=proj, capture_output=True, text=True, env={**os.environ, "MABEGA_DB": db})
        text = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr); print(f"\n   --- {name}: exit code {r.returncode}")
        [print("     ", l[:170]) for l in [l for l in text.splitlines() if l.strip()][-28:]]
        c = duckdb.connect(db, read_only=True); have = {x[0] for x in c.execute("select table_name from information_schema.tables").fetchall()}
        print("      finance report:", c.execute("select * from finance_report").fetchall() if "finance_report" in have else "none")
        if "claims_quarantine" in have: print("      quarantine:", c.execute("select reason, count(*) from claims_quarantine group by 1 order by 2 desc").fetchall())
        c.close()

def marquez():
    o = ur.build_opener(ur.ProxyHandler({})); get = lambda p: json.load(o.open(API + p, timeout=20))
    for i in range(60):                                        # wait for a real answer, not only for an open port
        try: get("namespaces"); break
        except Exception as e: last = e; time.sleep(3)
    else: raise SystemExit(f"Marquez didn't answer: {last}")
    print(f"   answering after about {i * 3} s"); codes = []
    for l in open(f"{REPO}/pc_check/events.jsonl"):
        q = ur.Request(API + "lineage", l.encode(), {"Content-Type": "application/json"}, method="POST")
        try: codes.append(o.open(q, timeout=20).status)
        except Exception as e: codes.append(str(e)[:80])
    print("   events:", len(codes), "answers:", {c: codes.count(c) for c in set(codes)}); time.sleep(3)
    for n in get("namespaces")["namespaces"]:
        for d in get("namespaces/" + up.quote(n["name"], safe="") + "/datasets")["datasets"]:
            if d["name"].endswith(".claims"):
                g = get("lineage?depth=10&nodeId=" + up.quote(f"dataset:{n['name']}:{d['name']}", safe=""))["graph"]
                print("   on the map with claims:", sorted(x["id"].split(".")[-1] for x in g if x["type"] == "DATASET"))
    for i in range(10):
        try: print("   web page:", o.open("http://web:3000", timeout=20).status); break
        except Exception as e: last = e; time.sleep(3 if os.path.isdir("/repo") else 0)
    else: print("   web page:", str(last)[:120])

if __name__ == "__main__": globals()[sys.argv[1]]()
