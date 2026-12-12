import json
import unittest

from answers import Citation, CitedClaim, compose_answer
from evaluate_grounding import is_reviewed
from evaluate_law_areas import AREA_AUDIT_PATH, CASES_PATH
from hybrid_search import HybridRetriever, build_retrievers
from law_areas import load_libraries, route_question, select_area_notes
from legal_rag import load_corpus


class LawAreaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.libraries, cls.catalog = load_libraries()
        cls.retrievers = build_retrievers(cls.libraries)

    def test_multiple_signals_or_no_signal_prompt_for_an_area(self):
        for question in ("How do I appeal?", "Can I use RTI to request my traffic challan?"):
            with self.subTest(question=question):
                routed = route_question(question, "auto")
                self.assertIsNone(routed.area)
                self.assertTrue(routed.message)

    def test_explicit_area_filters_out_sources_from_other_libraries(self):
        question = "Can I get a free copy of the FIR?"
        criminal = [(source, 0.90) for source in self.libraries["criminal"]]
        self.assertEqual(select_area_notes(question, criminal, "traffic"), [])
        self.assertEqual(route_question(question, "traffic").area, "traffic")

    def test_every_added_claim_matches_its_reviewed_official_source(self):
        review = json.loads(AREA_AUDIT_PATH.read_text(encoding="utf-8"))["claims"]
        seen = set()
        original_sources = {passage.id for passage in load_corpus()}
        for passages in self.libraries.values():
            for passage in passages:
                if passage.id in original_sources:
                    continue
                for claim in self.catalog[passage.id]:
                    supported = CitedClaim(claim.id, claim.text, Citation(
                        1, passage.id, passage.title, claim.locator, passage.source_url,
                    ))
                    with self.subTest(claim=claim.id):
                        self.assertNotIn(claim.id, seen)
                        self.assertTrue(is_reviewed(supported, review))
                    seen.add(claim.id)
        self.assertEqual(seen, review.keys())

    def test_area_benchmark_uses_expected_claims_with_hybrid_search(self):
        if not isinstance(self.retrievers["traffic"], HybridRetriever):
            self.skipTest("Run py embeddings.py for the hybrid benchmark")
        cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
        for case in cases:
            question = case["question"]
            with self.subTest(case=case):
                area = route_question(question, case["area"]).area
                self.assertEqual(area, case.get("resolved_area", case["area"]))
                evidence = select_area_notes(question, self.retrievers[area].search(question), area) if area else []
                answer = compose_answer(question, evidence, self.catalog, use_model=False)
                self.assertEqual({claim.claim_id for claim in answer}, set(case["claims"]))
