"""Two months of real arrival times, in Prometheus's own format, one line every 5 minutes.   python history.py > history.om   then: promtool tsdb create-blocks-from openmetrics history.om <data folder>"""
import csv, datetime as dt, glob, os, sys
DATA = os.environ.get("MABEGA_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")); EAT = dt.timezone(dt.timedelta(hours=3))
def arrivals():
    """{clinic: [when each of its files landed]}"""
    out = {}
    for f in sorted(glob.glob(f"{DATA}/landing/*/_arrivals.csv")):
        for r in csv.DictReader(open(f)):
            if r["file"].startswith("claims"): out.setdefault(r["file"][7:10], set()).add(int(dt.datetime.fromisoformat(r["arrived_at"]).replace(tzinfo=EAT).timestamp()))
    return {c: sorted(v) for c, v in out.items()}
if __name__ == "__main__":
    first, last = (int(dt.datetime(2026, *x, tzinfo=EAT).timestamp()) for x in ((10, 2, 6), (12, 1, 9))); print("# TYPE history_file_landed_seconds gauge\n# UNIT history_file_landed_seconds seconds")
    for c, v in sorted(arrivals().items()):
        i = 0
        for t in range(first, last + 1, 300):
            while i + 1 < len(v) and v[i + 1] <= t: i += 1
            print(f'history_file_landed_seconds{{clinic="{c}"}} {v[i]} {t}')
    print("# EOF")
