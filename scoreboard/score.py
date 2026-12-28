"""The season's scoreboard: how many of the 20 planted errors did something find by itself, and how many alarms were false?

This is the only place, besides scripts/plant.py, that may read planted_errors.yaml or November's clean files.
A finding names a day and a file, such as ("2026-11-13", "claims_C07.csv"), and what found it.
  - An error counts as found when a finding names one of its files. The doubled day needs at least half of the 20 clinics.
  - A finding on a file that is exactly as it should be is a false alarm.
"""
import csv, datetime as dt, json, os, yaml
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); PLAN = os.path.join(ROOT, "planted_errors.yaml")
DATA = os.environ.get("MABEGA_DATA", os.path.join(ROOT, "data"))

def score(findings, plan=PLAN):
    p = yaml.safe_load(open(plan)); month = p["month"]; out = []; whole = {f"{month}-{e['day']:02d}" for e in p["errors"] if e["kind"] == "doubled"}
    for e in p["errors"]:
        days = {f"{month}-{d:02d}" for d in range(e["day"], e.get("last_day", e["day"]) + 1)}
        if e["kind"] == "codes_swapped": days -= whole                                 # on the doubled day, every clinic is flagged anyway
        clinics = {e.get("clinic"), e.get("other")} - {None}; pay = e["kind"] in ("empty_payments", "overpaid", "payments_twice")
        hits = [f for f in findings if f["day"] in days and (f["file"].startswith("payments") if pay else f["file"].startswith("claims") and (not clinics or f["file"][7:10] in clinics))]
        if e["kind"] == "doubled" and len({f["file"][7:10] for f in hits}) < 10: hits = []
        out.append((e["id"], e["what"], hits[0]["by"] if hits else None))
    return out

def false_alarms(findings):
    """Flagged although everything that clinic sent for that day is as it should be, and came on time. One file counts once."""
    def files(root, d, stem): return {f: open(os.path.join(root, d, f), "rb").read() for f in sorted(os.listdir(os.path.join(root, d))) if f.startswith(stem)} if os.path.isdir(os.path.join(root, d)) else {}
    def late(d, stem): return any(r["file"].startswith(stem) and r["arrived_at"] > f"{dt.date.fromisoformat(d) + dt.timedelta(days=1)} 06:00" for r in csv.DictReader(open(f"{DATA}/landing/{d}/_arrivals.csv")))
    bad = []
    for d, f in sorted({(x["day"], x["file"]) for x in findings}):
        stem = f.split(".")[0][:10]
        if files(f"{DATA}/landing", d, stem) == files(f"{DATA}/clean", d, stem) and not late(d, stem): bad.append((d, f))
    return bad

def save(name, findings):
    """Each episode keeps its findings, so that the next one can add to them."""
    os.makedirs(f"{DATA}/findings", exist_ok=True); json.dump(findings, open(f"{DATA}/findings/{name}.json", "w"))
def saved(*names):
    missing = [n for n in names if not os.path.exists(f"{DATA}/findings/{n}.json")]
    if missing: raise SystemExit("Run these first: " + ", ".join(missing))
    return [x for n in names for x in json.load(open(f"{DATA}/findings/{n}.json"))]

def show(result, before=()):
    for i, what, by in result: print(f"  {i:>2}  {what:<45} {('found by ' + by if by else '-')}{'   (new)' if by and before and i not in before else ''}")
    print(f"  SCORE: {sum(1 for r in result if r[2])} of {len(result)}")
