import unittest
from collections import Counter
from unittest.mock import patch

from evaluate_classifier import TEST_DATA
from query_classifier import TOPICS, TRAINING_DATA, QueryClassifier, load_examples


class QueryClassifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.training = load_examples(TRAINING_DATA)
        cls.held_out = load_examples(TEST_DATA)
        cls.classifier = QueryClassifier(cls.training)

    def test_split_has_all_topics_and_no_duplicate_questions(self):
        for examples in (self.training, self.held_out):
            self.assertEqual(set(TOPICS), {label for _, label in examples})
        training_questions = {" ".join(question.casefold().split()) for question, _ in self.training}
        test_questions = {" ".join(question.casefold().split()) for question, _ in self.held_out}
        self.assertTrue(training_questions.isdisjoint(test_questions))

    def test_unknown_words_and_blank_queries_are_unclear(self):
        for question in ("quasars magnetohydrodynamics", "   ", "???"):
            with self.subTest(question=question):
                self.assertEqual(self.classifier.predict(question), "other")

    def test_ambiguous_model_scores_are_marked_unclear(self):
        scores = [0.34, 0.33, 0.10, 0.10, 0.08, 0.05]
        with patch.object(self.classifier, "_probabilities", return_value=scores) as predict_scores:
            self.assertEqual(self.classifier.predict("refund"), "other")
            predict_scores.assert_called_once()

    def test_classifier_beats_the_most_frequent_label_on_held_out_examples(self):
        majority_label = Counter(label for _, label in self.training).most_common(1)[0][0]
        majority_correct = sum(label == majority_label for _, label in self.held_out)
        correct = sum(self.classifier.predict(question) == label for question, label in self.held_out)
        self.assertGreater(correct, majority_correct)


if __name__ == "__main__":
    unittest.main()
