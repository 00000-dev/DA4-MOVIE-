import os
import psycopg
from dotenv import load_dotenv

load_dotenv(override=True)

DATABASE_URL = os.getenv("DATABASE_URL")
DB_SCHEMA = os.getenv("DB_SCHEMA")

if not DATABASE_URL:
    raise ValueError("Chưa cấu hình DATABASE_URL")

if DB_SCHEMA != "da4":
    raise ValueError("DB_SCHEMA phải là da4")

with psycopg.connect(
    DATABASE_URL,
    sslmode="require",
    connect_timeout=20
) as conn:

    with conn.cursor() as cur:

        print("=" * 60)
        print("DA4 - MOVIEMATCH POSTGRESQL")
        print("=" * 60)

        cur.execute("SELECT current_database(), current_user")

        database, user = cur.fetchone()

        print("Database:", database)
        print("User:", user)

        # Khởi tạo schema riêng cho DA4
        cur.execute("CREATE SCHEMA IF NOT EXISTS da4")

        print("Schema da4: OK")

        # Kiểm tra các schema hiện có
        cur.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name NOT LIKE 'pg_%'
            AND schema_name <> 'information_schema'
            ORDER BY schema_name
        """)

        print("\nDANH SÁCH SCHEMA:")

        for row in cur.fetchall():
            print("-", row[0])

        # Kiểm tra dung lượng database
        cur.execute("""
            SELECT pg_size_pretty(
                pg_database_size(current_database())
            )
        """)

        print("\nDung lượng database:", cur.fetchone()[0])

print("=" * 60)
print("KHOI TAO DA4 THANH CONG")
print("=" * 60)