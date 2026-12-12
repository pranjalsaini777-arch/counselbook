"""Check answer relevance and verify that emitted claims match the source review."""

from collections import Counter
import hashlib
import json
from pathlib import Path

from answers import CitedClaim, compose_answer, load_claims
from embeddings import StaticTextEmbedder
from evidence import select_supporting_notes
from hybrid_search import EmbeddingRetriever, HybridRetriever
from legal_rag import TfidfRetriever, load_corpus


FIXTURES = Path(__file__).resolve().parent / "tests" / "fixtures"
CASES_PATH = FIXTURES / "grounding_cases.json"
REVIEW_PATH = FIXTURES / "claim_support_review.json"


def claim_signature(source_id: str, url: str, locator: str, text: str) -> str:
    """Bind the exact reviewed statement to its official URL and pinpoint."""
    payload = json.dumps([source_id, url, locator, text], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def is_reviewed(claim: CitedClaim, review: dict) -> bool:
    entry = review.get(claim.claim_id)
    citation = claim.citation
    signature = claim_signature(citation.source_id, citation.url, citation.locator, claim.text)
    return bool(entry and entry["support"] and entry["sha256"] == signature)


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    review = json.loads(REVIEW_PATH.read_text(encoding="utf-8"))["claims"]
    passages = load_corpus()
    catalog = load_claims(passages)
    try:
        embedder = StaticTextEmbedder()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Run py embeddings.py before evaluation. {exc}") from exc
    retriever = HybridRetriever(TfidfRetriever(passages), EmbeddingRetriever(passages, embedder))

    total, passed = Counter(), Counter()
    verified_count = claim_count = 0
    unique_rendered = set()
    failures = []
    for case in cases:
        question = case["question"]
        expected = set(case["expected"])
        kind = "answerable" if expected else "unsupported"
        total[kind] += 1
        evidence = select_supporting_notes(question, retriever.search(question))
        written = compose_answer(question, evidence, catalog, use_model=False)
        actual = {claim.claim_id for claim in written}
        unique_rendered.update(actual)
        verified = [is_reviewed(claim, review) for claim in written]
        verified_count += sum(verified)
        claim_count += len(written)
        if expected == actual and all(verified):
            passed[kind] += 1
        else:
            failures.append((question, sorted(expected - actual), sorted(actual - expected)))

    print(f"Answerable questions with exactly the expected claims: {passed['answerable']}/{total['answerable']}")
    print(f"Unsupported questions declined: {passed['unsupported']}/{total['unsupported']}")
    print(f"Emitted claims matching their reviewed official citation: {verified_count}/{claim_count}")
    print(f"Unique reviewed claims exercised: {len(unique_rendered & review.keys())}/{len(review)}")
    if failures:
        for question, missing, extra in failures:
            print(f"  {question}\n    Missing: {missing} | Extra: {extra}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
