"""Episode 1: ten minutes of looking, before writing any rule.   python ep01_quiet/look_first.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pipeline")); import load_plain
for month, folder in (("2026-10", "clean"), ("2026-11", "landing")):
    con = load_plain.load(f"{load_plain.DATA}/{folder}", month)[0]; print(f"\n=== {month}")
    print(con.sql("select column_name, min, max, approx_unique, null_percentage from (summarize claims)").df().to_string(index=False))
    print(con.sql("select visit_type, count(*) as claims from claims group by 1 order by 2 desc").df().to_string(index=False))
    print(con.sql("select length(member_no) as digits, count(*) as claims from claims group by 1 order by 1").df().to_string(index=False))
print("\n=== 8 to 11 November, by visit date: report and truth"); a = load_plain.load(f"{load_plain.DATA}/landing")[0]; b = load_plain.load(f"{load_plain.DATA}/clean")[0]
q = "select visit_date, count(*), sum(amount_ksh) from claims where visit_date between '2026-11-08' and '2026-11-11' and clinic_code='C09' group by 1 order by 1"
for x, y in zip(a.execute(q).fetchall(), b.execute(q).fetchall()): print("  ", x[0], "report", x[1:], "really", y[1:])
print("   missing days on the report:", [str(d[0]) for d in b.execute(q).fetchall() if d[0] not in {x[0] for x in a.execute(q).fetchall()}])
