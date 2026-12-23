import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent

load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
DB_SCHEMA = os.getenv("DB_SCHEMA", "da4")

if not DATABASE_URL:
    raise ValueError("Chưa cấu hình DATABASE_URL")

if DB_SCHEMA != "da4":
    raise ValueError("Schema không đúng dự án DA4")


def get_connection():
    return psycopg.connect(
        DATABASE_URL,
        sslmode="require",
        connect_timeout=30
    )


def create_tables():

    sql_file = ROOT / "schema.sql"
    sql = sql_file.read_text(encoding="utf-8-sig")

    with get_connection() as conn:

        with conn.cursor() as cur:

            print("=" * 65)
            print("DA4 - MOVIEMATCH DATABASE")
            print("=" * 65)

            cur.execute("SELECT current_database()")

            print("Database:", cur.fetchone()[0])
            print("Schema:", DB_SCHEMA)

            cur.execute(sql)

            print("TAO BANG THANH CONG")

            cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'da4'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)

            tables = cur.fetchall()

            print("\nDANH SACH CAC BANG:")

            for i, row in enumerate(tables, 1):
                print(f"{i:02d}. {row[0]}")

            print("\nTong so bang:", len(tables))

            cur.execute("""
                SELECT pg_size_pretty(
                    pg_database_size(current_database())
                )
            """)

            print("Dung luong database:", cur.fetchone()[0])

    print("=" * 65)
    print("HOAN THANH")
    print("=" * 65)


if __name__ == "__main__":
    create_tables()