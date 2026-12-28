"""Makes December 2026: clean files, then the files as they arrived, with the mistakes in planted_december.yaml. October and November stay as they are.
December has what a real one has: quiet public holidays (12, 25 and 26), and five small clinics closed on Christmas Day.   python ep09_finale/december.py"""
import datetime as dt, glob, os, random, shutil, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{H}/../scripts"); import generate as g, plant
PLAN = f"{H}/planted_december.yaml"; HOLIDAYS = {12, 25, 26}; CLOSED = ["C16", "C17", "C18", "C19", "C20"]

# The ten new kinds. A mistake made inside a clinic is in the clinic's own total too. A mistake made while sending isn't
def total(d, rows=0, shillings=0, clinic=None):
    p = d.path("_clinic_totals.csv"); c, t = plant.read(p); [x.update(claims=int(x["claims"]) + rows, amount_ksh=int(x["amount_ksh"]) + shillings) for x in t if x["clinic_code"] == (clinic or d.e["clinic"])]; plant.write(p, c, t)
def rows_from_another(d): c, a = plant.read(d.claims()); _, b = plant.read(d.claims(d.e["other"])); n = d.e["rows"]; plant.write(d.claims(), c, a + b[-n:]); plant.write(d.claims(d.e["other"]), c, b[:-n]); return n
def amount_with_comma(d): return d.edit(d.claims(), lambda r: r.update(amount_ksh=f"{int(r['amount_ksh']):,}"))
def last_row_lost(d): c, r = plant.read(d.claims()); plant.write(d.claims(), c, r[:-1]); return 1
def columns_swapped(d): return d.edit(d.claims(), lambda r: r.update(quantity=r["amount_ksh"], amount_ksh=r["quantity"]))
def few(d, ok): c, r = plant.read(d.claims()); hit = d.rnd.sample([x for x in r if ok(x)], d.e["rows"]); return c, r, hit
def wrong_type(d): c, r, hit = few(d, lambda x: x["visit_type"] == "dental"); [x.update(visit_type="lab") for x in hit]; plant.write(d.claims(), c, r); return len(hit)
def quantity_ten(d):
    c, r, hit = few(d, lambda x: x["quantity"] == "1"); more = sum(int(x["amount_ksh"]) * 9 for x in hit); [x.update(quantity=10, amount_ksh=int(x["amount_ksh"]) * 10) for x in hit]; plant.write(d.claims(), c, r); total(d, 0, more); return len(hit)
def another_member(d): m = [x["member_no"] for x in plant.read(f"{g.DATA}/reference/members.csv")[1]]; return d.edit(d.claims(), lambda r: r.update(member_no=d.rnd.choice(m)))
def payments_twice(d): c, a = plant.read(d.path("payments.csv", d.e["day"] - 1)); _, b = plant.read(d.path("payments.csv")); day = str(dt.date(d.y, d.m, d.e["day"])); plant.write(d.path("payments.csv"), c, b + [dict(x, payment_id=f"PY{9000000 + i}", paid_date=day) for i, x in enumerate(a)]); return len(a)
def last_week_again(d):
    c, a = plant.read(d.claims(day=d.e["day"] - 7)); _, b = plant.read(d.claims()); day = str(dt.date(d.y, d.m, d.e["day"])); plant.write(d.claims(), c, b + [dict(x, claim_id=f"CL{9100000 + i}", visit_date=day) for i, x in enumerate(a)]); total(d, len(a), sum(int(x["amount_ksh"]) for x in a)); return len(a)
def closed_too_early(d): c, r = plant.read(d.claims()); k = len(r) * 8 // 10; plant.write(d.claims(), c, r[:k]); total(d, k - len(r), -sum(int(x["amount_ksh"]) for x in r[k:])); return len(r) - k

if __name__ == "__main__":
    [shutil.rmtree(x) for x in glob.glob(f"{g.DATA}/*/2026-12-*")]; [setattr(plant, f.__name__, f) for f in (rows_from_another, amount_with_comma, last_row_lost, columns_swapped, wrong_type, quantity_ten, another_member, payments_twice, last_week_again, closed_too_early)]
    _, prices, claims, payments, arrive = g.build(last=dt.date(2026, 12, 31)); r = random.Random(1225); gone = set()
    for (d, c), rows in claims.items():
        if d.month == 12 and d.day in HOLIDAYS: keep = [] if d.day == 25 and c in CLOSED else sorted(r.sample(range(len(rows)), max(5, round(len(rows) * .35)))); gone |= {x["claim_id"] for i, x in enumerate(rows) if i not in keep}; claims[d, c] = [rows[i] for i in keep]
    claims = {k: v for k, v in claims.items() if v}; n = 0; same = all(open(f"{g.DATA}/clean/2026-11-30/claims_{c}.csv").read().count("\n") - 1 == len(claims[dt.date(2026, 11, 30), c]) for c, _ in g.CLINICS)
    for d in sorted(payments):
        if d.month == 12: v = [x for x in payments[d] if x["claim_id"] not in gone]; [g.save_day(f"{g.DATA}/{k}", d, claims, {d: v}, arrive) for k in ("clean", "landing")]; n += len(v)
    rows = [x for (d, c), v in claims.items() if d.month == 12 for x in v]; print(f"2026-12: {len(rows):,} claims, KSh {sum(x['amount_ksh'] for x in rows):,}, {n:,} payments. November is the same as before: {same}")
    plant.plant(f"{g.DATA}/landing", PLAN)
