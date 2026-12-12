import unittest

from evidence import select_supporting_notes
from legal_rag import DEFAULT_CORPUS, load_corpus


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidates = [(passage, 0.80) for passage in load_corpus(DEFAULT_CORPUS)]

    def selected_ids(self, question):
        return [passage.id for passage, _ in select_supporting_notes(question, self.candidates, expanded=False)]

    def test_close_but_incomplete_matches_are_rejected(self):
        for question in (
            "What is the filing fee under Section 35?",
            "Can the commission force the seller to repair my phone?",
            "Who can file a complaint under Section 38?",
            "What do sections 35 and 38 say about complaints?",
            "Can I file a complaint, and what is the deadline?",
        ):
            with self.subTest(question=question):
                self.assertEqual(self.selected_ids(question), [])

    def test_covered_questions_keep_the_matching_notes(self):
        examples = {
            "Who can file a complaint under Section 35?": ["cp-act-s35"],
            "Is there an index of Consumer Protection Acts and Rules?": ["consumer-affairs-rules"],
            "What do sections 2 (6) and 2(9) say?": ["cp-act-s2-complaint", "cp-act-s2-rights"],
            "Who may file with the District Commission, and is there a toll-free helpline?": [
                "cp-act-s35", "consumer-affairs-nch"
            ],
        }
        for question, expected in examples.items():
            with self.subTest(question=question):
                self.assertEqual(self.selected_ids(question), expected)

    def test_evidence_is_required_even_if_the_question_names_a_covered_section(self):
        candidates = [item for item in self.candidates if item[0].id != "cp-act-s35"]
        self.assertEqual(select_supporting_notes("What does Section 35 say?", candidates), [])


class ExpandedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidates = [(passage, 0.80) for passage in load_corpus()]

    def test_new_coverage_requires_the_new_note(self):
        question = "Can I use email to send the Consumer Helpline a grievance?"
        wrong_notes = [item for item in self.candidates if item[0].id != "consumer-affairs-nch-digital"]
        self.assertEqual(select_supporting_notes(question, wrong_notes), [])
        self.assertEqual(
            [passage.id for passage, _ in select_supporting_notes(question, self.candidates)],
            ["consumer-affairs-nch-digital"],
        )

    def test_new_sources_do_not_supply_case_specific_or_unindexed_details(self):
        for question in (
            "What do I have to attach when filing a complaint online?",
            "What exact compensation amount will the District Commission award me?",
            "Can I get an online refund just because I changed my mind?",
            "What is the consumer complaint deadline, and which forms do I need to attach?",
        ):
            with self.subTest(question=question):
                self.assertEqual(select_supporting_notes(question, self.candidates), [])
