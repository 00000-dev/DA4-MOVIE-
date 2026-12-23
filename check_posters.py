
import os
import requests
from database import get_connection

api_key = os.getenv("TMDB_API_KEY")

if not api_key:
    raise ValueError("Không tìm thấy TMDB_API_KEY")

with get_connection() as conn:
    movies = conn.execute("""
        SELECT movie_id, title, tmdb_id
        FROM da4.movies
        WHERE poster_url IS NULL
          AND tmdb_id IS NOT NULL
        LIMIT 5
    """).fetchall()

for movie_id, title, tmdb_id in movies:
    print("\nPhim:", title, "| TMDB ID:", tmdb_id)

    try:
        response = requests.get(
            f"https://api.themoviedb.org/3/movie/{tmdb_id}",
            params={
                "api_key": api_key,
                "language": "vi-VN"
            },
            timeout=20
        )

        print("HTTP:", response.status_code)

        if response.ok:
            data = response.json()
            print("Poster:", data.get("poster_path"))
            print("Overview:", bool(data.get("overview")))
        else:
            print("Phản hồi:", response.text[:300])

    except requests.RequestException as error:
        print("Lỗi kết nối:", error)
