"""Episode 3: check every file as it arrives.   python ep03_door/run.py   (about 5 minutes: 1,280 files)
   python ep03_door/run.py --quick   shows one file only"""
import importlib.util, json, os, sys, tempfile, time
from collections import Counter
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{ROOT}/ep03_door", f"{ROOT}/pipeline", f"{ROOT}/scoreboard"]
import door, duckdb, load_plain, rules, score, great_expectations as gx, great_expectations.expectations as gxe
spec = importlib.util.spec_from_file_location("ep02", f"{ROOT}/ep02_tests/run.py"); ep02 = importlib.util.module_from_spec(spec); spec.loader.exec_module(ep02)
DATA = load_plain.DATA; NOV = ep02.NOV; F = f"{DATA}/landing/2026-11-13/claims_C07.csv"

print("1. One file, the old rule and the new ones: C07, 13 November"); df = door.read(F); D = door.Door()
old = D.run(D.suite("old", [gxe.ExpectColumnValuesToBeBetween(column="amount_ksh", min_value=1, max_value=20000)]), df).results[0]
print(f"   one limit for everything: {old.result['unexpected_count']} rows caught. Really wrong: {(df.visit_type == 'pharmacy').sum()}")
new = D.run(D.suite("rows", rules.row_rules()), df)
for r in new.results:
    k = r.expectation_config.kwargs; print(f"   {'pass' if r.success else 'FAIL'}  {r.expectation_config.type:<42} {str(k.get('column') or k.get('column_A')):<11} checked {r.result['element_count'] - (r.result.get('missing_count') or 0):>4}  wrong {r.result['unexpected_count']}  {(r.result.get('partial_unexpected_list') or [])[:2]}")
print("   the checkpoint says success =", new.success, "|", new.statistics)

print("\n2. Data Docs: the same result as a page"); tmp = tempfile.mkdtemp(); ctx = gx.get_context(mode="file", project_root_dir=tmp); ctx.variables.progress_bars = {"globally": False}
b = ctx.data_sources.add_pandas("landing").add_dataframe_asset("file").add_batch_definition_whole_dataframe("arrived"); s = ctx.suites.add(gx.ExpectationSuite(name="claims_at_the_door", expectations=rules.row_rules()))
cp = ctx.checkpoints.add(gx.Checkpoint(name="door", validation_definitions=[ctx.validation_definitions.add(gx.ValidationDefinition(name="v", data=b, suite=s))], actions=[gx.checkpoint.UpdateDataDocsAction(name="docs")]))
cp.run(batch_parameters={"dataframe": df}); pages = [os.path.join(p, f) for p, _, fs in os.walk(tmp) for f in fs if f.endswith(".html")]; print("   pages written:", len(pages), [os.path.relpath(p, tmp).split("/")[-1][:40] for p in pages])
if "--quick" in sys.argv: sys.exit()

print("\n3. Every file in November"); t = time.time(); refused, aside, found, n = door.check(f"{DATA}/landing", "2026-11"); sec = time.time() - t
print(f"   {n} files checked in {sec:.0f} s ({sec / n:.2f} s each)\n   refused, whole file: {len(refused)}   rows set aside: {sum(map(len, aside.values()))} in {len(aside)} files")
for why, c in Counter(v.split(": ")[-1] for v in refused.values()).most_common(): print(f"      {c:>3}  {why}")
print("   first alarm for clinic C17's creeping prices:", min(d for d, f in refused if f == "claims_C17.csv"), refused[min(k for k in refused if k[1] == "claims_C17.csv")])

print("\n4. Then the load, then Episode 2's tests"); db = f"{ep02.TMP}/door.duckdb"; con, stopped, _ = load_plain.load(f"{DATA}/landing", db=db, skip=set(refused))
for (d, f), ids in aside.items(): con.executemany("delete from claims where file_day=? and file_name=? and claim_id=?", [[d, f, i] for i in ids])
con.close(); print("   loads that stopped:", len(stopped)); ep02.dbt(db, "build", severity="warn"); c, a = ep02.one(db, "select * from finance_report")[0]
true = load_plain.load(f"{DATA}/clean")[0].execute(f"select count(*), sum(amount_ksh) from claims where {NOV}").fetchone()
print(f"   finance report: {c:,} claims, KSh {a:,} (KSh {a - true[1]:+,}), and {len(refused)} files to be sent again"); print("   set aside by dbt:", ep02.one(db, "select reason, count(*) from claims_quarantine group by 1"))
back = {(d, f) for d, f in refused}; print("   refused claims files hold", sum(sum(1 for _ in open(f"{DATA}/landing/{d}/{f}")) - 1 for d, f in back if f.startswith("claims")), "rows")

print("\n5. The score, with Episodes 0 to 3"); db0, stopped0 = ep02.fresh("plain"); ep02.dbt(db0, "build", severity="warn")
base = [dict(day=d, file=f, by="the load stopping") for d, f, _ in stopped0] + ep02.findings(db0); s0 = {i for i, _, y in score.score(base) if y}
score.save("ep03", found); score.show(score.score(base + found), s0); print("   November files flagged but fine:", score.false_alarms(found))
print("   rows no amount rule looked at:", duckdb.sql(f"select visit_type, count(*) from read_csv('{DATA}/landing/2026-11-23/claims_C13.csv') where visit_type not in {tuple(list(rules.LIMITS) + ['pharmacy'])} group by 1").fetchall())
print("\n6. False alarms on October, which is clean"); r, a, f, n = door.check(f"{DATA}/clean", "2026-10"); print(f"   {n} files checked, {len(f)} false alarms:", [(x["day"], x["file"], x["by"]) for x in f])
