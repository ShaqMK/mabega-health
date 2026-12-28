"""Read the logs and the trace that the Collector kept.   python look.py trace | python look.py logs [word] | python look.py why claims_C13.csv"""
import collections, datetime as dt, json, os, sys
D = os.environ.get("SIGNALS", ".")
def lines(name): return [json.loads(x) for x in open(f"{D}/{name}.jsonl")]
def attrs(x): return {a["key"]: next(iter(a["value"].values()), None) for a in x.get("attributes", [])}
def spans(): return [s for l in lines("traces") for r in l["resourceSpans"] for sc in r["scopeSpans"] for s in sc["spans"]]
def logs(): return [r for l in lines("logs") for x in l["resourceLogs"] for sc in x["scopeLogs"] for r in sc["logRecords"]]
sec = lambda s: (int(s["endTimeUnixNano"]) - int(s["startTimeUnixNano"])) / 1e9
def last(): S = spans(); root = max((s for s in S if s["name"] == "night"), key=lambda s: int(s["startTimeUnixNano"])); return root, [s for s in S if s["traceId"] == root["traceId"]]
def trace():
    root, S = last(); total = sec(root); print(f"   the night of {attrs(root)['day']}: {total:.1f} s, {len(S)} spans"); by = collections.defaultdict(list)
    for s in S:
        if s["name"] not in ("night", "check file"): by[s["name"]].append(sec(s))
    for n, v in sorted(by.items(), key=lambda k: -sum(k[1])): print(f"   {n:<26} {len(v):>3} times {sum(v):>6.1f} s  {100 * sum(v) / total:>3.0f}%  slowest {max(v):.2f} s")
def show(word=""):
    for r in logs():
        if word in r["body"]["stringValue"]: print("  ", r["severityText"], "|", r["body"]["stringValue"], "| trace", r.get("traceId", "")[:8])
def why(f):
    root, S = last(); s = next(s for s in S if attrs(s).get("file") == f); print(f"   span: check file {f}, {sec(s):.2f} s, status {s.get('status')}")
    [print("   log: ", r["severityText"], r["body"]["stringValue"], "| same trace:", r["traceId"] == s["traceId"], "| same span:", r["spanId"] == s["spanId"]) for r in logs() if attrs(r).get("file") == f and r["traceId"] == s["traceId"]]
if __name__ == "__main__": {"trace": trace, "logs": show, "why": why}[sys.argv[1]](*sys.argv[2:])
