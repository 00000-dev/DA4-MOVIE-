import csv, io, zipfile, json, urllib.request
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.sparse import csr_matrix

archive = Path('ml.zip')
if not archive.exists():
    urllib.request.urlretrieve('https://files.grouplens.org/datasets/movielens/ml-latest-small.zip', archive)

def read(name):
    with zipfile.ZipFile(archive) as z:
        return list(csv.DictReader(io.StringIO(z.read('ml-latest-small/'+name+'.csv').decode('utf8'))))

movies = read('movies')
ratings = read('ratings')
counts = Counter(r['movieId'] for r in ratings)
ids = {i:j for j,i in enumerate(i for i in counts if counts[i]>=10)}
rows = [r for r in ratings if r['movieId'] in ids]
matrix = csr_matrix(([float(r['rating']) for r in rows],
                    ([ids[r['movieId']] for r in rows],[int(r['userId']) for r in rows])))
norm = np.sqrt(matrix.multiply(matrix).sum(axis=1)).A1
unit = matrix.multiply((1/norm)[:,None]).tocsr()
scores = (unit @ unit.T).toarray()
np.fill_diagonal(scores,0)
keys = list(ids)
catalog = {}
for m in movies:
    i = m['movieId']
    top = []
    if i in ids:
        s = scores[ids[i]]
        top = [[keys[j],round(float(s[j]),5)] for j in np.argsort(-s)[:20] if s[j]>0]
    catalog[i] = dict(title=m['title'],genres=m['genres'].replace('|',' · '),count=counts[i],top=top)
print(len(movies),len(ratings),len(ids),sum(len(m['top']) for m in catalog.values()))
Path('model.json').write_text(json.dumps(catalog,ensure_ascii=False),encoding='utf8')
