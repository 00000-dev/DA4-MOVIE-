
"""MovieMatch • DA4. Run from the directory containing database.py and index.html."""
import os
import json
import urllib.request
import urllib.parse
import hashlib
import secrets
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from database import get_connection


app = FastAPI(title="MovieMatch DA4", version="2.1")

ROOT = Path(__file__).resolve().parent

FIELDS = """
    m.movie_id::text AS id,
    m.title,
    m.genres,
    m.rating_count AS count,
    m.release_year,
    m.average_rating,
    m.poster_url
"""

SECURE = bool(os.getenv("RENDER")) or os.getenv("COOKIE_SECURE") == "1"


# =========================
# DỮ LIỆU ĐẦU VÀO
# =========================
class Login(BaseModel):
    name: str = Field(default="", max_length=50)
    password: str = Field(default="", max_length=128)
class Rating(BaseModel):
    rating: float = Field(ge=0.5, le=5, multiple_of=0.5)


class Search(BaseModel):
    q: str = Field(min_length=1, max_length=300)
    movie_id: int | None = None


# =========================
# XỬ LÝ MẬT KHẨU VÀ PHIÊN
# =========================

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(value, salt=None):
    salt = salt or secrets.token_hex(16)

    key = hashlib.pbkdf2_hmac(
        "sha256",
        value.encode(),
        bytes.fromhex(salt),
        600000
    )

    return salt + ":" + key.hex()


def rows(cursor):
    names = [col.name for col in cursor.description]
    return [dict(zip(names, row)) for row in cursor]


def session_key(req):
    return digest(req.cookies.get("da4_sid", ""))


def current(db, req, member=False):

    row = db.execute("""
        SELECT s.user_id, u.username
        FROM da4.sessions s
        LEFT JOIN da4.users u
            ON u.user_id = s.user_id
        WHERE s.token_hash = %s
          AND s.expires_at > now()
          AND (s.is_guest OR u.is_active)
    """, (session_key(req),)).fetchone()

    if not row:
        raise HTTPException(
            401,
            "Vui lòng vào lại MovieMatch."
        )

    if member and row[0] is None:
        raise HTTPException(
            403,
            "Hãy đăng nhập để sử dụng chức năng này."
        )

    return row


@app.middleware("http")
async def private_response(request, call_next):

    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"

    return response


# =========================
# TRANG CHỦ VÀ TRẠNG THÁI
# =========================

@app.get("/")
def index():
    return FileResponse(ROOT / "index.html")


@app.get("/api/status")
def status():

    with get_connection() as db:

        n, pairs = db.execute("""
            SELECT
                (SELECT count(*) FROM da4.movies),
                (SELECT count(*) FROM da4.similarities)
        """).fetchone()

    return {
        "project": "DA4",
        "schema": "da4",
        "movies": n,
        "similarities": pairs,
        "guest_mode": True,
        "ready": bool(n and pairs)
    }


# =========================
# ĐĂNG KÝ, ĐĂNG NHẬP, KHÁCH
# =========================


@app.post("/access/{mode}")
def access(
    mode: Literal["guest", "login", "register"],
    data: Login,
    request: Request,
    response: Response
):
    user_id = None
    name = ""

    with get_connection() as db:

        # Đăng nhập hoặc đăng ký tài khoản
        if mode != "guest":
            name = data.name.strip().lower()

            if not name or len(data.password) < 8:
                raise HTTPException(
                    400,
                    "Nhập tên đăng nhập và mật khẩu từ 8 ký tự."
                )

            # Đăng ký tài khoản mới
            if mode == "register":
                row = db.execute("""
                    INSERT INTO da4.users (
                        username,
                        password_hash
                    )
                    VALUES (%s, %s)
                    ON CONFLICT(username) DO NOTHING
                    RETURNING user_id
                """, (
                    name,
                    password_hash(data.password)
                )).fetchone()

                if not row:
                    raise HTTPException(
                        409,
                        "Tên đăng nhập đã được sử dụng."
                    )

                user_id = row[0]

            # Đăng nhập tài khoản đã có
            elif mode == "login":
                row = db.execute("""
                    SELECT user_id, password_hash
                    FROM da4.users
                    WHERE username = %s
                      AND is_active = TRUE
                """, (name,)).fetchone()

                if not row:
                    raise HTTPException(
                        401,
                        "Sai tài khoản hoặc mật khẩu."
                    )

                check = password_hash(
                    data.password,
                    row[1].split(":")[0]
                )

                if not secrets.compare_digest(check, row[1]):
                    raise HTTPException(
                        401,
                        "Sai tài khoản hoặc mật khẩu."
                    )

                user_id = row[0]

        # Tạo phiên đăng nhập hoặc phiên khách
        token = secrets.token_urlsafe(32)

        db.execute("""
            DELETE FROM da4.sessions
            WHERE token_hash = %s
               OR expires_at <= now()
        """, (session_key(request),))

        db.execute("""
            INSERT INTO da4.sessions (
                user_id,
                token_hash,
                is_guest,
                expires_at
            )
            VALUES (
                %s,
                %s,
                %s,
                now() + interval '2 hours'
            )
        """, (
            user_id,
            digest(token),
            user_id is None
        ))

    # Lưu cookie phiên
    response.set_cookie(
        "da4_sid",
        token,
        max_age=7200,
        httponly=True,
        samesite="strict",
        secure=SECURE or request.url.scheme == "https"
    )

    return {"name": name}




# =========================
# ĐĂNG XUẤT
# =========================

@app.post("/logout")
def logout(request: Request, response: Response):

    with get_connection() as db:

        db.execute("""
            DELETE FROM da4.sessions
            WHERE token_hash = %s
        """, (session_key(request),))

    response.delete_cookie("da4_sid")

    return True


# =========================
# THÔNG TIN TÀI KHOẢN
# =========================

@app.get("/me")
def me(request: Request):

    with get_connection() as db:

        uid, name = current(db, request)

        total, eligible = db.execute("""
            SELECT
                count(*),
                count(*) FILTER (
                    WHERE rating_count >= 10
                )
            FROM da4.movies
        """).fetchone()

    return {
        "name": name or "",
        "guest": uid is None,
        "total": total,
        "eligible": eligible
    }


# =========================
# TÌM KIẾM VÀ GỢI Ý
# =========================

def lookup(req, q, limit):

    with get_connection() as db:

        current(db, req)

        return rows(db.execute(f"""
            SELECT {FIELDS}
            FROM da4.movies m
            WHERE strpos(lower(m.title), lower(%s)) > 0
            ORDER BY
                (strpos(lower(m.title), lower(%s)) = 1) DESC,
                m.rating_count DESC,
                m.movie_id
            LIMIT %s
        """, (q, q, limit)))


@app.get("/search")
def search(
    request: Request,
    q: str = Query("", max_length=300)
):

    return lookup(request, q.strip(), 30)


@app.get("/suggest")
def suggest(
    request: Request,
    q: str = Query(..., min_length=2, max_length=300)
):

    return lookup(request, q.strip(), 8)

# =========================
# KHÁM PHÁ PHIM VÀ BỘ LỌC
# =========================

@app.get("/filters")
def filters(request: Request):
    with get_connection() as db:
        current(db, request)

        genres = db.execute("""
            SELECT DISTINCT trim(g) AS genre
            FROM da4.movies,
                 unnest(string_to_array(genres, '|')) AS g
            WHERE genres IS NOT NULL
              AND trim(g) <> ''
            ORDER BY genre
        """).fetchall()

        years = db.execute("""
            SELECT DISTINCT release_year
            FROM da4.movies
            WHERE release_year IS NOT NULL
            ORDER BY release_year DESC
        """).fetchall()

    return {
        "genres": [x[0] for x in genres],
        "years": [x[0] for x in years]
    }

@app.get("/catalog")
def catalog(
    request: Request,
    genre: str = Query("", max_length=100),
    year: int | None = None,
    sort: Literal["popular", "rating", "newest"] = "popular",
    limit: int = Query(48, ge=1, le=100)
):
    with get_connection() as db:
        current(db, request)

        order = {
            "popular": "m.rating_count DESC, m.average_rating DESC",
            "rating": "m.average_rating DESC, m.rating_count DESC",
            "newest": "m.release_year DESC NULLS LAST, m.rating_count DESC"
        }[sort]

        result = db.execute(f"""
            SELECT {FIELDS}
            FROM da4.movies m
            WHERE (%s = '' OR m.genres ILIKE %s)
              AND (%s::integer IS NULL OR m.release_year = %s)
            ORDER BY {order}, m.movie_id
            LIMIT %s
        """, (
            genre,
            "%" + genre + "%",
            year,
            year,
            limit
        ))

        return rows(result)


@app.get("/trending")
def trending(
    request: Request,
    period: Literal["day", "week", "month"] = "week"
):
    intervals = {
        "day": "1 day",
        "week": "7 days",
        "month": "30 days"
    }

    interval = intervals[period]

    with get_connection() as db:
        current(db, request)

        result = db.execute(f"""
            WITH latest AS (
                SELECT MAX(rated_at) AS last_date
                FROM da4.ratings
                WHERE rated_at IS NOT NULL
            ),
            trend AS (
                SELECT
                    r.movie_id,
                    COUNT(*) AS period_count,
                    AVG(r.rating) AS period_rating
                FROM da4.ratings r
                CROSS JOIN latest l
                WHERE r.rated_at IS NOT NULL
                  AND l.last_date IS NOT NULL
                  AND r.rated_at >= l.last_date - %s::interval
                GROUP BY r.movie_id
            )
            SELECT
                {FIELDS},
                t.period_count AS trend_count,
                t.period_rating AS trend_rating
            FROM trend t
            JOIN da4.movies m ON m.movie_id = t.movie_id
            ORDER BY
                t.period_count DESC,
                t.period_rating DESC,
                m.rating_count DESC
            LIMIT 6
        """, (interval,))

        result = rows(result)


        return result



# =========================
# GỢI Ý PHIM TƯƠNG TỰ
# =========================

@app.get("/similar/{i}")
def similar(i: int, request: Request):

    with get_connection() as db:

        current(db, request)

        return rows(db.execute(f"""
            SELECT
                {FIELDS},
                s.similarity AS score
            FROM da4.similarities s

            JOIN da4.movies m
                ON m.movie_id = s.similar_movie_id

            WHERE s.movie_id = %s

            ORDER BY s.rank_position

            LIMIT 20
        """, (i,)))

# =========================
# KIỂM TRA PHIM
# =========================

def require_movie(db, i):

    if not db.execute("""
        SELECT 1
        FROM da4.movies
        WHERE movie_id = %s
    """, (i,)).fetchone():

        raise HTTPException(
            404,
            "Không tìm thấy phim."
        )


# =========================
# PHIM YÊU THÍCH
# =========================

def favorites(db, uid):

    return rows(db.execute(f"""
        SELECT {FIELDS}
        FROM da4.favorites f
        JOIN da4.movies m USING(movie_id)
        WHERE f.user_id = %s
        ORDER BY f.created_at DESC
    """, (uid,)))


@app.get("/likes")
def likes(request: Request):

    with get_connection() as db:

        uid, _ = current(db, request, True)

        return favorites(db, uid)


@app.post("/likes")
def toggle(
    request: Request,
    i: int
):

    with get_connection() as db:

        uid, _ = current(db, request, True)

        require_movie(db, i)

        deleted = db.execute("""
            DELETE FROM da4.favorites
            WHERE user_id = %s
              AND movie_id = %s
        """, (uid, i)).rowcount

        if not deleted:

            db.execute("""
                INSERT INTO da4.favorites(
                    user_id,
                    movie_id
                )
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, (uid, i))

        return favorites(db, uid)


# =========================
# LỊCH SỬ TÌM KIẾM
# =========================

@app.post("/history")
def record(
    request: Request,
    data: Search
):

    with get_connection() as db:

        uid, _ = current(db, request, True)

        if data.movie_id is not None:
            require_movie(db, data.movie_id)

        if data.q.strip():

            db.execute("""
                INSERT INTO da4.search_history(
                    user_id,
                    keyword,
                    movie_id
                )
                VALUES (%s, %s, %s)
            """, (
                uid,
                data.q.strip(),
                data.movie_id
            ))

    return True


@app.get("/history")
def history(request: Request):

    with get_connection() as db:

        uid, _ = current(db, request, True)

        return rows(db.execute("""
            SELECT
                history_id,
                keyword,
                movie_id,
                searched_at
            FROM da4.search_history
            WHERE user_id = %s
              AND NOT is_deleted
            ORDER BY searched_at DESC
            LIMIT 50
        """, (uid,)))


# =========================
# ĐÁNH GIÁ PHIM
# =========================

@app.post("/rate/{i}")
def rate(
    i: int,
    data: Rating,
    request: Request
):

    with get_connection() as db:

        uid, _ = current(db, request, True)

        require_movie(db, i)

        db.execute("""
            INSERT INTO da4.user_ratings(
                user_id,
                movie_id,
                rating
            )
            VALUES (%s, %s, %s)
            ON CONFLICT(user_id, movie_id)
            DO UPDATE SET
                rating = excluded.rating,
                rated_at = now()
        """, (
            uid,
            i,
            data.rating
        ))


@app.get("/trending")
def get_trending(
    req: Request,
    period: str = Query(default="week")
):
    days_options = {
        "day": 1,
        "week": 7,
        "month": 30
    }

    days = days_options.get(period, 7)

    with get_connection() as db:
        current(db, req)

        # Lấy phim được đánh giá trong khoảng thời gian gần nhất.
        cursor = db.execute("""
            SELECT
                m.movie_id::text AS id,
                m.title,
                m.genres,
                COUNT(r.rating)::integer AS count,
                m.release_year,
                ROUND(AVG(r.rating)::numeric, 2)::float AS average_rating,
                m.poster_url
            FROM da4.ratings r
            JOIN da4.movies m ON m.movie_id = r.movie_id
            WHERE r.rated_at >= (
                SELECT MAX(rated_at) - (%s * INTERVAL '1 day')
                FROM da4.ratings
            )
            GROUP BY
                m.movie_id, m.title, m.genres,
                m.release_year, m.poster_url
            ORDER BY count DESC, average_rating DESC
            LIMIT 12
        """, (days,))

        result = rows(cursor)

        # Nếu khoảng thời gian không có dữ liệu,
        # hiển thị danh sách phổ biến toàn bộ dữ liệu.
        if not result:
            cursor = db.execute(f"""
                SELECT {FIELDS}
                FROM da4.movies m
                ORDER BY m.rating_count DESC NULLS LAST,
                         m.average_rating DESC NULLS LAST
                LIMIT 12
            """)
            result = rows(cursor)

        return result



# =========================
# CHI TIẾT PHIM VÀ DỮ LIỆU TMDB
# =========================

def get_tmdb_data(tmdb_id):
    token = os.getenv("TMDB_API_KEY")

    if not token or not tmdb_id:
        print("Thiếu TMDB token hoặc TMDB ID")
        return {}

    def fetch(path="", language="vi-VN"):
        url = f"https://api.themoviedb.org/3/movie/{tmdb_id}"

        if path:
            url += f"/{path}"

        url += "?" + urllib.parse.urlencode({
            "language": language
        })

        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "accept": "application/json"
            }
        )

        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    try:
        # Lấy thông tin chi tiết phim
        details = fetch()

        # Lấy trailer
        videos = fetch("videos").get("results", [])

        if not videos:
            videos = fetch("videos", "en-US").get("results", [])

        trailer = next(
            (
                v for v in videos
                if v.get("site") == "YouTube"
                and v.get("type") == "Trailer"
                and v.get("key")
            ),
            None
        )

        return {
            "original_title": details.get("original_title"),
            "release_date": details.get("release_date"),
            "runtime": details.get("runtime"),
            "backdrop_url": (
                "https://image.tmdb.org/t/p/original"
                + details["backdrop_path"]
                if details.get("backdrop_path") else None
            ),
            "overview": details.get("overview"),
            "trailer_url": (
                "https://www.youtube.com/embed/" + trailer["key"]
                if trailer else None
            )
        }

    except Exception as e:
        print("TMDB detail error:", repr(e))
        return {}


# =========================
# API CHI TIẾT MỘT BỘ PHIM
# =========================

@app.get("/movie/{i}")
def movie_detail(i: int, request: Request):

    with get_connection() as db:
        current(db, request)

        cursor = db.execute("""
            SELECT
                movie_id AS id,
                title,
                release_year,
                genres,
                imdb_id,
                tmdb_id,
                poster_url,
                overview,
                average_rating,
                rating_count AS count
            FROM da4.movies
            WHERE movie_id = %s
        """, (i,))

        result = rows(cursor)

        if not result:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy phim."
            )

        movie = result[0]

        # Lấy thông tin bổ sung từ TMDB
        tmdb_data = get_tmdb_data(movie.get("tmdb_id"))

        movie["tmdb"] = tmdb_data

        # Ưu tiên giới thiệu tiếng Việt trong database
        if not movie.get("overview"):
            movie["overview"] = tmdb_data.get("overview", "")

        return movie

