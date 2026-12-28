"""Plants one mistake at a time in a clean November, builds every report, and sees which ones really changed.
Then asks the lineage map the same question. This is a test of the map, so it may look at the list of mistakes."""
import csv, glob, os, re, shutil, sys, tempfile, yaml
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [f"{ROOT}/pipeline", f"{ROOT}/scripts", HERE]
import load_plain, plant, ask
DATA = load_plain.DATA; P = yaml.safe_load(open(f"{ROOT}/planted_errors.yaml")); names = sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{HERE}/dbt/models/*.sql"))
def build(folder):
    con = load_plain.load(folder)[0]
    for n in ["stg_claims"] + [x for x in names if x != "stg_claims"]: con.execute(f"create table {n} as " + re.sub(r"\{\{ (?:ref|source)\((?:'warehouse', )?'(\w+)'\) \}\}", r"\1", open(f"{HERE}/dbt/models/{n}.sql").read()))
    return {n: con.execute(f"select * from {n} order by all").fetchall() for n in names if n != "stg_claims"}
def changed(folder):
    """what differs from the clean files: whole rows, or only some columns? In claims, or in payments?"""
    table, cols, rows = set(), set(), False
    for d in sorted(glob.glob(f"{DATA}/clean/2026-11-*")):
        a, b = d, f"{folder}/{os.path.basename(d)}"
        for f in sorted(set(os.listdir(a)) | set(os.listdir(b))):
            if f.startswith("_"): rows |= f == "_arrivals.csv" and open(f"{a}/{f}").read() != open(f"{b}/{f}").read(); continue
            if not (os.path.exists(f"{a}/{f}") and os.path.exists(f"{b}/{f}")): rows = True; table.add("claims"); continue
            if open(f"{a}/{f}").read() == open(f"{b}/{f}").read(): continue
            table.add("payments" if f.startswith("pay") else "claims"); x, y = (list(csv.DictReader(open(f"{z}/{f}"))) for z in (a, b))
            if len(x) != len(y): rows = True
            else: cols |= {k for p, q in zip(x, y) for k in p if p[k] != q.get(k)}
    return (table or {"claims"}).pop(), "rows" if rows or "claim_id" in cols else sorted(cols)
if __name__ == "__main__":
    evs = [e for e in ask.events() if e["job"]["name"] != "kilonzo_copies_by_hand"]; good = build(f"{DATA}/clean"); tot = {"table": [0, 0, 0], "column": [0, 0, 0]}
    print(f"   {'':>2} {'mistake':<42} {'wrong':<22} {'really changed':<66} {'table map':<26} column map")
    for e in P["errors"]:
        tmp = tempfile.mkdtemp(); [shutil.copytree(d, f"{tmp}/{os.path.basename(d)}") for d in glob.glob(f"{DATA}/clean/2026-11-*")]
        yaml.safe_dump({"month": P["month"], "errors": [e]}, open(f"{tmp}/plan.yaml", "w")); out, sys.stdout = sys.stdout, open(os.devnull, "w")
        try: plant.plant(tmp, f"{tmp}/plan.yaml")
        finally: sys.stdout = out
        bad = build(tmp); real = {n for n in good if good[n] != bad[n]}; t, c = changed(tmp); A = set(ask.reports(evs, t)); B = A if c == "rows" else {r for x in c for r in ask.reports(evs, t, x)}; row = []
        for k, S in (("table", A), ("column", B)): tot[k][0] += len(S & real); tot[k][1] += len(S - real); tot[k][2] += len(real - S); row.append(f"{len(S)} named, {len(S - real)} fine" + (f", MISSED {sorted(real - S)}" if real - S else ""))
        print(f"   {e['id']:>2} {e['what']:<42} {t + ': ' + (c if c == 'rows' else ','.join(c)):<22} {', '.join(sorted(real)) or '-':<66} {row[0]:<26} {row[1]}"); shutil.rmtree(tmp)
    for k, (a, b, m) in tot.items(): print(f"   {k} map: {a} right, {b} named but fine, {m} missed")
