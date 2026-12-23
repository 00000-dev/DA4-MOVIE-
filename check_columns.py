from main import get_connection

with get_connection() as db:
    rows = db.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'da4'
          AND table_name = 'movies'
        ORDER BY ordinal_position
    """).fetchall()

    for row in rows:
        print(row)