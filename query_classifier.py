"""Train a small multiclass logistic regression to label chat questions."""

import json
import math
from collections import Counter
from pathlib import Path

from text_features import TfidfVectorizer


TRAINING_DATA = Path(__file__).resolve().parent / "data" / "query_topics_train.json"
TOPICS = {
    "refunds": "Refunds and returns",
    "defective_goods": "Defective goods",
    "misleading_ads": "Misleading advertisements",
    "filing": "Complaint filing",
    "helpline": "Consumer helpline",
    "other": "Other or unclear",
}
EPOCHS = 300
LEARNING_RATE = 1.0
L2_PENALTY = 0.004
MIN_MARGIN = 0.05


def load_examples(path: Path) -> list[tuple[str, str]]:
    """Load label-to-questions data and reject blank or duplicate questions."""
    groups = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(groups, dict) or set(groups) != set(TOPICS):
        raise ValueError(f"{path.name} must contain each supported topic")
    examples = []
    seen = set()
    for topic, questions in groups.items():
        if not isinstance(questions, list) or not questions:
            raise ValueError(f"{path.name} needs examples for {topic}")
        for question in questions:
            if not isinstance(question, str) or not question.strip():
                raise ValueError(f"Blank or invalid question for {topic} in {path.name}")
            normalized = " ".join(question.casefold().split())
            if normalized in seen:
                raise ValueError(f"Duplicate question in {path.name}: {question}")
            seen.add(normalized)
            examples.append((question, topic))
    return examples


class QueryClassifier:
    def __init__(self, examples: list[tuple[str, str]]):
        if {topic for _, topic in examples} != set(TOPICS):
            raise ValueError("Training requires examples for every topic")
        self.labels = tuple(TOPICS)
        self.vectorizer = TfidfVectorizer(question for question, _ in examples)
        self.weights: list[dict[str, float]] = [dict.fromkeys(self.vectorizer.idf, 0.0) for _ in self.labels]
        self.biases = [0.0] * len(self.labels)
        samples = [
            (self.vectorizer.transform(question), self.labels.index(label))
            for question, label in examples
        ]
        self._fit(samples)

    def _probabilities(self, features: dict[str, float]) -> list[float]:
        logits = [
            bias + sum(weights[term] * value for term, value in features.items())
            for bias, weights in zip(self.biases, self.weights)
        ]
        peak = max(logits)
        exponentials = [math.exp(logit - peak) for logit in logits]
        total = sum(exponentials)
        return [value / total for value in exponentials]

    def _fit(self, samples: list[tuple[dict[str, float], int]]) -> None:
        step = LEARNING_RATE / len(samples)
        shrink = 1.0 - LEARNING_RATE * L2_PENALTY
        for _ in range(EPOCHS):
            weight_gradients: list[Counter[str]] = [Counter() for _ in self.labels]
            bias_gradients = [0.0] * len(self.labels)
            for features, target in samples:
                for index, probability in enumerate(self._probabilities(features)):
                    error = probability - int(index == target)
                    bias_gradients[index] += error
                    for term, value in features.items():
                        weight_gradients[index][term] += error * value

            for index, weights in enumerate(self.weights):
                self.biases[index] -= step * bias_gradients[index]
                for term in weights:
                    weights[term] = shrink * weights[term] - step * weight_gradients[index][term]

    def predict(self, question: str) -> str:
        features = self.vectorizer.transform(question)
        if not features:
            return "other"
        scores = sorted(zip(self._probabilities(features), self.labels), reverse=True)
        if scores[0][0] - scores[1][0] < MIN_MARGIN:
            return "other"
        return scores[0][1]
