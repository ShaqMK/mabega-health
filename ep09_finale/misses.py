"""What would have caught the ones we missed, and what would it cost in false alarms? Three small new rules, tried on October, November and December.   python ep09_finale/misses.py"""
import csv, collections, datetime as dt, glob, json, os, sys; import first_run
from first_run import compare, load_plain, score
D = load_plain.DATA; rd = lambda f: list(csv.DictReader(open(f))); days = lambda r, m: sorted(os.path.basename(x) for x in glob.glob(f"{D}/{r}/{m}-*"))
def paid_twice(m):
    seen, out = set(), set()
    for mm in ("2026-10", "2026-11", "2026-12"):
        for d in days("landing", mm) if mm != "2026-10" else days("clean", mm):
            root = "clean" if mm == "2026-10" else "landing"
            for x in rd(f"{D}/{root}/{d}/payments.csv"):
                if x["claim_id"] in seen and mm == m: out.add((d, "payments.csv"))
                seen.add(x["claim_id"])
    return out
def many_packs(m, root="landing"):
    out = set()
    for f in glob.glob(f"{D}/{root}/{m}-*/claims_*.csv"):
        if any((x.get("quantity") or "0").replace(",", "").isdigit() and int((x.get("quantity") or "0").replace(",", "")) > 6 and x["visit_type"] == "pharmacy" for x in rd(f)): out.add((os.path.basename(os.path.dirname(f)), os.path.basename(f)))
    return out
def unusual(m):
    a = {}
    for mm in ("2026-10", "2026-11", "2026-12"): a.update(compare.arrived(f"{D}/{'clean' if mm == '2026-10' else 'landing'}", mm))
    out = set()
    for d in days("landing", m):
        for c in compare.CLINICS:
            u = compare.usual(a, d, c); n = a.get((d, c), (0, 0))[0]
            if u and abs(n - u) / u > .25 and abs(n - u) > 15: out.add((d, f"claims_{c}.csv"))
    return out
if __name__ == "__main__":
    P = f"{first_run.R}/ep09_finale/planted_december.yaml"
    for name, f, months in (("a claim is paid twice", paid_twice, ("2026-11", "2026-12")), ("more packs than October ever saw (6)", many_packs, ("2026-11", "2026-12")), ("rows unusual: over 25%, and over 15", unusual, ("2026-11", "2026-12"))):
        for m in months:
            F = [dict(day=d, file=x, by=name) for d, x in sorted(f(m))]; bad = score.false_alarms(F); hit = [i for i, _, by in score.score(F, P if m == "2026-12" else score.PLAN) if by]
            print(f"   {name:<40} {m}: flags {len(F):>3}, finds {hit}, false alarms {len(bad)} {dict(collections.Counter(d[-2:] for d, _ in bad)) if bad else ''}")
    F = json.load(open(f"{D}/findings/december.json")); why = collections.defaultdict(list); bad = set(score.false_alarms([x for v in F.values() for x in v]))
    print("\n   the false alarms of the frozen checks:"); [print("     ", x["day"], x["file"], "|", x["by"]) for v in F.values() for x in v if (x["day"], x["file"]) in bad]
