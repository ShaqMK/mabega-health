"""An alarm without an owner, a level, something to do and a runbook isn't allowed in.   python check_rules.py [rules.yml]"""
import os, sys, yaml
H = os.path.dirname(os.path.abspath(__file__)); bad = 0; R = [r for g in yaml.safe_load(open(sys.argv[1] if len(sys.argv) > 1 else f"{H}/rules.yml"))["groups"] for r in g["rules"]]
for r in R:
    l, a = r.get("labels", {}), r.get("annotations", {}); no = [k for k in ("owner", "level") if k not in l] + [k for k in ("what", "reports", "do", "by", "runbook") if not a.get(k)]
    if l.get("level") not in ("phone", "email", "page"): no.append("a level we know")
    if a.get("runbook") and not os.path.exists(f"{H}/runbooks/{os.path.basename(a['runbook'])}"): no.append("the runbook's page")
    print(f"   {r['alert']:<24}", "ok" if not no else f"MISSING: {', '.join(no)}"); bad += bool(no)
print(f"   {len(R)} rules, {bad} not allowed in"); sys.exit(bool(bad))
