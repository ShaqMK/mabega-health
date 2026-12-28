"""Episode 3: a checkpoint for every file that arrives. Returns what to refuse, what to set aside, and the findings."""
import csv, glob, os, sys, logging
import pandas as pd, great_expectations as gx
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "pipeline")]
import load_plain, rules
logging.getLogger("great_expectations").setLevel(logging.ERROR)
MOST_WRONG = .10                       # more than one row in ten wrong: send the whole file back
PRICES = pd.read_csv(f"{load_plain.DATA}/reference/prices.csv").set_index("medicine_code").price_ksh

def context():
    ctx = gx.get_context(mode="ephemeral"); ctx.variables.progress_bars = {"globally": False}; return ctx

def read(path):
    df = pd.read_csv(path, dtype={"member_no": str})
    if "quantity" in df: df["list_price"] = df.medicine_code.map(PRICES) * df.quantity          # what the price list says it should cost
    return df

class Door:
    def __init__(self):
        self.ctx = context(); self.batch = self.ctx.data_sources.add_pandas("landing").add_dataframe_asset("file").add_batch_definition_whole_dataframe("arrived")
    def suite(self, name, exps):
        try: self.ctx.checkpoints.delete(name); self.ctx.validation_definitions.delete(name); self.ctx.suites.delete(name)
        except Exception: pass
        s = self.ctx.suites.add(gx.ExpectationSuite(name=name, expectations=exps))
        v = self.ctx.validation_definitions.add(gx.ValidationDefinition(name=name, data=self.batch, suite=s))
        return self.ctx.checkpoints.add(gx.Checkpoint(name=name, validation_definitions=[v], result_format={"result_format": "COMPLETE"}))
    def run(self, cp, df): return list(cp.run(batch_parameters={"dataframe": df}).run_results.values())[0]

def label(r):
    c = r.expectation_config; k = c.kwargs
    return {"expect_table_columns_to_match_set": "columns", "expect_table_row_count_to_be_between": "no rows", "expect_column_values_to_be_in_set": "wrong day",
            "expect_column_values_to_not_be_null": "no amount", "expect_column_values_to_match_regex": "member number shape", "expect_column_pair_values_to_be_equal": "not the list price"}.get(c.type, "amount out of range")

def check(folder, month):
    """Every file of a month. -> (refused {(day, file): why}, rows aside {(day, file): {claim ids}}, findings, files checked)"""
    door = Door(); rowcp = None; refused, aside, found, n = {}, {}, [], 0
    for day in sorted(glob.glob(f"{folder}/{month}-*")):
        d = os.path.basename(day); fcp = door.suite("file", [e for e in rules.file_rules(d)][1:]); shape = None
        pcp = door.suite("payments", rules.payment_rules(d)); rowcp = rowcp or door.suite("rows", rules.row_rules())
        for a in csv.DictReader(open(f"{day}/_arrivals.csv")):
            f = a["file"]; df = read(f"{day}/{f}"); n += 1; key = (d, f)
            if f.startswith("payments"):
                bad = [label(r) for r in door.run(pcp, df).results if not r.success]
            else:
                raw = df.drop(columns="list_price", errors="ignore")
                shape = shape or door.suite("shape", rules.file_rules(d)[:1])
                bad = [label(r) for r in door.run(shape, raw).results if not r.success] or [label(r) for r in door.run(fcp, df).results if not r.success]
            if bad: refused[key] = bad[0]; found.append(dict(day=d, file=f, by=f"GX: {bad[0]}")); continue
            if f.startswith("payments"): continue
            wrong = {}
            for r in door.run(rowcp, df).results:
                if not r.success:
                    for i in r.result.get("unexpected_index_list") or []: wrong.setdefault(i, label(r))
            if wrong:
                why = max(set(wrong.values()), key=list(wrong.values()).count); found.append(dict(day=d, file=f, by=f"GX: {why}"))
                if len(wrong) > MOST_WRONG * len(df): refused[key] = f"{len(wrong)} of {len(df)} rows: {why}"
                else: aside[key] = {df.claim_id[i]: w for i, w in wrong.items()}
    return refused, aside, found, n
