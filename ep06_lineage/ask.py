"""This feed is wrong. Which reports are affected?   python ask.py landing | python ask.py claims amount_ksh
It reads the lineage events back from Marquez, and follows the arrows."""
import json, os, sys, urllib.request as ur

def events():
    f = os.environ.get("EVENTS")
    if f: return [json.loads(l) for l in open(f)]
    o = ur.build_opener(ur.ProxyHandler({})); return json.load(o.open(os.environ["OPENLINEAGE_URL"] + "/api/v1/events/lineage?limit=1000", timeout=30))["events"]
short = lambda name: name.split("/")[-1].split(".")[-1]
key = lambda d: "staged claims" if d["name"].endswith("stage/claims") else short(d["name"])

def arrows(evs):
    """{table: tables made from it}, and the same for (table, column)"""
    tables, columns, jobs = {}, {}, {}
    for e in evs:                                          # one run sends its inputs and outputs in several events
        j = jobs.setdefault(e["run"]["runId"], ({}, {})); [j[0].update({key(d): d}) for d in e["inputs"]]; [j[1].update({key(d): d}) for d in e["outputs"]]
    for ins, outs in jobs.values():
        for name, d in outs.items():
            for i in ins: tables.setdefault(i, set()).add(name)
            for col, f in ((d.get("facets") or {}).get("columnLineage") or {}).get("fields", {}).items():
                for i in f["inputFields"]: columns.setdefault((key(i), i["field"]), set()).add((name, col))
    return tables, columns

def after(graph, start):
    """everything downstream of start"""
    seen, todo = set(), [start]
    while todo:
        for x in graph.get(todo.pop(), ()):
            if x not in seen: seen.add(x); todo.append(x)
    return seen

STEPS = {"landing", "staged claims", "claims", "payments", "stg_claims"}           # on the way, but nobody reads them
def reports(evs, table, column=None):
    t, c = arrows(evs); return sorted({x[0] for x in after(c, (table, column))} - STEPS) if column else sorted(after(t, table) - STEPS)

if __name__ == "__main__": r = reports(events(), *sys.argv[1:3]); print(f"   {'.'.join(sys.argv[1:3])} is wrong. Look at {len(r)} reports: {', '.join(r) or 'none that it knows of'}")
