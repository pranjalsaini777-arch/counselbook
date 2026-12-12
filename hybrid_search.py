"""Semantic retrieval and fusion with the original TF-IDF ranking."""

import warnings

from embeddings import StaticTextEmbedder
from legal_rag import Passage, TfidfRetriever

SEMANTIC_MIN_SCORE = 0.52
SEMANTIC_MIN_LEAD = 0.05


class EmbeddingRetriever:
    def __init__(self, passages: list[Passage], embedder: StaticTextEmbedder):
        self.passages = passages
        self.embedder = embedder
        self.document_vectors = [embedder.embed(f"{p.section}. {p.text}") for p in passages]

    def search(self, query: str, top_k: int = 4) -> list[tuple[Passage, float]]:
        if top_k < 1:
            return []
        vector = self.embedder.embed(query)
        if not vector:
            return []
        scored = [
            (passage, sum(left * right for left, right in zip(vector, document)))
            for passage, document in zip(self.passages, self.document_vectors)
            if document
        ]
        scored.sort(key=lambda result: result[1], reverse=True)
        return scored[:top_k]


class HybridRetriever:
    """Rerank keyword matches and recover clear semantic matches when needed."""

    def __init__(self, lexical: TfidfRetriever, semantic: EmbeddingRetriever):
        self.lexical = lexical
        self.semantic = semantic

    def search(self, query: str, top_k: int = 4) -> list[tuple[Passage, float]]:
        if top_k < 1:
            return []
        candidates = len(self.lexical.passages)
        lexical_ranking = self.lexical.search(query, top_k=candidates)
        semantic_ranking = self.semantic.search(query, top_k=candidates)

        if not lexical_ranking:
            if not semantic_ranking:
                return []
            best = semantic_ranking[0]
            runner_up = semantic_ranking[1][1] if len(semantic_ranking) > 1 else 0.0
            if best[1] >= SEMANTIC_MIN_SCORE and best[1] - runner_up >= SEMANTIC_MIN_LEAD:
                return [best]
            return []

        semantic_scores = dict(semantic_ranking)
        scored = [
            (passage, 0.75 * lexical + 0.25 * max(0.0, semantic_scores.get(passage, 0.0)))
            for passage, lexical in lexical_ranking
        ]
        scored.sort(key=lambda result: result[1], reverse=True)
        return scored[:top_k]


def default_retriever(passages: list[Passage]) -> TfidfRetriever | HybridRetriever:
    return build_retrievers({"default": passages})["default"]


def build_retrievers(libraries: dict[str, list[Passage]]) -> dict[str, TfidfRetriever | HybridRetriever]:
    """Load the embedding weights once and index each library independently."""
    lexical = {area: TfidfRetriever(passages) for area, passages in libraries.items()}
    try:
        embedder = StaticTextEmbedder()
    except (OSError, ValueError) as exc:
        warnings.warn(f"Embeddings unavailable ({exc}). Using TF-IDF. Run py embeddings.py to restore hybrid search.", stacklevel=2)
        return lexical
    return {
        area: HybridRetriever(lexical[area], EmbeddingRetriever(passages, embedder))
        for area, passages in libraries.items()
    }
