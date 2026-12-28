"""The warehouse as it was the evening before: a clean month up to that day."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pipeline")); import load_plain
db, day = os.environ["MABEGA_DB"], os.environ.get("DAY", "2026-11-16"); os.makedirs(os.path.dirname(db), exist_ok=True)
if os.path.exists(db): os.remove(db)
con = load_plain.load(f"{load_plain.DATA}/clean", db=db)[0]; [con.execute(f"delete from {t} where file_day >= '{day}'") for t in ("claims", "payments")]
print("   claims before tonight:", con.execute("select count(*) from claims").fetchone()[0])
