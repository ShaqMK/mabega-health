"""Makes every file Mabega Health receives: members, clinics, medicine prices, and one folder a day of claims and payments.

Everything is invented, with a fixed seed. Members are numbers only: no names, ID numbers, phone numbers or diagnoses.
    python scripts/generate.py                 # October (clean), and November clean and with the 20 planted errors

data/reference/            members.csv, clinics.csv, prices.csv
data/clean/<day>/          the files as they should be. Only the scoreboard may read November's
data/landing/<day>/        the files as they arrived. October is the same as clean; November has the planted errors
Each day has claims_<clinic>.csv for 20 clinics, payments.csv, _arrivals.csv (when each file landed)
and _clinic_totals.csv (each clinic's own count and total for the day, sent through its own login).
"""
import csv, datetime as dt, os, random, shutil, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.environ.get("MABEGA_DATA", os.path.join(HERE, "..", "data"))
CITIES = ["Nairobi"] * 8 + ["Mombasa"] * 4 + ["Kisumu"] * 3 + ["Nakuru"] * 3 + ["Eldoret"] * 2
CLINICS = [(f"C{i + 1:02d}", c) for i, c in enumerate(CITIES)]
SIZE = {c: s for (c, _), s in zip(CLINICS, [210, 180, 165, 150, 140, 130, 120, 110, 105, 100, 95, 90, 85, 80, 95, 60, 75, 70, 55, 50])}
WEEKDAY = [1.15, 1.05, 1.0, 1.0, 1.1, .75, .35]                        # Monday to Sunday
TYPES = {"consultation": (40, 800, 3500), "lab": (22, 500, 6000), "pharmacy": (28, 0, 0), "dental": (6, 1500, 15000), "optical": (4, 2000, 18000)}
CLAIM = ["claim_id", "member_no", "clinic_code", "visit_date", "visit_type", "medicine_code", "quantity", "amount_ksh"]
TOTALS = ["clinic_code", "claims", "amount_ksh", "arrived_at"]             # what each clinic says it sent, from its own system
PAY = ["payment_id", "claim_id", "paid_date", "amount_ksh"]

def write(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(rows)

def days(first, last):
    while first <= last:
        yield first; first += dt.timedelta(days=1)

def build(first=dt.date(2026, 10, 1), last=dt.date(2026, 11, 30), seed=20261227):
    r = random.Random(seed)
    members = [f"{n:07d}" for n in sorted(r.sample(range(1000, 99999), 20000))]
    prices = {f"MED-{i:03d}": r.randrange(5, 121) * 5 for i in range(1, 121)}          # KSh for one pack
    claims, pays, n = {}, defaultdict(list), 0
    for d in days(first, last):
        for c, _ in CLINICS:
            rows = []
            for _ in range(max(5, round(r.gauss(SIZE[c] * WEEKDAY[d.weekday()], SIZE[c] * .07)))):
                n += 1; k = r.choices(list(TYPES), [v[0] for v in TYPES.values()])[0]; med = q = ""
                if k == "pharmacy": med = r.choice(list(prices)); q = r.choice([1, 1, 1, 2, 2, 3, 4, 6]); amt = prices[med] * q
                else: _, lo, hi = TYPES[k]; amt = round(r.triangular(lo, hi, lo + (hi - lo) * .3) / 50) * 50
                rows.append(dict(claim_id=f"CL{n:07d}", member_no=r.choice(members), clinic_code=c, visit_date=d.isoformat(), visit_type=k, medicine_code=med, quantity=q, amount_ksh=amt))
                if r.random() > .03:                                                    # 3 in 100 are refused; the rest are paid 3 to 9 days later
                    pays[d + dt.timedelta(days=r.randint(3, 9))].append(dict(claim_id=rows[-1]["claim_id"], amount_ksh=amt))
            claims[d, c] = rows
    p, payments = 0, {}
    for d in days(first, last):
        payments[d] = []
        for x in pays[d]: p += 1; payments[d].append(dict(payment_id=f"PY{p:07d}", paid_date=d.isoformat(), **x))
    arrive = {(d, f): f"{d + dt.timedelta(days=1)} 0{r.randint(3, 5)}:{r.randint(0, 59):02d}" for d in days(first, last) for f in [c for c, _ in CLINICS] + ["payments"]}
    return members, prices, claims, payments, arrive

def save_day(root, d, claims, payments, arrive):
    folder = os.path.join(root, d.isoformat()); files = []
    for c, _ in CLINICS:
        if (d, c) in claims:
            write(f"{folder}/claims_{c}.csv", CLAIM, claims[d, c]); files.append(dict(file=f"claims_{c}.csv", arrived_at=arrive[d, c]))
    write(f"{folder}/payments.csv", PAY, payments[d]); files.append(dict(file="payments.csv", arrived_at=arrive[d, "payments"]))
    write(f"{folder}/_arrivals.csv", ["file", "arrived_at"], files)
    write(f"{folder}/_clinic_totals.csv", TOTALS, [dict(clinic_code=c, claims=len(claims[d, c]), amount_ksh=sum(x["amount_ksh"] for x in claims[d, c]), arrived_at=arrive[d, c]) for c, _ in CLINICS if (d, c) in claims])

if __name__ == "__main__":
    import plant
    shutil.rmtree(DATA, ignore_errors=True)
    members, prices, claims, payments, arrive = build()
    write(f"{DATA}/reference/members.csv", ["member_no"], [dict(member_no=m) for m in members])
    write(f"{DATA}/reference/clinics.csv", ["clinic_code", "city"], [dict(clinic_code=c, city=t) for c, t in CLINICS])
    write(f"{DATA}/reference/prices.csv", ["medicine_code", "price_ksh"], [dict(medicine_code=m, price_ksh=p) for m, p in prices.items()])
    for d in sorted(payments):
        save_day(f"{DATA}/clean", d, claims, payments, arrive); save_day(f"{DATA}/landing", d, claims, payments, arrive)
    plant.plant(f"{DATA}/landing", os.path.join(HERE, "..", "planted_errors.yaml"))
    for m in (10, 11):
        rows = [x for (d, c), v in claims.items() if d.month == m for x in v]
        print(f"2026-{m}: {len(rows):,} claims, KSh {sum(x['amount_ksh'] for x in rows):,}, {sum(len(v) for d, v in payments.items() if d.month == m):,} payments")
