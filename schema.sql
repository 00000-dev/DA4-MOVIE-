CREATE SCHEMA IF NOT EXISTS da4;

-- 1. Tài khoản người dùng
CREATE TABLE IF NOT EXISTS da4.users (
    user_id BIGSERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE,
    password_hash TEXT NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user'
        CHECK (role IN ('user', 'admin')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Phiên đăng nhập và Guest Mode
CREATE TABLE IF NOT EXISTS da4.sessions (
    session_id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES da4.users(user_id)
        ON DELETE CASCADE,
    token_hash TEXT UNIQUE NOT NULL,
    is_guest BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    CHECK (
        (is_guest AND user_id IS NULL)
        OR
        (NOT is_guest AND user_id IS NOT NULL)
    )
);

-- 3. Danh sách phim
CREATE TABLE IF NOT EXISTS da4.movies (
    movie_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    release_year INTEGER,
    genres TEXT,
    imdb_id VARCHAR(20),
    tmdb_id INTEGER,
    poster_url TEXT,
    overview TEXT,
    average_rating DOUBLE PRECISION DEFAULT 0,
    rating_count INTEGER DEFAULT 0
);

-- 4. Đánh giá gốc từ MovieLens
CREATE TABLE IF NOT EXISTS da4.ratings (
    movielens_user_id INTEGER NOT NULL,
    movie_id INTEGER NOT NULL
        REFERENCES da4.movies(movie_id),
    rating DOUBLE PRECISION NOT NULL
        CHECK (rating BETWEEN 0.5 AND 5),
    rated_at TIMESTAMPTZ,
    PRIMARY KEY (movielens_user_id, movie_id)
);

-- 5. Nhãn phim
CREATE TABLE IF NOT EXISTS da4.tags (
    tag_id BIGSERIAL PRIMARY KEY,
    movielens_user_id INTEGER NOT NULL,
    movie_id INTEGER NOT NULL
        REFERENCES da4.movies(movie_id),
    tag TEXT NOT NULL,
    tagged_at TIMESTAMPTZ
);

-- 6. Kết quả mô hình gợi ý phim
CREATE TABLE IF NOT EXISTS da4.similarities (
    movie_id INTEGER NOT NULL
        REFERENCES da4.movies(movie_id),
    similar_movie_id INTEGER NOT NULL
        REFERENCES da4.movies(movie_id),
    similarity DOUBLE PRECISION NOT NULL
        CHECK (similarity BETWEEN 0 AND 1),
    rank_position INTEGER NOT NULL
        CHECK (rank_position > 0),
    PRIMARY KEY (movie_id, similar_movie_id),
    UNIQUE (movie_id, rank_position),
    CHECK (movie_id <> similar_movie_id)
);

-- 7. Lịch sử tìm kiếm
CREATE TABLE IF NOT EXISTS da4.search_history (
    history_id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL
        REFERENCES da4.users(user_id)
        ON DELETE CASCADE,
    keyword TEXT NOT NULL,
    movie_id INTEGER REFERENCES da4.movies(movie_id),
    searched_at TIMESTAMPTZ DEFAULT NOW(),
    is_deleted BOOLEAN DEFAULT FALSE
);

-- 8. Phim yêu thích
CREATE TABLE IF NOT EXISTS da4.favorites (
    user_id BIGINT NOT NULL
        REFERENCES da4.users(user_id)
        ON DELETE CASCADE,
    movie_id INTEGER NOT NULL
        REFERENCES da4.movies(movie_id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, movie_id)
);

-- 9. Đánh giá mới của người dùng website
CREATE TABLE IF NOT EXISTS da4.user_ratings (
    user_id BIGINT NOT NULL
        REFERENCES da4.users(user_id)
        ON DELETE CASCADE,
    movie_id INTEGER NOT NULL
        REFERENCES da4.movies(movie_id),
    rating DOUBLE PRECISION NOT NULL
        CHECK (rating BETWEEN 0.5 AND 5),
    rated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, movie_id)
);

-- 10. Kết quả đánh giá mô hình
CREATE TABLE IF NOT EXISTS da4.model_metrics (
    metric_id BIGSERIAL PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL,
    top_k INTEGER NOT NULL,
    precision_at_k DOUBLE PRECISION,
    recall_at_k DOUBLE PRECISION,
    ndcg_at_k DOUBLE PRECISION,
    hit_rate DOUBLE PRECISION,
    coverage DOUBLE PRECISION,
    evaluated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Tạo chỉ mục hỗ trợ truy vấn

CREATE INDEX IF NOT EXISTS idx_movies_title
ON da4.movies (LOWER(title));

CREATE INDEX IF NOT EXISTS idx_movies_year
ON da4.movies (release_year);

CREATE INDEX IF NOT EXISTS idx_movies_rating
ON da4.movies (average_rating DESC);

CREATE INDEX IF NOT EXISTS idx_ratings_movie
ON da4.ratings (movie_id);

CREATE INDEX IF NOT EXISTS idx_tags_movie
ON da4.tags (movie_id);

CREATE INDEX IF NOT EXISTS idx_history_user
ON da4.search_history (user_id, searched_at DESC);

CREATE INDEX IF NOT EXISTS idx_sessions_expiry
ON da4.sessions (expires_at);