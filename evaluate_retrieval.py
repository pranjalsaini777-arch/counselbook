"""Compare the original and hybrid retrievers on the same labeled questions."""

from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import mean

from embeddings import StaticTextEmbedder
from hybrid_search import EmbeddingRetriever, HybridRetriever
from legal_rag import DEFAULT_CORPUS, TfidfRetriever, load_corpus


FIXTURE = Path(__file__).resolve().parent / "tests" / "fixtures" / "retrieval_test.json"


def compare(rows, lexical: TfidfRetriever, hybrid: HybridRetriever) -> None:
    methods = {"TF-IDF": lexical, "Hybrid": hybrid}
    ranked = {
        name: [[passage.id for passage, _ in retriever.search(row["question"], 3)] for row in rows]
        for name, retriever in methods.items()
    }

    print(f"Corpus passages: {len(lexical.passages)} | Questions: {len(rows)} | Top k: 3")
    print(f"{'Metric':<33} {'TF-IDF':>13} {'Hybrid':>13}")
    for group in ("all", "reference", "paraphrase", "multiple"):
        indices = [i for i, row in enumerate(rows) if row["sources"] and (group == "all" or row["kind"] == group)]
        if not indices:
            continue
        values = []
        for rankings in ranked.values():
            first = sum(bool(rankings[i]) and rankings[i][0] in rows[i]["sources"] for i in indices)
            values.append(f"{first}/{len(indices)}")
        print(f"{'Top-1 hit (' + group + ')':<33} {values[0]:>13} {values[1]:>13}")

    answerable = [i for i, row in enumerate(rows) if row["sources"]]
    unsupported = [i for i, row in enumerate(rows) if not row["sources"]]
    recall, precision, abstentions = [], [], []
    for rankings in ranked.values():
        hits = [len(set(rankings[i]) & set(rows[i]["sources"])) for i in answerable]
        recall.append(f"{mean(hit / len(rows[i]['sources']) for i, hit in zip(answerable, hits)):.1%}")
        returned = sum(len(rankings[i]) for i in answerable)
        precision.append(f"{sum(hits) / returned if returned else 0.0:.1%}")
        abstentions.append(f"{sum(not rankings[i] for i in unsupported)}/{len(unsupported)}")

    print(f"{'Mean recall in top 3':<33} {recall[0]:>13} {recall[1]:>13}")
    print(f"{'Precision among returned*':<33} {precision[0]:>13} {precision[1]:>13}")
    print(f"{'No results on unsupported':<33} {abstentions[0]:>13} {abstentions[1]:>13}")
    print("*Up to 3 sources per answerable question.")

    print("\nTop match or abstention changes")
    for row, baseline, enhanced in zip(rows, ranked["TF-IDF"], ranked["Hybrid"]):
        baseline_first = baseline[0] if baseline else "(none)"
        enhanced_first = enhanced[0] if enhanced else "(none)"
        if baseline_first != enhanced_first:
            expected = ", ".join(row["sources"]) or "(none)"
            print(f"  {row['question']}\n    {baseline_first} -> {enhanced_first} | expected: {expected}")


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
    baseline = TfidfRetriever(passages)
    compare(rows, baseline, HybridRetriever(baseline, EmbeddingRetriever(passages, embedder)))


if __name__ == "__main__":
    main()
