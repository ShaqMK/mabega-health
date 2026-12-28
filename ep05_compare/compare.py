"""Episode 5: compare what arrived with what each clinic says it sent, and with what's usual.
   python ep05_compare/compare.py   (two or three minutes)"""
import csv, glob, importlib.util, os, statistics as st, sys
from collections import defaultdict
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{ROOT}/pipeline", f"{ROOT}/scoreboard"]
import load_plain, score
DATA = load_plain.DATA; CLINICS = [r["clinic_code"] for r in csv.DictReader(open(f"{DATA}/reference/clinics.csv"))]

def arrived(folder, month):
    """{(day, clinic): (rows, shillings)} loaded by 06:00, by the clinic on the file."""
    con = load_plain.load(folder, month)[0]
    return {(d, c): (n, a) for d, c, n, a in con.execute("select file_day::varchar, file_name[8:10], count(*), coalesce(sum(amount_ksh), 0)::bigint from claims group by 1, 2").fetchall()}

def said(folder, month):
    """{(day, clinic): (rows, shillings)} from the clinics' own totals that had arrived by 06:00."""
    import datetime as dt; out = {}
    for f in sorted(glob.glob(f"{folder}/{month}-*/_clinic_totals.csv")):
        d = os.path.basename(os.path.dirname(f)); six = f"{dt.date.fromisoformat(d) + dt.timedelta(days=1)} 06:00"
        for r in csv.DictReader(open(f)):
            if r["arrived_at"] <= six: out[d, r["clinic_code"]] = (int(r["claims"]), int(r["amount_ksh"]))
    return out

def by_clinic(a, s, amounts=True):
    """The check: every clinic, every day. Nothing at all from a clinic is a finding too."""
    out = []
    for d in sorted({d for d, _ in a} | {d for d, _ in s}):
        for c in CLINICS:
            x, y = a.get((d, c)), s.get((d, c)); why = None
            if x is None and y is None: why = "nothing came"
            elif x is None or y is None: why = "only one of the two came"
            elif x[0] != y[0]: why = f"rows: {x[0]} came, {y[0]} sent"
            elif amounts and x[1] != y[1]: why = f"KSh: {x[1]:,} came, {y[1]:,} sent"
            if why: out.append(dict(day=d, file=f"claims_{c}.csv", by=f"clinic totals: {why}"))
    return out

def usual(a, day, c, weeks=4):
    """The middle value of the same weekday in the last four weeks."""
    import datetime as dt; d = dt.date.fromisoformat(day); v = [a[k][0] for k in ((str(d - dt.timedelta(days=7 * i)), c) for i in range(1, weeks + 1)) if k in a]
    return st.median(v) if v else None

if __name__ == "__main__":
    L, C = f"{DATA}/landing", f"{DATA}/clean"; a, s = arrived(L, "2026-11"), said(L, "2026-11"); n = lambda f: {i for i, _, y in score.score(f) if y} - {19}      # 19 is in the clinic's own totals too, so this can't see it. Its files only match here through other errors on the same days
    all_ = lambda d: [dict(day=d, file=f"claims_{c}.csv", by="day") for c in CLINICS]
    print("1. The same comparison, at four levels"); A, S = (sum(v[1] for v in a.values()), sum(v[1] for v in s.values())); print(f"   whole month: KSh {A:,} came, {S:,} sent, differs by {A - S:+,}")
    T = lambda x, i: {d: sum(v[i] for k, v in x.items() if k[0] == d) for d in {k[0] for k in x}}
    for what, f in (("each day, rows", [r for d in T(s, 0) if T(a, 0).get(d) != T(s, 0)[d] for r in all_(d)]), ("each day, shillings", [r for d in T(s, 1) if T(a, 1).get(d) != T(s, 1)[d] for r in all_(d)]), ("each clinic each day, rows", by_clinic(a, s, False)), ("each clinic each day, rows and shillings", by_clinic(a, s))):
        print(f"   {what:<42} {len(f) if 'clinic' in what else len(f) // 20:>3} {'files' if 'clinic' in what else 'days'} differ, pointing at {len(n(f))} of 20: {sorted(n(f))}")
    F = by_clinic(a, s); print("\n2. The swapped clinics, 25 to 30 November"); days = [f"2026-11-{d}" for d in range(25, 31)]
    for c in ("C15", "C16"): print("  ", c, "came", sum(a[d, c][1] for d in days), "sent", sum(s[d, c][1] for d in days))
    print("   first alarm:", next((f["day"], f["file"], f["by"]) for f in F if f["day"] in days and "C15" in f["file"]))
    print("\n3. Some of the findings"); [print("  ", f["day"], f["file"], f["by"]) for f in F if f["day"][-2:] in ("04", "17", "18", "19", "20", "25")]
    print("   the typing mistake, C18 on 19 November: came", a["2026-11-19", "C18"], "sent", s["2026-11-19", "C18"])
    print("   November files flagged but fine:", score.false_alarms(F)); o = by_clinic(arrived(C, "2026-10"), said(C, "2026-10")); print("   false alarms on October:", len(o))
    print("\n4. With nothing to compare with: is the number of rows unusual?"); both = {**arrived(C, "2026-10"), **a}; clean = arrived(C, "2026-11"); dev = {}
    for d in sorted({k[0] for k in clean}):
        for c in CLINICS:
            u = usual(both, d, c); dev[d, c] = (both.get((d, c), (0, 0))[0] - u) / u * 100
    bad = {k for k in dev if a.get(k, (0, 0))[0] != clean[k][0]}; print(f"   {len(dev)} clinic-days, {len(bad)} with the wrong number of rows:", {f"{c} {d[-2:]}": f"{dev[d, c]:+.0f}%" for d, c in sorted(bad)})
    print(f"   {'limit':>8} {'caught':>8} {'false alarms':>14}")
    for lim in (5, 10, 15, 20, 25, 30, 40, 50, 60): hit = {k for k, v in dev.items() if abs(v) > lim}; print(f"   {lim:>6} % {len(hit & bad):>4} of {len(bad)} {len(hit - bad):>12}")
    print("   over 25% and also more than so many rows away:")
    for rows in (0, 10, 15, 20, 25, 30):
        away = {k for k, v in dev.items() if abs(v) > 25 and abs(both.get(k, (0, 0))[0] - usual(both, *k)) > rows}; print(f"   {rows:>5} rows {len(away & bad):>4} of {len(bad)} {len(away - bad):>12}")
    good = sorted(abs(v) for k, v in dev.items() if k not in bad); print(f"   normal days: half are within {good[len(good) // 2]:.1f}%, 99 in 100 within {good[int(len(good) * .99)]:.1f}%, the largest {good[-1]:.1f}%")
    for name, low, high in (("under 40", 0, 40), ("40 to 99", 40, 100), ("100 or more", 100, 10**9)):
        fine = [k for k in dev if k not in bad and low <= clean[k][0] < high]; print(f"   good files with {name} rows: {sum(abs(dev[k]) > 25 for k in fine)} of {len(fine)} blamed at 25%")
    big = [k for k in dev if clean[k][0] >= 100]; small = [k for k in dev if clean[k][0] < 40]; w = lambda ks: max(abs(dev[k]) for k in ks if k not in bad); print(f"   largest normal swing: files over 100 rows {w(big):.0f}%, files under 40 rows {w(small):.0f}%")
    day = {d: sum(v[1] for k, v in both.items() if k[0] == d) for d in {k[0] for k in both}}; import datetime as dt; devd = {}
    for d in sorted(x for x in day if x > "2026-10-31"): v = [day[str(dt.date.fromisoformat(d) - dt.timedelta(days=7 * i))] for i in range(1, 5)]; devd[d] = (day[d] - st.median(v)) / st.median(v) * 100
    print("   shillings for the whole day, compared with usual:", {d[-2:]: f"{v:+.0f}%" for d, v in devd.items() if abs(v) > 12})

    print("\n5. The score, with Episodes 0 to 4"); before = score.saved("ep02", "ep03", "ep04"); s0 = {i for i, _, y in score.score(before) if y}; score.save("ep05", F); score.show(score.score(before + F), s0)
    print("\n6. The clinics send every flagged file again, this time right"); import glob as g, shutil, tempfile
    spec = importlib.util.spec_from_file_location("ep02", f"{ROOT}/ep02_tests/run.py"); ep02 = importlib.util.module_from_spec(spec); spec.loader.exec_module(ep02); tmp = tempfile.mkdtemp()
    door = [x for x in before if x["by"].startswith(("GX", "contract", "the load"))]; flagged = {(x["day"], x["file"][:10] if x["file"].startswith("claims") else "payments") for x in door + F}
    for d in sorted(g.glob(f"{L}/2026-11-*")): shutil.copytree(d, f"{tmp}/{os.path.basename(d)}")
    for d, stem in flagged:
        for f in g.glob(f"{tmp}/{d}/{stem}*.csv"): os.remove(f)
        src = "payments.csv" if stem == "payments" else f"{stem}.csv"; shutil.copy(f"{C}/{d}/{src}", f"{tmp}/{d}/{src}"); shutil.copy(f"{C}/{d}/_arrivals.csv", f"{tmp}/{d}/_arrivals.csv")
    db = f"{ep02.TMP}/again.duckdb"; load_plain.load(tmp, db=db)[0].close(); ep02.dbt(db, "build", severity="warn"); c, t = ep02.one(db, "select * from finance_report")[0]
    tc, tt = load_plain.load(C)[0].execute(f"select count(*), sum(amount_ksh) from claims where {ep02.NOV}").fetchone(); aside = ep02.one(db, "select reason, count(*), sum(amount_ksh) from claims_quarantine group by 1")
    print(f"   {len(flagged)} files sent again. Finance report: {c:,} claims, KSh {t:,}. Really: {tc:,} claims, KSh {tt:,}. Off by {t - tt:+,}"); print("   still set aside by dbt:", aside, " so the rest of the difference is", t + sum(int(x[2]) for x in aside) - tt)
    print("\n7. The same check as one SQL query (compare.sql)"); import duckdb, pandas as pd; q = duckdb.connect()
    q.register("arrived", pd.DataFrame([(d, c, *v) for (d, c), v in a.items()], columns=["day", "clinic_code", "claims", "amount_ksh"])); q.register("clinic_totals", pd.DataFrame([(d, c, *v) for (d, c), v in s.items()], columns=["day", "clinic_code", "claims", "amount_ksh"]))
    q.register("every_clinic_every_day", pd.DataFrame([(d, c) for d in sorted({k[0] for k in a}) for c in CLINICS], columns=["day", "clinic_code"])); r = {(x[1], x[0]) for x in q.execute(open(f"{ROOT}/ep05_compare/compare.sql").read()).fetchall()}
    print("   rows returned:", len(r), "| the same as the Python check:", r == {(f["day"], f["file"][7:10]) for f in F})
