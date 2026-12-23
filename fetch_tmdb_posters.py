
import os
import time
import requests
from database import get_connection

API_URL = "https://api.themoviedb.org/3/movie/"
IMAGE_URL = "https://image.tmdb.org/t/p/w500"


def fetch_movie(session, tmdb_id, api_key):
    for attempt in range(4):
        try:
            response = session.get(
                API_URL + str(tmdb_id),
                params={
                    "api_key": api_key,
                    "language": "vi-VN"
                },
                timeout=20
            )

            if response.status_code == 404:
                return None

            if response.status_code == 429 or response.status_code >= 500:
                time.sleep(3 * (attempt + 1))
                continue

            response.raise_for_status()
            return response.json()

        except requests.RequestException as error:
            if attempt == 3:
                print(f"Lỗi TMDB {tmdb_id}: {error}")
                return None
            time.sleep(3 * (attempt + 1))

    return None


def main():
    api_key = os.getenv("TMDB_API_KEY")

    if not api_key:
        raise ValueError("Không tìm thấy TMDB_API_KEY trong .env")

    session = requests.Session()

    with get_connection() as conn:
        movies = conn.execute("""
            SELECT movie_id, tmdb_id
            FROM da4.movies
            WHERE tmdb_id IS NOT NULL
              AND poster_url IS NULL
            ORDER BY movie_id
        """).fetchall()

        total = len(movies)
        updated = 0
        no_poster = 0
        errors = 0

        print(f"Tổng phim cần xử lý: {total}")

        for index, (movie_id, tmdb_id) in enumerate(movies, 1):
            data = fetch_movie(session, tmdb_id, api_key)

            if data is None:
                errors += 1
                continue

            poster_path = data.get("poster_path")
            overview = data.get("overview")

            poster_url = (
                IMAGE_URL + poster_path
                if poster_path else None
            )

            if poster_url:
                updated += 1
            else:
                no_poster += 1

            conn.execute("""
                UPDATE da4.movies
                SET poster_url = COALESCE(poster_url, %s),
                    overview = COALESCE(
                        NULLIF(overview, ''),
                        NULLIF(%s, '')
                    )
                WHERE movie_id = %s
            """, (poster_url, overview, movie_id))

            if index % 25 == 0:
                conn.commit()
                print(
                    f"Tiến độ: {index}/{total} | "
                    f"Có poster: {updated} | "
                    f"Không có poster: {no_poster} | "
                    f"Lỗi: {errors}"
                )

            time.sleep(0.15)

        conn.commit()

    print("\n===== HOÀN THÀNH =====")
    print("Tổng phim xử lý:", total)
    print("Lấy được poster:", updated)
    print("Không có poster:", no_poster)
    print("Lỗi:", errors)


if __name__ == "__main__":
    main()
