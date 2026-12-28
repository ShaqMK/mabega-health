"""Episode 0: every number in "The big map".   python scripts/generate.py   first, then   python ep00_big_map/demo.py"""
import csv, json, os, re, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); os.chdir(ROOT)
sys.path[:0] = [f"{ROOT}/pipeline", f"{ROOT}/scoreboard"]
import load_plain, score, duckdb, pandas as pd
DATA = os.path.abspath(load_plain.DATA); BIN = os.path.dirname(sys.executable); TMP = tempfile.mkdtemp()
NOV = "visit_date between '2026-11-01' and '2026-11-30'"
def head(s): print(f"\n{s}")
def run(*a, env=None, cwd=None): return subprocess.run([os.path.join(BIN, a[0]), *a[1:]], capture_output=True, text=True, cwd=cwd, env={**os.environ, "PATH": BIN + os.pathsep + os.environ["PATH"], **(env or {})})

head("1. The pipeline as it is, with no checks")
db = os.path.join(TMP, "mabega.duckdb"); con, stopped, late = load_plain.load(f"{DATA}/landing", db=db); true, _, _ = load_plain.load(f"{DATA}/clean")
T = lambda c, w=NOV: c.execute(f"select count(*), sum(amount_ksh) from claims where {w}").fetchone()
a, b = T(con), T(true); print(f"   on the report: {a[0]:,} claims, KSh {a[1]:,}\n   really:        {b[0]:,} claims, KSh {b[1]:,}\n   difference:    KSh {a[1] - b[1]:,}")
for d, f, x in stopped: print("   the load stopped:", d, f, "|", x)
score.show(score.score([dict(day=d, file=f, by="the load stopping") for d, f, _ in stopped]))

head("2. Checking a file at the door: GX Core")
import great_expectations as gx, great_expectations.expectations as E
def door(day, clinic):
    df = pd.read_csv(f"{DATA}/landing/{day}/claims_{clinic}.csv", dtype={"member_no": str}); ctx = gx.get_context(mode="ephemeral"); ctx.variables.progress_bars = {"globally": False}
    batch = ctx.data_sources.add_pandas("landing").add_dataframe_asset("claims").add_batch_definition_whole_dataframe("file").get_batch({"dataframe": df})
    r = batch.validate(E.ExpectColumnValuesToBeBetween(column="amount_ksh", min_value=1, max_value=20000)); return r.success, r.result["unexpected_count"], len(df), int((df.visit_type == "pharmacy").sum())
for d in ("2026-11-12", "2026-11-13"): print("   C07", d, "success=%s, %s of %s rows outside 1 to 20,000 (%s are pharmacy rows)" % door(d, "C07"))
print("   largest amount in October:", load_plain.load(f"{DATA}/clean", "2026-10")[0].execute("select max(amount_ksh) from claims").fetchone()[0])

head("3. Testing the tables: dbt"); con.close(); env = {"MABEGA_DB": db, "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"}
# build the tables first, then test them, so that every test runs even if one fails
run("dbt", "run", "--profiles-dir", ".", "--target-path", f"{TMP}/target", "--log-path", TMP, env=env, cwd="dbt")
r = run("dbt", "test", "--profiles-dir", ".", "--target-path", f"{TMP}/target", "--log-path", TMP, "--no-use-colors", env=env, cwd="dbt")
if "Done. PASS=" not in r.stdout: sys.exit("dbt didn't run:\n" + r.stdout[-1500:])
for l in r.stdout.splitlines():
    if re.search(r"\b(PASS|FAIL|ERROR|SKIP|OK)\b.*(\[|=)|Got \d+ result", l): print("  ", l[10:].strip())

head("4. A contract")
for name, f in (("C05 on 19 November", "2026-11-19"), ("C05 on 20 November", "2026-11-20")):
    r = run("datacontract", "test", "contracts/claims.v1.yaml", env={"CLAIMS_FILE": f"{DATA}/landing/{f}/claims_C05.csv", "COLUMNS": "170", "NO_COLOR": "1"}); print(f"   {name}: exit code {r.returncode}")
    print("\n".join(dict.fromkeys("      " + " ".join(l.replace("│", "|").split()) for l in r.stdout.splitlines() if "│ failed" in l or "contract is" in l)))
v2 = f"{TMP}/claims.v2.yaml"; open(v2, "w").write(open("contracts/claims.v1.yaml").read().replace("version: 1.0.0", "version: 2.0.0").replace("name: amount_ksh", "name: amount"))
r = run("datacontract", "breaking", "contracts/claims.v1.yaml", v2, env={"COLUMNS": "150", "NO_COLOR": "1"}); print("   renaming amount_ksh in the contract: exit code", r.returncode); print("\n".join("      " + l for l in r.stdout.splitlines()[:14]))

head("5. Right total, wrong rows: 25 to 30 November"); con = duckdb.connect(db); six = "visit_date between '2026-11-25' and '2026-11-30' and clinic_code in ('C15', 'C16')"
for n, c in (("on the report", con), ("really", true)): print(f"   {n:<14}", dict(c.execute(f"select clinic_code, sum(amount_ksh) from claims where {six} group by 1 order by 1").fetchall()), "together", T(c, six)[1])

head("6. Freshness: 20 November, 08:00")
q = pd.Timestamp("2026-11-20 08:00"); last = {}
for d in ("2026-11-17", "2026-11-18", "2026-11-19"):
    for x in csv.DictReader(open(f"{DATA}/landing/{d}/_arrivals.csv")):
        t = pd.Timestamp(x["arrived_at"])
        if t <= q and x["file"].startswith("claims"): last[x["file"][7:10]] = t
age = {c: (q - t).total_seconds() / 3600 for c, t in last.items()}; print("   hours since the newest file: C01 %.1f, the other %d clinics at most %.1f" % (age.pop("C01"), len(age), max(age.values()))); con.close()

head("7. Lineage: what is affected if the claims feed is wrong?"); ev = f"{TMP}/events.json"; open(f"{TMP}/ol.yml", "w").write(f"transport: {{type: file, log_file_path: {ev}, append: true}}\n")
run("dbt-ol", "run", "--profiles-dir", ".", "--target-path", f"{TMP}/target", "--log-path", TMP, env={**env, "OPENLINEAGE_CONFIG": f"{TMP}/ol.yml", "OPENLINEAGE_NAMESPACE": "mabega"}, cwd="dbt")
E_ = [json.loads(l) for l in open(ev)]; edges = {(i["name"].split(".")[-1], o["name"].split(".")[-1]) for e in E_ if e["eventType"] == "COMPLETE" for i in e.get("inputs", []) for o in e.get("outputs", [])}
seen, todo = [], ["claims"]
while todo:
    n = todo.pop(0); new = [b for a, b in sorted(edges) if a == n and b not in seen]; seen += new; todo += new
print(f"   {len(E_)} OpenLineage events"); [print("  ", a, "->", b) for a, b in sorted(edges)]; print("   downstream of claims:", seen)
