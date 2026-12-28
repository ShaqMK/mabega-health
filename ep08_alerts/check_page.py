"""Asks Grafana for every panel on Kilonzo's page, the way his browser does.   python check_page.py"""
import json, os, sys, time, urllib.error, urllib.request as ur
G = os.environ["GRAFANA"]; o = ur.build_opener(ur.ProxyHandler({})); bad = 0
def call(p, b=None):
    try: return json.load(o.open(ur.Request(G + p, None if b is None else json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=30))
    except urllib.error.HTTPError as e: raise RuntimeError(f"{p}: HTTP {e.code} {e.read()[:300]}")
for i in range(60):
    try: h = call("/api/health"); break
    except Exception as e: h = e; time.sleep(3)
print("   Grafana:", h); d = call("/api/dashboards/uid/health"); D = d["dashboard"]; print("   page:", D["title"], "| can a visitor edit it?", d["meta"].get("canSave")); t = [str(int(__import__("datetime").datetime.fromisoformat(D["time"][k].replace("Z", "+00:00")).timestamp() * 1000)) for k in ("from", "to")]
for p in D["panels"]:
    if p["type"] == "text": print(f"   {p['title']}: (text)"); continue
    try:
        r = call("/api/ds/query", {"from": t[0], "to": t[1], "queries": [{**p["targets"][0], "intervalMs": 3600000, "maxDataPoints": 720}]})["results"]["A"]
        if r.get("error"): raise RuntimeError(r["error"])
        F = r["frames"]; rows = [[f["data"]["values"][k][-1] if f["data"]["values"] and f["data"]["values"][k] else None for k in range(1, len(f["data"]["values"]))] + [x.get("labels", {}) for x in f["schema"]["fields"] if x.get("labels", {}).get("clinic")] for f in F]
        if p["type"] == "table": rows = [list(z) for f in F for z in zip(*f["data"]["values"][1:])]
        print(f"   {p['title']}: {str(rows)[:400]}")
        if not rows: raise RuntimeError("no data")
    except Exception as e: bad += 1; print(f"   {p['title']}: FAILED {e}")
sys.exit(bool(bad))
