"""Report topic classifier performance on examples held out of training."""

from collections import Counter
from pathlib import Path

from query_classifier import TOPICS, TRAINING_DATA, QueryClassifier, load_examples


TEST_DATA = Path(__file__).resolve().parent / "tests" / "fixtures" / "query_topics_test.json"


def main() -> None:
    training = load_examples(TRAINING_DATA)
    held_out = load_examples(TEST_DATA)
    model = QueryClassifier(training)
    outcomes = [(question, expected, model.predict(question)) for question, expected in held_out]
    confusion = Counter((expected, predicted) for _, expected, predicted in outcomes)
    correct = sum(confusion[label, label] for label in TOPICS)
    most_common, _ = Counter(label for _, label in training).most_common(1)[0]
    baseline_correct = sum(expected == most_common for _, expected in held_out)

    print(f"Training examples: {len(training)} | Held-out examples: {len(held_out)}")
    print(f"Accuracy: {correct}/{len(held_out)} ({correct / len(held_out):.1%})")
    print(f"Most-frequent-label baseline: {baseline_correct / len(held_out):.1%}")
    print(f"{'Topic':<18} {'Precision':>9} {'Recall':>9} {'F1':>9} {'Support':>9}")
    f1_scores = []
    for label in TOPICS:
        true_positives = confusion[label, label]
        predicted = sum(confusion[actual, label] for actual in TOPICS)
        support = sum(confusion[label, guess] for guess in TOPICS)
        precision = true_positives / predicted if predicted else 0.0
        recall = true_positives / support
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1_scores.append(f1)
        print(f"{label:<18} {precision:>9.2f} {recall:>9.2f} {f1:>9.2f} {support:>9}")
    print(f"Macro F1: {sum(f1_scores) / len(f1_scores):.2f}")
    print("\nMisclassified examples")
    for question, expected, predicted in outcomes:
        if expected != predicted:
            print(f"  {expected} -> {predicted}: {question}")


if __name__ == "__main__":
    main()
