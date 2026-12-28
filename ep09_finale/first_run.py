"""The frozen checks, on a month they've never seen. Nothing is repaired: if a check falls over, we write that down.   python ep09_finale/first_run.py"""
import hashlib, importlib.util, json, os, sys, time; import freeze
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{R}/{p}" for p in ("ep03_door", "ep04_contract", "ep05_compare", "pipeline", "scoreboard", "ep09_finale")]
if __name__ == "__main__": import load_before; sys.modules["load_plain"] = load_before          # the loader as it was on the 14th. pipeline/load_plain.py has the repair
def module(n, p): s = importlib.util.spec_from_file_location(n, f"{R}/{p}"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
ep02, ep04 = module("ep02", "ep02_tests/run.py"), module("ep04", "ep04_contract/run.py"); import compare, door, load_plain, score
L, M = f"{load_plain.DATA}/landing", "2026-12"; OUT = f"{load_plain.DATA}/findings/december_first.json"
def tests():
    db, stopped = ep02.fresh("dec", "landing", M); ep02.dbt(db, "build", severity="warn", first_day=f"{M}-01", last_day=f"{M}-31"); return [dict(day=d, file=f, by="the load stopping") for d, f, _ in stopped] + ep02.findings(db)
CHECKS = {"the door (GX)": lambda: door.check(L, M)[2], "the contract": lambda: ep04.month(L, M)[0], "the load and dbt tests": tests, "clinic totals": lambda: compare.by_clinic(compare.arrived(L, M), compare.said(L, M))}
if __name__ == "__main__":
    old, new = json.load(open(f"{R}/ep09_finale/frozen.json")), freeze.now(); new["pipeline/load_plain.py"] = hashlib.sha256(open(load_before.__file__, "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    print(f"the freeze: {len(new)} files, the same as before December: {old == new}", flush=True); res = {}
    for n, f in CHECKS.items():
        t = time.time()
        try: res[n] = f(); print(f"   {n:<24} {len(res[n]):>3} findings, {time.time() - t:.0f} s", flush=True)
        except Exception as e: res[n] = None; print(f"   {n:<24} FELL OVER after {time.time() - t:.0f} s: {type(e).__name__}: {str(e).splitlines()[0][:170]}", flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(res, open(OUT, "w"))
