"""Plants the errors listed in planted_errors.yaml into data/landing. Each kind of error is one small function."""
import csv, datetime as dt, os, random, yaml

def read(p):
    with open(p, newline="") as f: r = csv.DictReader(f); rows = list(r); return r.fieldnames, rows
def write(p, cols, rows):
    with open(p, "w", newline="") as f: w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)

class Day:
    def __init__(s, root, y, m, e, rnd): s.root, s.y, s.m, s.e, s.rnd = root, y, m, e, rnd
    def path(s, name, day=None): return f"{s.root}/{dt.date(s.y, s.m, day or s.e['day'])}/{name}"
    def claims(s, clinic=None, day=None): return s.path(f"claims_{clinic or s.e['clinic']}.csv", day)
    def edit(s, p, fn):                                                      # change every row, or a few chosen at random
        cols, rows = read(p); pick = s.rnd.sample(rows, s.e["rows"]) if "rows" in s.e else rows
        for r in pick: fn(r)
        write(p, cols, rows); return len(pick)
    def arrival(s, file, fn):
        p = s.path("_arrivals.csv"); cols, rows = read(p); write(p, cols, fn(rows))

def mul(k): return lambda r: r.update(amount_ksh=round(int(r["amount_ksh"]) * k))
def mul5(k): return lambda r: r.update(amount_ksh=round(int(r["amount_ksh"]) * k / 5) * 5)      # prices end in 0 or 5
def empty_payments(d): c, r = read(d.path("payments.csv")); write(d.path("payments.csv"), c, []); return len(r)
def yesterday_again(d): c, r = read(d.claims(day=d.e["day"] - 1)); write(d.claims(), c, r); return len(r)
def sent_twice(d, new=False):
    c, r = read(d.claims()); name = f"claims_{d.e['clinic']}_2.csv"
    if new:
        for i, x in enumerate(r): x["claim_id"] = f"CL{9000000 + i}"
    write(d.path(name), c, r); d.arrival(name, lambda a: a + [dict(file=name, arrived_at=a[-1]["arrived_at"])]); return len(r)
def sent_twice_new_ids(d): return sent_twice(d, True)
def clinic_silent(d):
    n = len(read(d.claims())[1]); os.remove(d.claims()); d.arrival("", lambda a: [x for x in a if x["file"] != f"claims_{d.e['clinic']}.csv"]); return n
def cut_off(d): c, r = read(d.claims()); write(d.claims(), c, r[:len(r) // 2]); return len(r) - len(r) // 2
def late(d):
    def f(a):
        for x in a:
            if x["file"] == f"claims_{d.e['clinic']}.csv": t = dt.datetime.fromisoformat(x["arrived_at"]) + dt.timedelta(hours=5); x["arrived_at"] = t.strftime("%Y-%m-%d %H:%M")
        return a
    d.arrival("", f); return len(read(d.claims())[1])
def column_renamed(d): c, r = read(d.claims()); write(d.claims(), ["amount" if x == "amount_ksh" else x for x in c], [{("amount" if k == "amount_ksh" else k): v for k, v in x.items()} for x in r]); return len(r)
def day_month_swapped(d): return d.edit(d.claims(), lambda r: r.update(visit_date="-".join([r["visit_date"][:4], r["visit_date"][8:], r["visit_date"][5:7]][i] for i in (0, 1, 2))))
def zeros_lost(d): return d.edit(d.claims(), lambda r: r.update(member_no=r["member_no"].lstrip("0")))
def cents(d):
    c, r = read(d.claims()); hit = [x for x in r if x["visit_type"] == "pharmacy"]
    for x in hit: x["amount_ksh"] = int(x["amount_ksh"]) * 100
    write(d.claims(), c, r); return len(hit)
def doubled(d): f = os.path.dirname(d.path("x")); return sum(d.edit(f"{f}/{n}", mul(2)) for n in sorted(os.listdir(f)) if n.startswith("claims_"))
def negative(d): return d.edit(d.claims(), mul(-1))
def missing_amount(d): return d.edit(d.claims(), lambda r: r.update(amount_ksh=""))
def new_visit_type(d): return d.edit(d.claims(), lambda r: r.update(visit_type="tele-visit"))
def unknown_member(d): return d.edit(d.claims(), lambda r: r.update(member_no=str(d.rnd.randint(5000000, 9999999))))
def codes_swapped(d):                                                     # each clinic's system carries the other's code, so the file name agrees with it
    a, b = d.e["clinic"], d.e["other"]; n = 0
    for k in range(d.e["day"], d.e["last_day"] + 1):
        c, ra = read(d.claims(a, k)); _, rb = read(d.claims(b, k)); n += len(ra) + len(rb)
        for r in ra: r["clinic_code"] = b
        for r in rb: r["clinic_code"] = a
        write(d.claims(b, k), c, ra); write(d.claims(a, k), c, rb)
    return n
def overpaid(d): return d.edit(d.path("payments.csv"), lambda r: r.update(amount_ksh=int(r["amount_ksh"]) * 3))
def price_creep(d): return sum(d.edit(d.claims(day=k), mul5((1 + d.e["percent"] / 100) ** (i + 1))) for i, k in enumerate(range(d.e["day"], d.e["last_day"] + 1)))
def typo(d):
    c, r = read(d.claims()); ok = [x for x in r if x["visit_type"] == "lab" and x["amount_ksh"][:2] in ("23", "34", "45")]        # still a believable lab price
    x = ok[0]; s = x["amount_ksh"]; x["amount_ksh"] = s[1] + s[0] + s[2:]; write(d.claims(), c, r); diff = int(x["amount_ksh"]) - int(s)
    p = d.path("_clinic_totals.csv"); c, t = read(p); [y.update(amount_ksh=int(y["amount_ksh"]) + diff) for y in t if y["clinic_code"] == d.e["clinic"]]; write(p, c, t)      # typed wrong at the clinic, so its own total is wrong too
    print(f"   (error 20: {s} typed as {x['amount_ksh']})"); return 1

def clinic_totals(d):
    """The clinics' own totals. A mistake made inside a clinic is in its totals too. A mistake made while sending isn't."""
    k = d.e["kind"]
    def change(day, fn):
        p = d.path("_clinic_totals.csv", day); c, r = read(p); r = [y for y in (fn(x) if x["clinic_code"] == d.e["clinic"] else x for x in r) if y]; write(p, c, r)
    if k == "clinic_silent": change(None, lambda x: None)
    if k == "late": change(None, lambda x: {**x, "arrived_at": next(a["arrived_at"] for a in read(d.path("_arrivals.csv"))[1] if a["file"] == f"claims_{d.e['clinic']}.csv")})
    if k == "price_creep":                                                       # runs before any other change to this clinic's files
        for i, day in enumerate(range(d.e["day"], d.e["last_day"] + 1)):
            f = (1 + d.e["percent"] / 100) ** (i + 1); t = sum(round(int(x["amount_ksh"]) * f / 5) * 5 for x in read(d.claims(day=day))[1]); change(day, lambda x, t=t: {**x, "amount_ksh": t})

def plant(root, plan):
    p = yaml.safe_load(open(plan)); y, m = map(int, str(p["month"]).split("-")); rnd = random.Random(42)
    for e in p["errors"]: clinic_totals(Day(root, y, m, e, rnd)) if e["kind"] == "price_creep" else None
    for e in sorted(p["errors"], key=lambda e: e["kind"] == "price_creep"):       # the slow creep goes last, on top of the doubled day
        n = globals()[e["kind"]](Day(root, y, m, e, rnd)); print(f"planted {e['id']:>2}  {e['what']:<45} {n:>5} rows")
        if e["kind"] in ("clinic_silent", "late"): clinic_totals(Day(root, y, m, e, rnd))
