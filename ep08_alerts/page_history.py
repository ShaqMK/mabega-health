"""November on Kilonzo's page: one line for each morning, in Prometheus's own format.   python page_history.py > page.om   (python page_history.py --show prints it for people)"""
import collections, csv, datetime as dt, glob, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import alarms
EAT = dt.timezone(dt.timedelta(hours=3)); D = alarms.score.DATA; CLINICS = [r["clinic_code"] for r in csv.DictReader(open(f"{D}/reference/clinics.csv"))]
def mornings():
    """-> [(day, {clinic: why it isn't in the report}, shillings missing)]"""
    said = {}
    for f in glob.glob(f"{D}/landing/*/_clinic_totals.csv"):
        for r in csv.DictReader(open(f)): said[os.path.basename(os.path.dirname(f)), r["clinic_code"]] = int(r["amount_ksh"])
    out = collections.defaultdict(dict)
    for a in alarms.by_file(alarms.findings()):
        l = a["labels"]
        if l.get("clinic", "payments") != "payments": d = str((dt.datetime.strptime(l["morning"] + " 2026", "%d %b %Y") - dt.timedelta(days=1)).date()); out[d][l["clinic"]] = l["reason"]
    def about(d, c): x = dt.date.fromisoformat(d); return said.get((d, c)) or st.median(said[k] for k in ((str(x - dt.timedelta(days=7 * i)), c) for i in range(1, 5)) if k in said)      # a silent clinic: what's usual for that weekday
    days = [f"2026-11-{k:02d}" for k in range(1, 31)]; return [(d, out[d], int(sum(about(d, c) for c in out[d]))) for d in days]
def state(n): return 2 if n == 20 else 1 if n >= 18 else 0             # yes; yes, but; no
if __name__ == "__main__":
    M = mornings()
    if "--show" in sys.argv:
        for d, o, k in M: print("  ", d, ["NO", "yes, but", "YES"][state(20 - len(o))], 20 - len(o), "of 20", f"KSh {k:,}", dict(o) if len(o) < 5 else "")
        c = collections.Counter(state(20 - len(o)) for _, o, _ in M); print("   yes:", c[2], " yes, but:", c[1], " no:", c[0]); sys.exit()
    at = lambda d: int(dt.datetime.fromisoformat(d + "T06:00:00").replace(tzinfo=EAT).timestamp()) + 86400; series = collections.defaultdict(list)
    for d, o, k in M:
        for t in range(at(d), at(d) + 86400, 300):
            series["report_state", ""].append((state(20 - len(o)), t)); series["report_clinics_complete", ""].append((20 - len(o), t)); series["report_shillings_missing", ""].append((k, t))
            for c, why in o.items(): series["report_clinic_out", f'{{clinic="{c}",why="{why}"}}'].append((1, t))
    for name in dict.fromkeys(n for n, _ in series):
        print(f"# TYPE {name} gauge")
        for (n, l), v in sorted(series.items()):
            if n == name: [print(f"{n}{l} {x} {t}") for x, t in v]
    print("# EOF")
