"""Shared TF-IDF features for retrieval and supervised classification."""

import math
import re
from collections import Counter
from collections.abc import Iterable


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "please",
    "the", "this", "to", "what", "when", "where", "which", "who", "why", "with", "you",
}


class TfidfVectorizer:
    def __init__(self, texts: Iterable[str]):
        document_frequency: Counter[str] = Counter()
        document_count = 0
        for text in texts:
            document_frequency.update(self._term_counts(text).keys())
            document_count += 1
        self.idf = {
            term: math.log((1 + document_count) / (1 + frequency)) + 1.0
            for term, frequency in document_frequency.items()
        }

    @staticmethod
    def _term_counts(text: str) -> Counter[str]:
        tokens = [
            token for token in re.findall(r"[a-z0-9]+", text.lower())
            if token not in STOP_WORDS
        ]
        terms = tokens + [f"{left} {right}" for left, right in zip(tokens, tokens[1:])]
        return Counter(terms)

    def transform(self, text: str) -> dict[str, float]:
        weights = {
            term: (1.0 + math.log(count)) * self.idf[term]
            for term, count in self._term_counts(text).items()
            if term in self.idf
        }
        norm = math.sqrt(sum(weight * weight for weight in weights.values()))
        return {term: weight / norm for term, weight in weights.items()} if norm else {}
