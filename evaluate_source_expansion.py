"""Compare the five-note assistant with the expanded official source library."""

from collections import Counter
import json
from pathlib import Path

from embeddings import StaticTextEmbedder
from evidence import select_supporting_notes
from hybrid_search import EmbeddingRetriever, HybridRetriever
from legal_rag import DEFAULT_CORPUS, TfidfRetriever, load_corpus


FIXTURE = Path(__file__).resolve().parent / "tests" / "fixtures" / "source_expansion_test.json"


def main() -> None:
    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))
    try:
        embedder = StaticTextEmbedder()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Run py embeddings.py before evaluation. {exc}") from exc
    original = load_corpus(DEFAULT_CORPUS)
    expanded = load_corpus()
    totals = Counter(row["kind"] for row in rows)

    print(f"Source notes: {len(original)} before, {len(expanded)} after | Questions: {len(rows)}")
    results = []
    for library, use_expanded_rules in ((original, False), (expanded, True)):
        retriever = HybridRetriever(TfidfRetriever(library), EmbeddingRetriever(library, embedder))
        passed = Counter()
        misses = []
        for row in rows:
            question = row["question"]
            category = row["kind"]
            expected = set(row["sources"])
            notes = select_supporting_notes(question, retriever.search(question), expanded=use_expanded_rules)
            actual = {passage.id for passage, _ in notes}
            matched_expectation = expected <= actual if expected else not actual
            if matched_expectation:
                passed[category] += 1
            else:
                misses.append((question, expected, actual))
        results.append(passed)

    print(f"{'Metric':<38} {'Previous':>9} {'Expanded':>9}")
    for label, category in (
        ("New topics with all expected notes", "added"),
        ("Existing topics with expected notes", "existing"),
        ("Unsupported questions declined", "unsupported"),
    ):
        before, after = (f"{counts[category]}/{totals[category]}" for counts in results)
        print(f"{label:<38} {before:>9} {after:>9}")

    if misses:
        print("\nMisses with the expanded library")
        for question, expected, actual in misses:
            print(f"  {question}\n    expected: {sorted(expected)} | selected: {sorted(actual)}")


if __name__ == "__main__":
    main()
