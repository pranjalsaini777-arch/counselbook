"""Small, testable retrieval and answer helpers for the legal RAG prototype."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from text_features import TfidfVectorizer

ROOT = Path(__file__).resolve().parent
DEFAULT_CORPUS = ROOT / "data" / "consumer_rights.jsonl"
EXPANSION_CORPUS = ROOT / "data" / "consumer_rights_expansion.jsonl"
DEFAULT_MIN_SCORE = 0.035
OFFICIAL_SOURCE_HOSTS = {
    "www.indiacode.nic.in", "upload.indiacode.nic.in", "consumeraffairs.gov.in", "www.pib.gov.in",
    "www.rtionline.gov.in", "copyright.gov.in", "www.copyright.gov.in",
    "www.labour.gov.in", "maharera.maharashtra.gov.in", "rtionline.gov.in",
    "dopt.gov.in", "sic.maharashtra.gov.in", "webapi.sci.gov.in", "nalsa.gov.in",
}


@dataclass(frozen=True)
class Passage:
    id: str
    title: str
    document_type: str
    section: str
    jurisdiction: str
    text: str
    source_url: str
    checked_date: str
    area: str = "consumer"


def load_corpus(path: Path | None = None) -> list[Passage]:
    """Load the full library by default, or one named corpus for comparisons."""
    paths = (DEFAULT_CORPUS, EXPANSION_CORPUS) if path is None else (path,)
    passages = [passage for source in paths for passage in _load_corpus_file(source)]
    if len({passage.id for passage in passages}) != len(passages):
        raise ValueError("Duplicate source note ID in the corpus")
    return passages


def _load_corpus_file(path: Path) -> list[Passage]:
    """Load validated JSONL passages from the local starter corpus."""
    passages: list[Passage] = []
    with path.open("r", encoding="utf-8") as corpus_file:
        for line_number, line in enumerate(corpus_file, start=1):
            if not line.strip():
                continue
            try:
                row: dict[str, Any] = json.loads(line)
                passage = Passage(**row)
            except (json.JSONDecodeError, TypeError) as exc:
                raise ValueError(f"Invalid corpus entry on line {line_number}: {exc}") from exc
            url = urlparse(passage.source_url)
            if (
                not passage.text.strip()
                or url.scheme != "https"
                or url.hostname not in OFFICIAL_SOURCE_HOSTS
                or url.username is not None
            ):
                raise ValueError(f"Corpus entry on line {line_number} is missing text or an official HTTPS source")
            passages.append(passage)
    if not passages:
        raise ValueError(f"No passages found in {path}")
    return passages


class TfidfRetriever:
    """Transparent lexical retrieval baseline implemented with the Python standard library."""

    def __init__(self, passages: list[Passage], min_score: float = DEFAULT_MIN_SCORE):
        if not passages:
            raise ValueError("At least one passage is required")
        self.passages = passages
        self.min_score = min_score
        texts = [self._search_text(passage) for passage in passages]
        self.vectorizer = TfidfVectorizer(texts)
        self.document_vectors = [self.vectorizer.transform(text) for text in texts]

    @staticmethod
    def _search_text(passage: Passage) -> str:
        return f"{passage.title} {passage.section} {passage.document_type} {passage.jurisdiction} {passage.text}"

    def search(self, query: str, top_k: int = 4) -> list[tuple[Passage, float]]:
        query = query.strip()
        if not query or top_k < 1:
            return []
        query_vector = self.vectorizer.transform(query)
        if not query_vector:
            return []
        scored = [
            (sum(weight * document.get(term, 0.0) for term, weight in query_vector.items()), index)
            for index, document in enumerate(self.document_vectors)
        ]
        ranked_indices = sorted(scored, reverse=True)
        results: list[tuple[Passage, float]] = []
        for score, index in ranked_indices[:top_k]:
            score = float(score)
            if score < self.min_score:
                continue
            results.append((self.passages[index], score))
        return results


def evidence_only_answer(results: list[tuple[Passage, float]]) -> str:
    """Safe no-key fallback: return retrieved notes as evidence, without inference."""
    if not results:
        return (
            "I couldn't find supporting material that answers your question in the current source library. "
            "Try asking about one issue at a time, or check the official sources for more detail."
        )
    excerpts = "\n\n".join(
        f"**{passage.section}**\n{passage.text}"
        for passage, _score in results
    )
    return (
        "I found these relevant source notes. They are summaries, so open the cited official material "
        "to check the full wording and any later rules or amendments.\n\n"
        + excerpts
    )
