"""One-time setup: creates the MySQL database + table and imports the Excel data.

Run once:   python setup_db.py
"""
from pathlib import Path

import pandas as pd

import db
import db_config as cfg
import queries

BASE = Path(__file__).parent
COLS = ["Application_ID", "Company_Name", "Job_Role", "Location", "Application_Date",
        "Job_Source", "Experience_Level", "Application_Status", "Expected_CTC",
        "Interview_Date", "Follow_Up_Date", "Remarks"]

files = sorted(p for p in BASE.glob("Job_Application_Tracker*.xls*") if not p.name.startswith("~$"))
if not files:
    raise SystemExit("Excel file sapadli nahi. Job_Application_Tracker_Corrected.xlsx ha folder madhe thev.")


def clean(v):
    """Convert pandas/numpy values to plain Python values MySQL understands."""
    if pd.isna(v):
        return None
    if isinstance(v, pd.Timestamp):
        return v.date()
    if hasattr(v, "item"):
        return v.item()
    return v


try:
    # 1) create the database (if it does not exist)
    server = db.connect(with_database=False)
    cur = server.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{cfg.DATABASE}`")
    cur.close()
    server.close()

    # 2) create the table
    conn = db.connect()
    cur = conn.cursor()
    cur.execute(queries.CREATE_TABLE)
    cur.execute("SELECT COUNT(*) FROM job_applications")
    existing = cur.fetchone()[0]
    if existing:
        print(f"Table madhe already {existing} rows ahet. Kahi import kela nahi.")
        conn.close()
        raise SystemExit(0)

    # 3) import the Excel data
    df = pd.read_excel(files[0], sheet_name="Job_Applications")
    for c in db.DATE_COLS:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    rows = [tuple(clean(v) for v in r) for r in df[COLS].itertuples(index=False, name=None)]
    cur.executemany(queries.IMPORT_INSERT, rows)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM job_applications")
    total = cur.fetchone()[0]
    cur.close()
    conn.close()
    print(f"Done ✅  {total} rows MySQL madhe import zhalya (database: {cfg.DATABASE}).")

except Exception as e:
    print("MySQL shi connect / import zhala nahi ❌")
    print("1) MySQL chalu ahe ka? 2) db_config.py madhe PASSWORD barobar ahe ka?")
    print("Error:", e)
