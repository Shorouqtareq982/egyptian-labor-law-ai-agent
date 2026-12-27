"""BM25 keyword search. Semantic search can miss an article that uses the exact legal terms."""
import math
import re
from collections import Counter

STOPWORDS = set("من في فى على علي إلى الى عن أن ان او أو ما لا هذا هذه ذلك التي التى الذي الذى مع كل "
                "مادة قانون القانون العمل عمل العامل عامل صاحب".split())


def tokenize(text: str) -> list[str]:
    text = re.sub("[أإآ]", "ا", text).replace("ى", "ي").replace("ة", "ه")
    words = []
    for word in re.findall(r"[\u0621-\u064a]+", text):
        word = re.sub(r"^(وال|بال|كال|فال|لل|ال)(?=\w{3})", "", word)  # light stemming
        words.append(word)
    stop = {w for s in STOPWORDS for w in [re.sub("[أإآ]", "ا", s).replace("ى", "ي").replace("ة", "ه")]}
    return [w for w in words if w not in stop and re.sub(r"^ال", "", w) not in stop]


class BM25:
    def __init__(self, documents, k1: float = 1.5, b: float = 0.75):
        self.documents, self.k1, self.b = documents, k1, b
        self.counts = [Counter(tokenize(d.page_content)) for d in documents]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        frequency = Counter(word for c in self.counts for word in c)
        n = len(documents)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in frequency.items()}

    def search(self, query: str, k: int) -> list:
        words = set(tokenize(query))
        scored = []
        for i, counts in enumerate(self.counts):
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
            score = sum(self.idf[w] * counts[w] * (self.k1 + 1) / (counts[w] + norm)
                        for w in words if w in counts)
            if score:
                scored.append((score, i))
        return [self.documents[i] for _, i in sorted(scored, reverse=True)[:k]]
