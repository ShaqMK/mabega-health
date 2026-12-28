"""Episode 2: stop, warn, or set aside?   python ep02_tests/run.py   (about a minute)"""
import os, re, subprocess, sys, tempfile, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{ROOT}/pipeline", f"{ROOT}/scoreboard"]
import duckdb, load_plain, score
DATA = os.path.abspath(load_plain.DATA); BIN = os.path.dirname(sys.executable); TMP = tempfile.mkdtemp(); NOV = "visit_date between '2026-11-01' and '2026-11-30'"
def dbt(db, *a, **v):
    r = subprocess.run([os.path.join(BIN, "dbt"), *a, "--vars", json.dumps(v), "--profiles-dir", ".", "--target-path", f"{TMP}/t", "--log-path", TMP, "--no-use-colors"], cwd=f"{ROOT}/ep02_tests/dbt",
                       capture_output=True, text=True, env={**os.environ, "MABEGA_DB": db, "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"})
    if "Done. PASS=" not in r.stdout: sys.exit("dbt didn't run:\n" + r.stdout[-2500:])
    return r
def lines(r, pat): return [l[10:].strip() for l in r.stdout.splitlines() if re.search(pat, l)]
def one(db, q): c = duckdb.connect(db); x = c.execute(q).fetchall(); c.close(); return x
def fresh(name, folder="landing", month="2026-11"): p = f"{TMP}/{name}.duckdb"; c, stopped, _ = load_plain.load(f"{DATA}/{folder}", month, p); c.close(); return p, stopped
def findings(db):
    out = [dict(day=str(d), file=f, by=f"dbt: {r}") for d, f, r in one(db, "select distinct file_day, file_name, reason from claims_quarantine order by 1, 2")]
    return out + [dict(day=str(d), file=f, by=f"dbt: {r}") for d, f, r in one(db, "select distinct file_day, file_name, reason from payments_quarantine order by 1, 2")]
if __name__ == "__main__":
    true = load_plain.load(f"{DATA}/clean")[0].execute(f"select count(*), sum(amount_ksh) from claims where {NOV}").fetchone(); print(f"really: {true[0]:,} claims, KSh {true[1]:,}")
    print("\n1. STOP: every test is an error"); db, stopped = fresh("stop"); r = dbt(db, "build", severity="error", quarantine=False)
    print("  ", *lines(r, r"FAIL \d|SKIP rel|SKIP test|Done\."), sep="\n   "); print("   exit code", r.returncode, "| is there a finance report?", bool(one(db, "select 1 from information_schema.tables where table_name='finance_report'")))
    print("\n2. WARN: the same tests, as warnings"); db, _ = fresh("warn"); r = dbt(db, "build", severity="warn", quarantine=False)
    print("  ", *lines(r, r"WARN \d+ |Done\."), sep="\n   "); n, t = one(db, "select * from finance_report")[0]; print(f"   exit code {r.returncode} | finance report: {n:,} claims, KSh {t:,} (KSh {t - true[1]:+,})")
    print("\n3. SET ASIDE: bad rows to quarantine, the rest goes on"); db, _ = fresh("quarantine"); r = dbt(db, "build", severity="warn")
    print("  ", *lines(r, r"no_row_is_lost|_claims_claim_id|Done\."), sep="\n   "); n, t = one(db, "select * from finance_report")[0]; print(f"   exit code {r.returncode} | finance report: {n:,} claims, KSh {t:,} (KSh {t - true[1]:+,})")
    print("   arrived, kept, set aside:", one(db, "select (select count(*) from stg_claims), (select count(*) from claims), (select count(*) from claims_quarantine)")[0])
    for x in one(db, "select reason, count(*), count(distinct file_day || file_name), sum(amount_ksh) from claims_quarantine group by 1 order by 2 desc"): print("     ", *x)
    print("      payments:", one(db, "select reason, count(*), string_agg(payment_id || ' ' || amount_ksh, ', ') from payments_quarantine group by 1"))
    w = lambda c, y: c.execute(f"select clinic_code, sum(amount_ksh) from {y} where {NOV} group by 1").fetchall()
    c = duckdb.connect(db); cl = load_plain.load(f"{DATA}/clean")[0]; a, b = dict(w(c, "claims")), dict(w(cl, "claims")); c.close(); print("   clinics whose month is still wrong:", sum(a.get(k) != b[k] for k in b), "of 20")
    print("   repaired by putting the zeros back:", one(db, "select count(*) filter (m.member_no is not null), count(*) from claims_quarantine q left join members m on m.member_no = lpad(q.member_no, 7, '0') where q.reason = 'unknown member'")[0])
    print("\n4. The score"); base = [dict(day=d, file=f, by="the load stopping") for d, f, _ in stopped]; F = findings(db); s0 = score.score(base); s = score.score(base + F); score.save("ep02", base + F); score.show(s, {i for i, _, y in s0 if y}); print("   November files flagged but fine:", score.false_alarms(F))
    print("\n5. False alarms on October, which is clean"); db, _ = fresh("oct", "clean", "2026-10"); dbt(db, "build", severity="warn", first_day="2026-10-01", last_day="2026-10-31")
    print("   rows set aside:", one(db, "select reason, count(*) from claims_quarantine group by 1"), one(db, "select reason, count(*) from payments_quarantine group by 1"))
    for x in one(db, "select member_no, clinic_code, visit_date::varchar, visit_type, medicine_code, amount_ksh, count(*) from stg_claims group by all having count(*) > 1 limit 5"): print("     ", x)
