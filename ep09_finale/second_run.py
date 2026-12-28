"""After the one repair (a file nobody can read stays out, and the others go on), the two checks that fell over run again. The rules are still frozen.   python ep09_finale/second_run.py"""
import collections, glob, json, os, sys; import first_run as f1
from first_run import CHECKS, L, M, R, compare, ep02, load_plain, score
PLAN = f"{R}/ep09_finale/planted_december.yaml"; D = f"{load_plain.DATA}/findings"
if __name__ == "__main__":
    first = json.load(open(f"{D}/december_first.json")); res = {k: v if v is not None else CHECKS[k]() for k, v in first.items()}; json.dump(res, open(f"{D}/december.json", "w")); one = lambda F: {i: by for i, _, by in score.score(F, PLAN) if by}
    a = one([x for v in first.values() if v for x in v]); F = [x for v in res.values() for x in v]; b = one(F); each = {k: sorted(one(v)) for k, v in res.items()}; what = {i: w for i, w, _ in score.score([], PLAN)}
    print("first run, half of the checks down:", len([i for i in a if i <= 20]), "of 20 known kinds,", len([i for i in a if i > 20]), "of 10 new ones"); print("after the repair:                   ", len([i for i in b if i <= 20]), "of 20 known kinds,", len([i for i in b if i > 20]), "of 10 new ones\n")
    for i in range(1, 31): print(f"   {i:>2} {what[i]:<54} {', '.join(k for k in each if i in each[k]) or '-- NOT FOUND --'}")
    print("\n   findings:", len(F), {k: len(v) for k, v in res.items()}); [print("   found by one check only:", k, [i for i in v if sum(i in e for e in each.values()) == 1]) for k, v in each.items()]
    bad = score.false_alarms(F); print("   false alarms:", len(bad), bad); print("   the 14th:", [x["by"] for x in F if x["day"] == f"{M}-14"])
