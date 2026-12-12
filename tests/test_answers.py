from dataclasses import replace
from io import BytesIO
import json
import unittest
from unittest.mock import patch

from answers import compose_answer, format_answer, load_claims
from evaluate_grounding import CASES_PATH, REVIEW_PATH, is_reviewed
from evidence import select_supporting_notes
from hybrid_search import HybridRetriever, default_retriever
from legal_rag import load_corpus


class AnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.passages = load_corpus()
        cls.catalog = load_claims(cls.passages)
        cls.review = json.loads(REVIEW_PATH.read_text(encoding="utf-8"))["claims"]
        cls.deadline_evidence = [(passage, 0.8) for passage in cls.passages if passage.id == "cp-act-s69-limitation"]

    def test_entire_claim_library_has_review_records(self):
        authored = {claim.id for claims in self.catalog.values() for claim in claims}
        self.assertEqual(authored, self.review.keys())
        for passage in self.passages:
            for claim in self.catalog[passage.id]:
                question = _FOCUS_EXAMPLES.get(claim.id, "")
                rendered = compose_answer(question, [(passage, 0.8)], self.catalog, use_model=False)
                with self.subTest(claim=claim.id):
                    self.assertIn(claim.id, {item.claim_id for item in rendered})
                    self.assertTrue(all(is_reviewed(item, self.review) for item in rendered))

    def test_audit_rejects_changed_wording_or_citation(self):
        claim = compose_answer("What is the deadline?", self.deadline_evidence, self.catalog, use_model=False)[0]
        self.assertTrue(is_reviewed(claim, self.review))
        self.assertFalse(is_reviewed(replace(claim, text=claim.text.replace("two years", "three years")), self.review))
        wrong_citation = replace(claim.citation, locator="Section 35")
        self.assertFalse(is_reviewed(replace(claim, citation=wrong_citation), self.review))

    def _mock_model(self, response):
        payload = {"choices": [{"message": {"content": json.dumps(response)}}]}
        with patch.dict("os.environ", {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "test-model",
            "OPENAI_BASE_URL": "https://example.invalid/v1",
        }):
            with patch("answers.urlopen", return_value=BytesIO(json.dumps(payload).encode())) as request:
                result = compose_answer("What is the deadline?", self.deadline_evidence, self.catalog)
                request.assert_called_once()
        return result

    def test_model_may_reorder_but_its_prose_is_ignored(self):
        claims = self._mock_model({
            "claim_ids": ["deadline-late", "deadline-general"],
            "answer": "You always have three years. https://example.invalid",
        })
        self.assertEqual([claim.claim_id for claim in claims], ["deadline-late", "deadline-general"])
        self.assertNotIn("three years", format_answer(claims))
        self.assertTrue(all(is_reviewed(claim, self.review) for claim in claims))

    def test_model_cannot_add_claims_or_drop_qualifications(self):
        for ids in (["invented-id", "deadline-general"], ["deadline-general"], ["deadline-general"] * 2, [{}]):
            with self.subTest(ids=ids):
                claims = self._mock_model({"claim_ids": ids})
                self.assertEqual([claim.claim_id for claim in claims], ["deadline-general", "deadline-late"])

    def test_grounding_benchmark(self):
        retriever = default_retriever(self.passages)
        if not isinstance(retriever, HybridRetriever):
            self.skipTest("Run py embeddings.py to reproduce the hybrid benchmark")
        cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
        for case in cases:
            question = case["question"]
            with self.subTest(question=question):
                evidence = select_supporting_notes(question, retriever.search(question))
                answer = compose_answer(question, evidence, self.catalog, use_model=False)
                self.assertEqual({claim.claim_id for claim in answer}, set(case["expected"]))
                self.assertTrue(all(is_reviewed(claim, self.review) for claim in answer))


_FOCUS_EXAMPLES = {"nch-callback": "callback"}
