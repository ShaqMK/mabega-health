"""Mabega Health's pipeline as it is today: no checks at all. It loads what has arrived by 06:00, and reports at 08:00.

If a file makes the load stop, that counts as "noticed": the job is red, Wekesa looks, fixes that one file by hand, and carries on.
"""
import csv, datetime as dt, glob, os, sys, duckdb
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.environ.get("MABEGA_DATA", os.path.join(HERE, "..", "data"))
DDL = """create table claims(claim_id varchar, member_no varchar, clinic_code varchar, visit_date date, visit_type varchar, medicine_code varchar, quantity integer, amount_ksh bigint, file_day date, file_name varchar);
create table payments(payment_id varchar, claim_id varchar, paid_date date, amount_ksh bigint, file_day date, file_name varchar);"""

def load(folder, month="2026-11", db=":memory:", skip=()):           # skip: files a check at the door refused, as (day, file)
    con = duckdb.connect(db); con.execute(DDL); stopped, not_there = [], []
    for ref in ("members", "clinics", "prices"): con.execute(f"create table {ref} as select * from read_csv('{DATA}/reference/{ref}.csv', all_varchar=true)")
    for day in sorted(glob.glob(f"{folder}/{month}-*")):
        six = f"{dt.date.fromisoformat(os.path.basename(day)) + dt.timedelta(days=1)} 06:00"
        for a in csv.DictReader(open(f"{day}/_arrivals.csv")):
            f = f"{day}/{a['file']}"; t = "payments" if a["file"].startswith("payments") else "claims"
            if (os.path.basename(day), a["file"]) in skip: continue
            if a["arrived_at"] > six: not_there.append((os.path.basename(day), a["file"], a["arrived_at"])); continue
            src = f"'{os.path.basename(day)}' as file_day, '{a['file']}' as file_name"      # which file each row came from
            try: con.execute(f"insert into {t} by name select *, {src} from read_csv('{f}', header=true, types={{'member_no':'VARCHAR'}})" if t == "claims" else f"insert into {t} by name select *, {src} from read_csv('{f}', header=true, all_varchar=true)")
            except duckdb.Error as x:
                stopped.append((os.path.basename(day), a["file"], str(x).split("\n")[0]))
                try: con.execute(f"insert into claims by name select * rename (amount as amount_ksh), {src} from read_csv('{f}', header=true, types={{'member_no':'VARCHAR'}})")
                except duckdb.Error: pass            # added after 15 December: a file nobody can read stays out, and the others go on
    return con, stopped, not_there

if __name__ == "__main__":
    con, stopped, late = load(f"{DATA}/landing")
    print("loads that stopped:", len(stopped)); [print("  ", *s) for s in stopped]
    print("files not there at 06:00:", len(late)); [print("  ", *s) for s in late]
    print("November claims: {:,} rows, KSh {:,}".format(*con.execute("select count(*), sum(amount_ksh) from claims where visit_date between '2026-11-01' and '2026-11-30'").fetchone()))
