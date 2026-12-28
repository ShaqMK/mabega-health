"""Which rule notices a missing file, and when? Asked of Prometheus, on two months of real arrival times.   python detect.py"""
import collections, datetime as dt, json, os, sys, urllib.parse as up, urllib.request as ur
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, f"{HERE}/../scoreboard"]; import history, score
U = os.environ["PROMETHEUS"]; EAT = history.EAT; o = ur.build_opener(ur.ProxyHandler({})); M = "history_file_landed_seconds"
def ask(q, start=(10, 3, 0), end=(12, 1, 9)):
    """-> {clinic: [(when it starts being true, when it stops)]}. 5-minute steps, a week at a time"""
    a, b = (dt.datetime(2026, *x, tzinfo=EAT).timestamp() for x in (start, end)); hits = collections.defaultdict(list)
    while a <= b:
        z = min(a + 7 * 86400 - 300, b); r = json.load(o.open(f"{U}/api/v1/query_range?" + up.urlencode(dict(query=q, start=a, end=z, step=300))))["data"]["result"]
        for x in r: hits[x["metric"].get("clinic", "")] += [int(t) for t, _ in x["values"]]
        a = z + 300
    out = {}
    for c, ts in hits.items():
        runs = []
        for t in ts:
            if runs and t - runs[-1][1] == 300: runs[-1][1] = t
            else: runs.append([t, t])
        out[c] = runs
    return out
say = lambda t: f"{dt.datetime.fromtimestamp(t, EAT):%d %b %H:%M}"
MIDNIGHT = "(time() - time() % 86400)"                     # midnight in UTC is 03:00 in Nairobi. No file lands before that
def due(hour_utc): return f"({M} < scalar({MIDNIGHT.replace('time()', 'vector(time())')})) and on() (hour() >= {hour_utc})"
if __name__ == "__main__":
    real = {("C11", "18 Nov"): "17 Nov, never came", ("C01", "20 Nov"): "19 Nov, came at 08:39"}
    def report(name, q):
        r = ask(q); alarms = [(c, *x) for c, v in r.items() for x in v]; good = {k: next((x for x in alarms if x[0] == k[0] and say(x[1])[:6] == k[1]), None) for k in real}; false = [x for x in alarms if (x[0], say(x[1])[:6]) not in real]
        print(f"   {name:<34}", " | ".join(f"{k[0]}: " + (f"{say(v[1])[7:]}" if v else "never") for k, v in good.items()), f"| false alarms: {len(false)}", [f"{x[0]} {say(x[1])}" for x in false][:4]); return good
    print("1. Rule A: how old is the newest file?")
    for h in (24, 25, 26, 27, 28, 30): report(f"older than {h} hours", f"time() - {M} > {h * 3600}")
    print("\n2. Rule B: is today's file here by the time we agreed?"); g = report("due by 06:00 (hour() >= 3, UTC)", due(3)); print("  ", {k[0]: f"{say(v[1])} until {say(v[2])}" for k, v in g.items()})
    report("the mistake: hour() >= 6", due(6)); print("\n3. Is it late, or never coming?"); report("still missing at 09:00", due(6))
    A = history.arrivals(); m = lambda t: (dt.datetime.fromtimestamp(t, EAT).hour * 60 + dt.datetime.fromtimestamp(t, EAT).minute); allm = sorted((m(t) for v in A.values() for t in v), reverse=True)
    print("   the latest arrivals of two months:", [f"{x // 60:02d}:{x % 60:02d}" for x in allm[:4]], "of", len(allm))
    import csv, glob; ok = collections.Counter(); files = collections.Counter()
    for f in sorted(glob.glob(f"{history.DATA}/landing/*/_arrivals.csv")):
        d = os.path.basename(os.path.dirname(f)); six = f"{dt.date.fromisoformat(d) + dt.timedelta(days=1)} 06:00"; n = len({r["file"][7:10] for r in csv.DictReader(open(f)) if r["file"].startswith("claims") and r["arrived_at"] <= six}); ok[d[:7]] += n == 20; files[d[:7]] += n
    print("\n4. The target: files here by 06:00"); [print(f"   {k}: files {files[k]} of {t * 20} = {100 * files[k] / t / 20:.1f}%   whole days {ok[k]} of {t} = {100 * ok[k] / t:.1f}%") for k, t in (("2026-10", 31), ("2026-11", 30))]
    print("\n5. From the bad file landing to the first alarm at 06:00"); F = score.saved("ep02", "ep03", "ep04", "ep05"); p = score.yaml.safe_load(open(score.PLAN)); rows = []
    for e in p["errors"]:
        first = next((f["day"] for f in sorted(F, key=lambda f: f["day"]) if any(i == e["id"] and y for i, _, y in score.score([f]))), None)
        if e["kind"] == "doubled": first = f"2026-11-{e['day']:02d}"
        if not first: print(f"   {e['id']:>2} {e['what']:<45} not found"); continue
        d = dt.date.fromisoformat(first); six = dt.datetime(d.year, d.month, d.day, 6, tzinfo=EAT) + dt.timedelta(days=1); start = dt.date(2026, 11, e["day"])
        arr = {r["file"]: r["arrived_at"] for r in csv.DictReader(open(f"{history.DATA}/landing/{start}/_arrivals.csv"))}; f = "payments.csv" if e["kind"] in ("empty_payments", "overpaid") else f"claims_{e.get('clinic', 'C01')}.csv"
        late = e["kind"] in ("clinic_silent", "late"); t0 = dt.datetime.fromisoformat(arr[f]).replace(tzinfo=EAT) if not late else six; mins = (six - t0).total_seconds() / 60; rows.append(mins); print(f"   {e['id']:>2} {e['what']:<45} {'due' if late else 'landed'} {t0:%H:%M}, first alarm {six:%d %b %H:%M}, {mins:.0f} minutes, first morning: {first == str(start)}")
    rows.sort(); print(f"   {len(rows)} mistakes: middle {rows[len(rows) // 2]:.0f} minutes, longest {rows[-1]:.0f}")
