"""False alarms in October, when nothing was wrong. The same door as Episode 3, looking only at its payments rule.   python october.py"""
import csv, glob, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import alarms
n = lambda f: len(list(csv.DictReader(open(f)))); D = alarms.score.DATA
first = min(r["paid_date"] for f in glob.glob(f"{D}/landing/*/payments.csv") for r in csv.DictReader(open(f)))
for name, rule in (("an empty payments file is an alarm", lambda d: True), (f"the same, from the first payment day ({first})", lambda d: d >= first)):
    hit = [os.path.basename(os.path.dirname(f)) for f in sorted(glob.glob(f"{D}/landing/*/payments.csv")) if n(f) == 0 and rule(os.path.basename(os.path.dirname(f)))]; print(f"   {name}: {hit}")
