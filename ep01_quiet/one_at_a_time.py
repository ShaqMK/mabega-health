"""Episode 1: what does each mistake do to the report, all by itself?   python ep01_quiet/one_at_a_time.py   (about a minute)

Takes a clean November, plants one mistake, runs the plain pipeline, and compares the report with the truth. Then the next one.
"""
import glob, os, shutil, sys, tempfile, yaml
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{ROOT}/pipeline", f"{ROOT}/scripts"]
import load_plain, plant
DATA = load_plain.DATA; NOV = "visit_date between '2026-11-01' and '2026-11-30'"
P = yaml.safe_load(open(f"{ROOT}/planted_errors.yaml"))
def report(con):
    n, t = con.execute(f"select count(*), coalesce(sum(amount_ksh), 0) from claims where {NOV}").fetchone()
    return n, t, dict(con.execute(f"select clinic_code, sum(amount_ksh) from claims where {NOV} group by 1").fetchall()), con.execute("select sum(amount_ksh) from payments").fetchone()[0], \
        con.execute(f"select sum(c.amount_ksh) from claims c join members m using (member_no) where {NOV}").fetchone()[0]
base = report(load_plain.load(f"{DATA}/clean")[0]); print(f"November, clean: {base[0]:,} claims, KSh {base[1]:,}\n"); up = down = big = zero = 0
print(f"{'':>3} {'mistake':<45} {'claims':>7} {'total, KSh':>12} {'%':>7}  {'clinics wrong':>13} {'payments, KSh':>14} {'joined to members':>18}  stops?")
for e in P["errors"]:
    tmp = tempfile.mkdtemp()
    for d in glob.glob(f"{DATA}/clean/2026-11-*"): shutil.copytree(d, f"{tmp}/{os.path.basename(d)}")
    plan = f"{tmp}/plan.yaml"; yaml.safe_dump({"month": P["month"], "errors": [e]}, open(plan, "w"))
    out, sys.stdout = sys.stdout, open(os.devnull, "w")
    try: plant.plant(tmp, plan)
    finally: sys.stdout = out
    con, stopped, late = load_plain.load(tmp); r = report(con); diff = r[1] - base[1]; pct = 100 * diff / base[1]
    wrong = sum(1 for c in base[2] if r[2].get(c) != base[2][c]); up += max(diff, 0); down += min(diff, 0); big += abs(pct) > 1; zero += diff == 0
    print(f"{e['id']:>3} {e['what']:<45} {r[0] - base[0]:>+7,} {diff:>+12,} {pct:>+6.2f}%  {wrong:>13} {r[3] - base[3]:>+14,} {r[4] - base[4]:>+18,}  {'STOPS' if stopped else ''}"); shutil.rmtree(tmp)
print(f"\nmove the total by more than 1%: {big} of 20. Don't move it at all: {zero} of 20. Pushes up {up:+,}, pushes down {down:+,}")
