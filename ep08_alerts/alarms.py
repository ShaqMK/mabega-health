"""Turns the findings of Episodes 2 to 5 into alarms. Every alarm has an owner, a level, and something to do."""
import csv, datetime as dt, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{ROOT}/scoreboard", f"{ROOT}/ep05_compare"]
import score
AMOUNT, ROWS = "finance_report, clinic_statements", "finance_report, clinic_statements, visits_by_type, medicines_used"        # from Episode 6's map: a wrong amount, or wrong rows
WHY = [("nothing came", "nothing came", ROWS), ("list price", "amounts don't match the price list", AMOUNT), ("out of range", "amounts out of range", AMOUNT), ("columns", "a column was renamed", AMOUNT), ("no rows", "the file is empty", "payments_sent, clinic_statements"),
       ("wrong day", "claims from another day", ROWS), ("no amount", "claims with no amount", AMOUNT), ("not above zero", "amounts below zero", AMOUNT), ("member", "member numbers we don't know", "none of the five"), ("already seen", "claims we already have", ROWS), ("same visit", "the same visits, with new numbers", ROWS),
       ("larger than", "payments larger than their claims", "payments_sent, clinic_statements"), ("visit_type", "a visit type nobody agreed", "visits_by_type"), ("load stopping", "a column was renamed", AMOUNT), ("contract: amount", "amounts that break the contract", AMOUNT), ("rows:", "not the number of claims the clinic sent", ROWS), ("KSh:", "not the shillings the clinic sent", AMOUNT)]
BOOK = "https://example.com/mabega/runbooks/"
def when(day): return f"{dt.date.fromisoformat(day) + dt.timedelta(days=1):%d %b}"
def said(day, clinic):
    """the clinic's own total for the day, if it sent one"""
    return next((int(r["amount_ksh"]) for r in csv.DictReader(open(f"{score.DATA}/landing/{day}/_clinic_totals.csv")) if r["clinic_code"] == clinic), None)
def findings(): return score.saved("ep02", "ep03", "ep04", "ep05")
def plain(F):
    """one alarm for each finding, named after the check"""
    return [dict(labels=dict(alertname=f["by"].split(":")[0], clinic=f["file"], what=f["by"], morning=when(f["day"]))) for f in F]
def reason(by): return next((w, r) for k, w, r in WHY if k in by)
def by_file(F):
    """one alarm for each file, whichever checks noticed it"""
    out = {}
    for f in F:
        c = "payments" if f["file"].startswith("pay") else f["file"][7:10]; why, reports = reason(f["by"]); k = (f["day"], c); rank = [w for _, w, _ in WHY].index(why)
        if k not in out or rank < out[k][0]: out[k] = (rank, why, reports)
    al = []
    for (d, c), (_, why, reports) in sorted(out.items()):
        name, level, do, by = "FileSentBack", "email", "send the file back, with this reason", "09:00"
        if why == "nothing came":
            here = any(r["file"] == f"claims_{c}.csv" and r["arrived_at"][11:] < "09:00" for r in csv.DictReader(open(f"{score.DATA}/landing/{d}/_arrivals.csv")))
            name, level, do = ("ClinicFileMissing", "page", "wait until 09:00") if here else ("ClinicFileStillMissing", "phone", "phone the clinic")
        k = said(d, c); al.append(dict(labels=dict(alertname=name, clinic=c, reason=why, morning=when(d), owner="Moraa", level=level),
            annotations=dict(what=f"{c}: {why}." + (f" The clinic says KSh {k:,}." if k else ""), reports=reports, do=do, by=by, runbook=BOOK + name + ".md")))
    for d in sorted({d for d, _ in out}):
        n = sum(1 for (x, c), (_, why, _) in out.items() if x == d and c != "payments" and why != "nothing came")
        if n >= 10: al.append(dict(labels=dict(alertname="WholeDayWrong", morning=when(d), owner="Wekesa", level="phone"), annotations=dict(what=f"{n} of 20 clinics have wrong amounts. That's one fault, probably ours.", reports=AMOUNT, do="stop the finance report, then look at what they share", by="08:00", runbook=BOOK + "WholeDayWrong.md")))
    return al
