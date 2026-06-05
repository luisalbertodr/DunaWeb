#!/usr/bin/env python3
"""
DunaSync — replica DBF Dunasoft → Supabase/Postgres (read-only, DBF is master).

Usage:
  pip install -r requirements.txt
  copy config.example.env .env
  python duna_sync.py --once          # single pass
  python duna_sync.py                 # loop
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dbfread import DBF
from dotenv import load_dotenv

try:
    import psycopg
except ImportError:
    print("Install dependencies: pip install -r requirements.txt", file=sys.stderr)
    raise

load_dotenv()

DBF_DIR = Path(os.getenv("DBF_DIR", r"C:\Duna\260603-Style-Dunasoft\dbf"))
DBF_EXTRA = [
    Path(p.strip())
    for p in os.getenv("DBF_EXTRA", "").split(";")
    if p.strip()
]
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:54322/postgres"
)
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL_SECONDS", "15"))
HOT_TABLES = {
    t.strip().lower()
    for t in os.getenv(
        "SYNC_HOT_TABLES",
        "clientes,articulos,ticketprec,ticketprel,cobros,empleados",
    ).split(",")
    if t.strip()
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def file_mtime(path: Path) -> datetime:
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def row_hash(row: dict) -> str:
    payload = json.dumps(row, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def normalize_value(value):
    if value is None:
        return None
    if isinstance(value, (datetime,)):
        return value
    if isinstance(value, bytes):
        return value.hex()
    return value


def discover_tables() -> dict[str, Path]:
    tables: dict[str, Path] = {}
    for path in sorted(DBF_DIR.glob("*.dbf")) + sorted(DBF_DIR.glob("*.DBF")):
        key = path.stem.lower()
        if key not in tables:
            tables[key] = path
    for path in DBF_EXTRA:
        if path.exists():
            tables[path.stem.lower()] = path
    return tables


def ensure_sync_meta(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS public.sync_meta (
                table_name TEXT PRIMARY KEY,
                dbf_path TEXT NOT NULL,
                dbf_mtime TIMESTAMPTZ,
                last_full_sync TIMESTAMPTZ,
                last_delta_sync TIMESTAMPTZ,
                row_count_dbf BIGINT,
                row_count_pg BIGINT,
                status TEXT DEFAULT 'pending'
            )
            """
        )
    conn.commit()


def register_table(conn, table_name: str, dbf_path: Path) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.sync_meta (table_name, dbf_path, status)
            VALUES (%s, %s, 'pending')
            ON CONFLICT (table_name) DO UPDATE SET dbf_path = EXCLUDED.dbf_path
            """,
            (table_name, str(dbf_path)),
        )
    conn.commit()


def get_meta(conn, table_name: str):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT dbf_mtime, status FROM public.sync_meta WHERE table_name = %s",
            (table_name,),
        )
        return cur.fetchone()


def table_exists(conn, table_name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1 FROM information_schema.tables
            WHERE table_schema = 'dunasoft' AND table_name = %s
            """,
            (table_name,),
        )
        return cur.fetchone() is not None


def sync_table(conn, table_name: str, dbf_path: Path) -> None:
    if not table_exists(conn, table_name):
        print(f"  skip {table_name}: no PG table (run supabase migration first)")
        return

    mtime = file_mtime(dbf_path)
    meta = get_meta(conn, table_name)
    if meta and meta[0] and meta[0] >= mtime:
        return

    try:
        dbf = DBF(str(dbf_path), encoding="latin1", ignore_missing_memofile=True)
    except Exception as exc:
        print(f"  locked/error {table_name}: {exc}")
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE public.sync_meta SET status = %s WHERE table_name = %s",
                ("locked", table_name),
            )
        conn.commit()
        return

    columns = list(dbf.field_names)
    col_list = ", ".join(f'"{c.lower()}"' for c in columns)
    placeholders = ", ".join(["%s"] * len(columns))
    update_set = ", ".join(
        f'"{c.lower()}" = EXCLUDED."{c.lower()}"' for c in columns
    )

    rows_synced = 0
    with conn.cursor() as cur:
        for record in dbf:
            values = [normalize_value(record.get(c)) for c in columns]
            h = row_hash({c: values[i] for i, c in enumerate(columns)})
            sql = f"""
                INSERT INTO dunasoft."{table_name}" ({col_list}, _dbf_synced_at, _dbf_row_hash)
                VALUES ({placeholders}, %s, %s)
                ON CONFLICT DO NOTHING
            """
            try:
                cur.execute(sql, values + [utc_now(), h])
                rows_synced += 1
            except psycopg.errors.UniqueViolation:
                conn.rollback()
                sql_up = f"""
                    UPDATE dunasoft."{table_name}" SET
                    {update_set},
                    _dbf_synced_at = %s,
                    _dbf_row_hash = %s
                    WHERE _dbf_row_hash IS DISTINCT FROM %s
                """
                cur.execute(sql_up, values + [utc_now(), h, h])
                rows_synced += cur.rowcount

        cur.execute(
            """
            UPDATE public.sync_meta SET
                dbf_mtime = %s,
                last_delta_sync = %s,
                row_count_dbf = %s,
                status = 'ok'
            WHERE table_name = %s
            """,
            (mtime, utc_now(), rows_synced, table_name),
        )
    conn.commit()
    print(f"  synced {table_name}: {rows_synced} rows")


def run_pass(conn, only_hot: bool = False) -> None:
    tables = discover_tables()
    ensure_sync_meta(conn)
    for table_name, dbf_path in sorted(tables.items()):
        if only_hot and table_name not in HOT_TABLES:
            continue
        register_table(conn, table_name, dbf_path)
        sync_table(conn, table_name, dbf_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Dunasoft DBF → Supabase sync")
    parser.add_argument("--once", action="store_true", help="Single sync pass")
    parser.add_argument("--hot-only", action="store_true", help="Sync hot tables only")
    args = parser.parse_args()

    print(f"DBF dir: {DBF_DIR}")
    print(f"Postgres: {DATABASE_URL.split('@')[-1]}")

    with psycopg.connect(DATABASE_URL) as conn:
        if args.once:
            run_pass(conn, only_hot=args.hot_only)
            return

        while True:
            print(f"\n[{utc_now().isoformat()}] sync pass")
            run_pass(conn, only_hot=False)
            time.sleep(SYNC_INTERVAL)


if __name__ == "__main__":
    main()
