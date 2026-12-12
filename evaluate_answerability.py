"""Compare evidence selection with the previous return-any-match behavior."""

from argparse import ArgumentParser
import json
from pathlib import Path

from embeddings import StaticTextEmbedder
from evidence import select_supporting_notes
from hybrid_search import EmbeddingRetriever, HybridRetriever
from legal_rag import DEFAULT_CORPUS, TfidfRetriever, load_corpus


FIXTURE = Path(__file__).resolve().parent / "tests" / "fixtures" / "answerability_test.json"


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("fixture", nargs="?", type=Path, default=FIXTURE)
    args = parser.parse_args()
    rows = json.loads(args.fixture.read_text(encoding="utf-8"))
    passages = load_corpus(DEFAULT_CORPUS)
    try:
        embedder = StaticTextEmbedder()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Run py embeddings.py before evaluation. {exc}") from exc
    retriever = HybridRetriever(TfidfRetriever(passages), EmbeddingRetriever(passages, embedder))

    supported = unsupported = 0
    kept, complete, abstained = [0, 0], [0, 0], [0, 0]
    failures = []
    for row in rows:
        question = row["question"]
        expected = set(row["sources"])
        supported += bool(expected)
        unsupported += not expected
        candidates = retriever.search(question)
        selected = select_supporting_notes(question, candidates, expanded=False)
        for index, results in enumerate((candidates, selected)):
            source_ids = {passage.id for passage, _ in results}
            if expected:
                kept[index] += bool(source_ids)
                complete[index] += expected <= source_ids
            else:
                abstained[index] += not source_ids

        selected_ids = {passage.id for passage, _ in selected}
        if (expected and not expected <= selected_ids) or (not expected and selected_ids):
            failures.append((question, expected, selected_ids))

    print(f"Questions: {len(rows)} ({supported} supported, {unsupported} unsupported)")
    print(f"{'Metric':<40} {'Previous':>9} {'New':>9}")
    for label, counts, denominator in (
        ("Supported questions given source notes", kept, supported),
        ("Supported with all expected sources", complete, supported),
        ("Unsupported questions declined", abstained, unsupported),
    ):
        before, after = (f"{count}/{denominator}" for count in counts)
        print(f"{label:<40} {before:>9} {after:>9}")

    if failures:
        print("\nRemaining misses (expected and selected source IDs)")
        for question, expected, selected in failures:
            print(f"  {question}\n    expected: {sorted(expected)} | selected: {sorted(selected)}")
    else:
        print("\nThe new check met all expected outcomes in this fixture.")


if __name__ == "__main__":
    main()
