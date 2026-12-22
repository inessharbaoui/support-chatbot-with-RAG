"""Keyword search (BM25) and rank fusion, without extra dependencies."""
import math, re
from collections import Counter

STOP = set("a an and are as at be but by can do does for from how i if in is it my of on or the this to was what when where why will with you your".split())


def tokens(text):
    return [w.rstrip("s") if len(w) > 3 else w
            for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.docs = [Counter(tokens(t)) for t in texts]
        self.size = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.size) / max(len(self.size), 1)
        df = Counter(w for d in self.docs for w in d)
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.k1, self.b = k1, b

    def search(self, query, k):
        words = set(tokens(query))
        scores = []
        for i, d in enumerate(self.docs):
            norm = self.k1 * (1 - self.b + self.b * self.size[i] / self.avg)
            s = sum(self.idf[w] * d[w] * (self.k1 + 1) / (d[w] + norm) for w in words if w in d)
            if s > 0:
                scores.append((s, i))
        return [i for _, i in sorted(scores, reverse=True)[:k]]


def fuse(*rankings, k=60):
    """Reciprocal rank fusion of several ranked id lists."""
    total = Counter()
    for ranking in rankings:
        for rank, i in enumerate(ranking):
            total[i] += 1 / (k + rank + 1)
    return [i for i, _ in total.most_common()]
