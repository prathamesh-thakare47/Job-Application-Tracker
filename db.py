"""Database layer: talks to MySQL using mysql-connector-python (pure Python, no extra DLLs)."""
import decimal

import mysql.connector
import pandas as pd

import db_config as cfg
import queries

DATE_COLS = ["Application_Date", "Interview_Date", "Follow_Up_Date"]


def connect(with_database: bool = True):
    kwargs = dict(host=cfg.HOST, port=cfg.PORT, user=cfg.USER,
                  password=cfg.PASSWORD, use_pure=True)
    if with_database:
        kwargs["database"] = cfg.DATABASE
    return mysql.connector.connect(**kwargs)


def run_query(sql: str, params=None) -> pd.DataFrame:
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        cur.close()
    finally:
        conn.close()
    df = pd.DataFrame(rows, columns=cols)
    for c in df.columns:  # MySQL SUM/AVG return Decimal -> make them normal numbers
        if len(df) and isinstance(df[c].iloc[0], decimal.Decimal):
            df[c] = pd.to_numeric(df[c])
    return df


def execute(sql: str, params=None) -> int:
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        last_id = cur.lastrowid
        cur.close()
        return last_id
    finally:
        conn.close()


def fetch_all() -> pd.DataFrame:
    df = run_query(queries.SELECT_ALL)
    for c in DATE_COLS:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def insert_application(company, role, location, applied_on, source, level,
                       status, ctc, interview, followup, remarks) -> int:
    return execute(queries.INSERT, dict(
        company=company, role=role, location=location, applied_on=applied_on,
        source=source, level=level, status=status, ctc=ctc,
        interview=interview, followup=followup, remarks=remarks))


def update_application(app_id, status, interview, followup, remarks) -> None:
    execute(queries.UPDATE, dict(app_id=app_id, status=status, interview=interview,
                                 followup=followup, remarks=remarks))


def delete_application(app_id) -> None:
    execute(queries.DELETE, dict(app_id=app_id))
