"""Fingerprints of every file that decides what's right or wrong.   python freeze.py write | python freeze.py check"""
import glob, hashlib, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
def now():
    f = [x for p in ("ep02_tests/run.py", "ep02_tests/dbt/**/*.sql", "ep02_tests/dbt/**/*.yml", "ep03_door/rules.py", "ep03_door/door.py", "ep04_contract/claims.v1.yaml", "ep04_contract/run.py", "ep05_compare/compare.py", "pipeline/load_plain.py") for x in glob.glob(f"{R}/{p}", recursive=True) if "/target/" not in x]
    return {os.path.relpath(x, R).replace(os.sep, "/"): hashlib.sha256(open(x, "rb").read().replace(b"\r\n", b"\n")).hexdigest() for x in sorted(f)}
if __name__ == "__main__":
    F = f"{H}/frozen.json"
    if sys.argv[1] == "write": json.dump(now(), open(F, "w"), indent=1); print(f"   {len(now())} files fingerprinted")
    else: old, new = json.load(open(F)), now(); bad = [k for k in old | new if old.get(k) != new.get(k)]; print(f"   {len(new)} files, {len(bad)} changed since the freeze", bad); sys.exit(bool(bad))
