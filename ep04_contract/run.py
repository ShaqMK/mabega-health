"""Episode 4: the contract, on every claims file, and on changes to itself.   python ep04_contract/run.py   (several minutes)
   python ep04_contract/run.py --quick   the changes and one file only"""
import csv, glob, logging, os, re, subprocess, sys, tempfile, time, warnings
from collections import Counter
warnings.filterwarnings("ignore"); logging.disable(logging.CRITICAL)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [f"{ROOT}/pipeline", f"{ROOT}/scoreboard"]
import load_plain, score
from datacontract.data_contract import DataContract
DATA = os.path.abspath(load_plain.DATA); C = f"{HERE}/claims.v1.yaml"; BIN = os.path.join(os.path.dirname(sys.executable), "datacontract")

def check(path):
    """-> [(field, what failed)], how many checks ran"""
    os.environ["CLAIMS_FILE"] = path; r = DataContract(data_contract_file=C, server="arrived").test()
    return [(c.field or "", c.name) for c in r.checks if str(getattr(c.result, "value", c.result)) not in ("passed", "info")], len(r.checks)

def month(folder, m):
    found, n, why = [], 0, {}
    for day in sorted(glob.glob(f"{folder}/{m}-*")):
        for a in csv.DictReader(open(f"{day}/_arrivals.csv")):
            if not a["file"].startswith("claims"): continue
            bad, _ = check(f"{day}/{a['file']}"); n += 1
            if bad: key = (os.path.basename(day), a["file"]); why[key] = [f for f, _ in bad]; found.append(dict(day=key[0], file=key[1], by="contract: " + ", ".join(dict.fromkeys(f for f, _ in bad))))
    return found, n, why

CHANGES = [("remove a column (amount_ksh becomes amount)", "name: amount_ksh", "name: amount"), ("remove quantity", "      - {name: quantity, logicalType: integer, physicalType: integer}\n", ""),
           ("amount becomes optional", "physicalType: bigint, required: true", "physicalType: bigint, required: false"), ("allow a new visit type", "{value: optical}]", "{value: optical}, {value: tele-visit}]"),
           ("stop allowing optical", ", {value: optical}]", "]"), ("add an optional column", "      - {name: quantity,", "      - {name: ward, logicalType: string, physicalType: varchar}\n      - {name: quantity,"),
           ("delivery at 10:00, not 06:00", '"06:00"', '"10:00"'), ("description: cents, not shillings", "description: Whole Kenyan shillings", "description: Kenyan cents")]
if __name__ == "__main__":
    print("1. What the check says about each change to the contract"); base = open(C).read(); tmp = tempfile.mkdtemp()
    for what, a, b in CHANGES:
        assert a in base; v2 = f"{tmp}/v2.yaml"; open(v2, "w").write(base.replace(a, b)); r = subprocess.run([BIN, "breaking", C, v2], capture_output=True, text=True, env={**os.environ, "COLUMNS": "200", "NO_COLOR": "1"})
        print(f"   {'STOPPED' if r.returncode else 'allowed':<8} exit {r.returncode}  {what}")
    print("\n2. One file: C13, 23 November"); t = time.time(); bad, n = check(f"{DATA}/landing/2026-11-23/claims_C13.csv"); print(f"   {n} checks, {len(bad)} failed: {bad}")
    names = [c.name for c in DataContract(data_contract_file=C, server="arrived").test().checks]; print("   is any of them about delivery time?", any(re.search("latency|06:00|sla|fresh", x, re.I) for x in names))
    print("\n3. One agreement, other tools"); import yaml; r = subprocess.run([BIN, "export", "dbt-models", C], capture_output=True, text=True); tests = [t if isinstance(t, str) else list(t)[0] for c in yaml.safe_load(r.stdout)["models"][0]["columns"] for t in c.get("data_tests", [])]
    print(f"   dbt tests written from the contract: {len(tests)}", dict(Counter(tests)))
    if "--quick" in sys.argv: sys.exit()
    print("\n4. Every claims file in November"); t = time.time(); found, n, why = month(f"{DATA}/landing", "2026-11"); sec = time.time() - t; print(f"   {n} files in {sec:.0f} s ({sec / n:.2f} s each), {len(found)} fail")
    for k, v in why.items(): print("     ", *k, dict(Counter(v)))
    score.save("ep04", found); before = score.saved("ep02", "ep03"); s0 = {i for i, _, y in score.score(before) if y}; alone = [i for i, _, y in score.score(found) if y]
    print(f"   found by the contract alone: {len(alone)} of 20 {alone}\n   with Episodes 0 to 3:"); score.show(score.score(before + found), s0); print("   November files flagged but fine:", score.false_alarms(found))
    print("\n5. October, which is clean"); found, n, _ = month(f"{DATA}/clean", "2026-10"); print(f"   {n} files, {len(found)} false alarms")
