"""Compare the area picker with the previous consumer-only answer flow."""

from collections import Counter
import json
from pathlib import Path

from answers import compose_answer
from evaluate_grounding import is_reviewed
from evidence import select_supporting_notes
from hybrid_search import build_retrievers, default_retriever
from law_areas import load_libraries, route_question, select_area_notes
from legal_rag import load_corpus


FIXTURES = Path(__file__).resolve().parent / "tests" / "fixtures"
CASES_PATH = FIXTURES / "law_area_cases.json"
AREA_AUDIT_PATH = FIXTURES / "additional_law_claim_review.json"


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    review = {}
    for path in (FIXTURES / "claim_support_review.json", AREA_AUDIT_PATH):
        review.update(json.loads(path.read_text(encoding="utf-8"))["claims"])
    libraries, catalog = load_libraries()
    retrievers = build_retrievers(libraries)
    consumer_baseline = default_retriever(load_corpus())
    correct = Counter()
    totals = Counter()
    misses = []
    audited = rendered_count = 0
    for case in cases:
        question = case["question"]
        expected = set(case["claims"])
        original = consumer_baseline.search(question)
        prior_answer = compose_answer(question, select_supporting_notes(question, original), catalog, use_model=False)

        selected = route_question(question, case["area"]).area
        evidence = select_area_notes(question, retrievers[selected].search(question), selected) if selected else []
        answer = compose_answer(question, evidence, catalog, use_model=False)
        actual = {claim.claim_id for claim in answer}
        citations_ok = all(is_reviewed(claim, review) for claim in answer)
        audited += sum(is_reviewed(claim, review) for claim in answer)
        rendered_count += len(answer)

        expected_area = case.get("resolved_area", case["area"])
        right_area = selected == expected_area
        group = "new_area" if expected and expected_area != "consumer" else "consumer" if expected else "declined"
        totals[group] += 1
        correct["previous", group] += {claim.claim_id for claim in prior_answer} == expected
        correct["expanded", group] += right_area and expected == actual and citations_ok
        if not right_area or expected != actual or not citations_ok:
            misses.append(f"{question} | expected {sorted(expected)} | got {sorted(actual)} | area {selected}")

    print(f"{sum(len(notes) for notes in libraries.values())} source notes across {len(libraries)} areas; {len(cases)} questions")
    print(f"{'Check':<40} {'Consumer-only':>13} {'Current':>9}")
    for label, group in (
        ("Correct claims outside consumer law", "new_area"),
        ("Correct claims for consumer questions", "consumer"),
        ("Decline or clarify when appropriate", "declined"),
    ):
        before, after = (f"{correct[mode, group]}/{totals[group]}" for mode in ("previous", "expanded"))
        print(f"{label:<40} {before:>13} {after:>9}")
    print(f"Claims matching an official citation review: {audited}/{rendered_count}")
    for miss in misses:
        print(miss)
    if misses:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
