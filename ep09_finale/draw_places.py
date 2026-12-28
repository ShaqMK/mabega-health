"""Draws the places for December's mistakes, once, with a fixed seed. Written before any check had seen December.   python draw_places.py > planted_december.yaml"""
import os, random, yaml
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); rnd = random.Random(20261228); used = set(); out = []
NEW = [("rows_from_another", 6, "Six rows of another clinic in the file", "The other clinic is six claims short"), ("amount_with_comma", None, "Amounts written 1,200 and not 1200", "The load stops"), ("last_row_lost", None, "The last row of a file is lost", "One member asks about a claim"),
       ("columns_swapped", None, "The quantity and amount columns change places", "Very cheap claims for many packs"), ("wrong_type", 5, "Dental visits written down as lab visits", "The dental budget looks too good"), ("quantity_ten", 3, "10 packs typed, and not 1", "A member has medicine for a year"),
       ("another_member", 4, "The claim is on another member's number", "A member sees a visit that wasn't theirs"), ("payments_twice", None, "A day's payments sent again, with new numbers", "The bank account is too low"), ("last_week_again", None, "Last week's claims again, with new dates and numbers", "A clinic's month is a bit high"),
       ("closed_too_early", None, "The clinic makes its file before closing time", "The evening's claims never come")]
def place(last=31, first=2):
    while True:
        d, c = rnd.randint(first, last), f"C{rnd.randint(1, 20):02d}"
        if d not in (25, 26) and (d, c) not in used and d not in {x for x, y in used if y == "all"}: used.add((d, c)); return d, c
old = yaml.safe_load(open(f"{R}/planted_errors.yaml"))["errors"]; runs = {}
for e in sorted(old, key=lambda e: e["kind"] != "doubled"):                      # the doubled day first, so that nothing else lands on it
    n = dict(id=e["id"], kind=e["kind"])
    if e["kind"] == "doubled": n["day"] = rnd.randint(2, 24); used.add((n["day"], "all"))
    elif e["kind"] in ("empty_payments", "overpaid"): n["day"] = rnd.randint(8, 31)
    elif e["kind"] in ("codes_swapped", "price_creep"): n["day"] = rnd.randint(14, 24); n["last_day"] = 31
    else: n["day"], n["clinic"] = place()
    if e["kind"] == "codes_swapped": a, b = rnd.sample([f"C{i:02d}" for i in range(1, 21) if f"C{i:02d}" not in {c for _, c in used}] or ["C19", "C20"], 2); n.update(clinic=a, other=b)
    if e["kind"] == "price_creep": n["clinic"] = "later"; n["percent"] = e["percent"]
    if "rows" in e: n["rows"] = e["rows"]
    n.update(what=e["what"].replace("3 November becomes 11 March", "Day and month change places"), notice=e["notice"]); out.append(n)
for i, (k, rows, what, notice) in enumerate(NEW, 21): d, c = place(first=9) if k != "payments_twice" else (rnd.randint(9, 24), None); out.append({**dict(id=i, kind=k, day=d), **({"clinic": c} if c else {}), **({"rows": rows} if rows else {}), **({"other": rnd.choice([f"C{j:02d}" for j in range(1, 21) if f"C{j:02d}" != c])} if k == "rows_from_another" else {}), "what": what, "notice": notice})
long = next(x for x in out if x["kind"] == "codes_swapped"); creep = next(x for x in out if x["kind"] == "price_creep"); busy = {(x["clinic"], x["day"]) for x in out if x.get("clinic") not in (None, "later")}
free = [c for c in (f"C{i:02d}" for i in range(1, 21)) if c not in (long["clinic"], long["other"]) and not any(c == a and d >= creep["day"] for a, d in busy)]; creep["clinic"] = rnd.choice(free)
print("# December's mistakes. 1 to 20: the same kinds as November, in places drawn by chance. 21 to 30: kinds no check was written for.\n# Written and saved before any check had seen December. Only plant.py and the scoreboard may read it.\nmonth: 2026-12\nerrors:")
for x in sorted(out, key=lambda x: x["id"]): print("  - " + yaml.safe_dump(x, default_flow_style=True, sort_keys=False, width=1000).strip())
