"""Python: puts one night's claims and payments into the warehouse. No tool can see inside this step."""
import os, duckdb

def night(day):
    con = duckdb.connect(os.environ["MABEGA_DB"])
    con.execute(f"delete from claims where file_day = '{day}'; delete from payments where file_day = '{day}'")
    con.execute(f"insert into claims by name select *, date '{day}' as file_day, 'spark' as file_name from read_parquet('{os.environ['STAGE']}/claims/*.parquet')")
    con.execute(f"insert into payments by name select *, date '{day}' as file_day, 'payments.csv' as file_name from read_csv('{os.environ['LANDING']}/{day}/payments.csv', header=true, all_varchar=true)")
    print("claims in the warehouse:", con.execute("select count(*) from claims").fetchone()[0]); con.close()
