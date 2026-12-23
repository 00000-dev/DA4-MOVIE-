"""Nạp lần đầu vào 4 bảng trống thuộc schema da4."""
import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED = (9742, 100836, 3683, 45380)


def timestamp(row):
    return datetime.fromtimestamp(int(row['timestamp']), timezone.utc)


def prepare():
    with zipfile.ZipFile(ROOT / 'ml.zip') as z:
        def read(name):
            with z.open(f'ml-latest-small/{name}.csv') as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig'))
        links = {r['movieId']: r for r in read('links')}
        counts, sums = Counter(), Counter()
        ratings = []
        for r in read('ratings'):
            i = r['movieId']
            score = float(r['rating'])
            counts[i] += 1
            sums[i] += score
            ratings.append((int(r['userId']), int(i), score, timestamp(r)))
        tags = [(int(r['userId']), int(r['movieId']), r['tag'], timestamp(r))
                for r in read('tags')]
        model = json.loads((ROOT / 'model.json').read_text(encoding='utf-8-sig'))
        movies, pairs = [], []
        for r in read('movies'):
            i, title = r['movieId'], r['title']
            m = model[i]
            if m['title'] != title or m['count'] != counts[i]:
                raise ValueError('Sai du lieu phim ' + i)
            year = re.search(r'\((\d{4})\)\s*$', title)
            link = links[i]
            movies.append((int(i), title, int(year[1]) if year else None,
                           m['genres'], link['imdbId'] or None,
                           int(link['tmdbId']) if link['tmdbId'] else None,
                           sums[i] / counts[i] if counts[i] else 0, counts[i]))
            for rank, (other, score) in enumerate(m['top'], 1):
                pairs.append((int(i), int(other), score, rank))
    rows = (movies, ratings, tags, pairs)
    if tuple(map(len, rows)) != EXPECTED:
        raise ValueError('So dong khac ban MovieLens DA4. Dung nap.')
    return rows


def load(rows):
    from database import get_connection
    commands = [
        'COPY da4.movies (movie_id,title,release_year,genres,imdb_id,tmdb_id,average_rating,rating_count) FROM STDIN',
        'COPY da4.ratings (movielens_user_id,movie_id,rating,rated_at) FROM STDIN',
        'COPY da4.tags (movielens_user_id,movie_id,tag,tagged_at) FROM STDIN',
        'COPY da4.similarities (movie_id,similar_movie_id,similarity,rank_position) FROM STDIN'
    ]
    check = """SELECT (SELECT count(*) FROM da4.movies),
                      (SELECT count(*) FROM da4.ratings),
                      (SELECT count(*) FROM da4.tags),
                      (SELECT count(*) FROM da4.similarities)"""
    with get_connection() as conn, conn.transaction(), conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        if cur.fetchone()[0] != 'da2_68uo':
            raise RuntimeError('Sai database. Kiem tra DATABASE_URL.')
        cur.execute("SET LOCAL lock_timeout = '10s'")
        cur.execute("""LOCK TABLE da4.movies, da4.ratings, da4.tags,
                       da4.similarities IN SHARE ROW EXCLUSIVE MODE""")
        cur.execute(check)
        before = cur.fetchone()
        if any(before):
            print('Da co du lieu, bo qua ca 4 bang. So dong:', before)
            return
        for command, batch in zip(commands, rows):
            print('Dang nap', command.split()[1], len(batch), flush=True)
            with cur.copy(command) as copy:
                for row in batch:
                    copy.write_row(row)
        cur.execute(check)
        if cur.fetchone() != EXPECTED:
            raise RuntimeError('Sai so dong, huy giao dich.')
    print('DA NAP THANH CONG:', EXPECTED)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='Chi kiem tra tep cuc bo')
    args = parser.parse_args()
    rows = prepare()
    print('movies, ratings, tags, similarities:', tuple(map(len, rows)))
    if not args.check:
        load(rows)
