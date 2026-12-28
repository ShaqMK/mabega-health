"""Sends November's alarms through the real Alertmanager, morning by morning, and counts what lands in the mailbox.
   python replay.py plain | file | ours | quiet"""
import collections, datetime as dt, json, os, sys, time, urllib.request as ur
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import alarms
A = os.environ["ALERTMANAGER"]; BOX = os.environ.get("MAILBOX", "/tmp/mailbox.jsonl"); o = ur.build_opener(ur.ProxyHandler({}))
def call(path, body=None, method=None): r = o.open(ur.Request(A + "/api/v2/" + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"}, method=method or ("GET" if body is None else "POST"))).read(); return json.loads(r) if r.strip() else None
def box(): return [json.loads(l) for l in open(BOX)] if os.path.exists(BOX) else []
iso = lambda s: (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=s)).isoformat()
def silence(c, why, on): return call("silences", dict(matchers=[dict(name="clinic", value=c, isRegex=False, isEqual=True), dict(name="reason", value=why, isRegex=False, isEqual=True)], startsAt=iso(0), endsAt=iso(7200), createdBy="Moraa", comment=f"Phoned {c} on {on}. New file promised"))["silenceID"]
def run(how):
    F = alarms.findings(); al = alarms.plain(F) if how == "plain" else alarms.by_file(F); days = list(dict.fromkeys(a["labels"]["morning"] for a in sorted(al, key=lambda a: dt.datetime.strptime(a["labels"]["morning"] + " 2026", "%d %b %Y"))))
    open(BOX, "w").close(); quiet, hidden = {}, []
    for i, d in enumerate(days):
        now = [a for a in al if a["labels"]["morning"] == d]; before = len(box())
        for k in [k for k, (sid, n) in quiet.items() if when(d) - when(n) >= dt.timedelta(days=7)]: call(f"silence/{quiet.pop(k)[0]}", method="DELETE")
        [a.update(startsAt=iso(0), endsAt=iso(3600)) for a in now]; call("alerts", now); time.sleep(2.2)
        if how == "quiet":
            for a in now:
                k = (a["labels"].get("clinic"), a["labels"].get("reason"))
                if a["labels"]["alertname"] == "FileSentBack" and k in quiet: hidden.append((d, *k))
                elif any(k[0] and (k[0] + ": " + k[1]) in m["text"] for m in box()[before:]): quiet[k] = (silence(*k, d), d)
    M = box(); to = collections.Counter(m["to"][0].split("@")[0] for m in M); lines = sum(m["text"].count("  Do: ") or m["text"].count("\n") for m in M); per = collections.Counter(m["subject"].split("morning of ")[-1] for m in M) if how in ("ours", "quiet") else {}
    print(f"   {how:<6} alarms sent in: {len(al):>3}   messages: {len(M):>3}  {dict(to)}   alarms in them: {lines}   most messages in one morning: {max(per.values()) if per else max(collections.Counter(a['labels']['morning'] for a in al).values())}" + (f"   held back because Moraa was already on it: {len(hidden)}" if how == "quiet" else ""))
    return M, al, hidden
def when(d): return dt.datetime.strptime(d + " 2026", "%d %b %Y")
if __name__ == "__main__":
    M, al, hidden = run(sys.argv[1])
    if not M: sys.exit("   FAILED: no message arrived. Is Alertmanager's memory empty, and is the mailbox running?")
    if sys.argv[1] in ("ours", "quiet"):
        import score; p = score.yaml.safe_load(open(score.PLAN)); told, page = [], []; label = lambda e, k: alarms.when(f"2026-11-{k:02d}")
        for e in p["errors"]:
            for k in range(e["day"], e.get("last_day", e["day"]) + 1):
                c = "payments" if e["kind"] in ("empty_payments", "overpaid") else e.get("clinic"); mails = [m["text"] for m in M if m["subject"].endswith(label(e, k))]
                if any((c + ":" if c else "of 20 clinics") in t for t in mails): told.append((e["id"], label(e, k), k > e["day"])); break
            else:
                if any(x["labels"]["level"] == "page" and x["labels"].get("clinic") == e.get("clinic") and x["labels"]["morning"] == label(e, e["day"]) for x in al): page.append(e["id"])
        print("      mistakes in these messages:", [i for i, _, _ in told], len(told), "| only on the health page:", page, "| in none:", [e["id"] for e in p["errors"] if e["id"] not in page + [i for i, _, _ in told]], "| told a day or more later:", [(i, d) for i, d, x in told if x])
    if sys.argv[1] == "plain": print("      the first one, whole:", repr(M[0]["subject"]), repr(M[0]["text"]))
    if sys.argv[1] == "ours": [print("\n--- to", m["to"][0], "|", m["subject"], "\n" + m["text"]) for m in M if m["subject"].endswith(("17 Nov", "18 Nov", "19 Nov"))]
    if sys.argv[1] == "quiet": print("      mornings with a message:", len({m["subject"].split("of ")[-1] for m in M}), "of 30.", "Held back:", dict(collections.Counter(f"{c} {w}" for _, c, w in hidden)))
