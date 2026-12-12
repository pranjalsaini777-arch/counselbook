import json
import unittest
from unittest.mock import patch

from embeddings import FILE_DIGESTS, MODEL_DIR, StaticTextEmbedder
from evaluate_retrieval import FIXTURE
from hybrid_search import EmbeddingRetriever, HybridRetriever, default_retriever
from legal_rag import DEFAULT_CORPUS, TfidfRetriever, load_corpus


class RetrievalFixtureTests(unittest.TestCase):
    def test_evaluation_questions_and_sources_are_valid(self):
        passages = {passage.id for passage in load_corpus()}
        rows = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(len({row["question"].casefold() for row in rows}), len(rows))
        self.assertEqual({row["kind"] for row in rows}, {"reference", "paraphrase", "multiple", "unsupported"})
        for row in rows:
            with self.subTest(question=row["question"]):
                self.assertTrue(set(row["sources"]).issubset(passages))
                self.assertEqual(not row["sources"], row["kind"] == "unsupported")

        for filename in ("retrieval_dev.json", "retrieval_trial.json"):
            dev_rows = json.loads(FIXTURE.with_name(filename).read_text(encoding="utf-8"))
            self.assertTrue({row["question"].casefold() for row in rows}.isdisjoint(
                row["question"].casefold() for row in dev_rows
            ))

    def test_app_has_a_fallback_if_model_files_are_missing(self):
        with patch("hybrid_search.StaticTextEmbedder", side_effect=FileNotFoundError):
            with self.assertWarnsRegex(UserWarning, "Using TF-IDF"):
                retriever = default_retriever(load_corpus())
        self.assertIsInstance(retriever, TfidfRetriever)


@unittest.skipUnless(all((MODEL_DIR / filename).is_file() for filename in FILE_DIGESTS), "Run py embeddings.py")
class LocalEmbeddingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        passages = load_corpus(DEFAULT_CORPUS)
        cls.embedder = StaticTextEmbedder()
        cls.lexical = TfidfRetriever(passages)
        cls.hybrid = HybridRetriever(cls.lexical, EmbeddingRetriever(passages, cls.embedder))

    def test_embedding_dimensions_and_normalization(self):
        vector = self.embedder.embed("consumer complaint")
        self.assertEqual(len(vector), 64)
        self.assertAlmostEqual(sum(weight ** 2 for weight in vector), 1.0)

    def test_hybrid_finds_a_source_without_shared_keywords(self):
        question = "What protections do shoppers have when they buy something unsafe?"
        self.assertEqual(self.lexical.search(question), [])
        self.assertEqual(self.hybrid.search(question)[0][0].id, "cp-act-s2-rights")

    def test_hybrid_keeps_a_filing_section_number_match(self):
        result = self.hybrid.search("What does section 35 say about filing?", top_k=1)
        self.assertEqual([passage.id for passage, _ in result], ["cp-act-s35"])

    def test_hybrid_keeps_an_exact_helpline_number_match(self):
        result = self.hybrid.search("What service can I reach by dialing 1915?", top_k=1)
        self.assertEqual([passage.id for passage, _ in result], ["consumer-affairs-nch"])

    def test_hybrid_returns_no_matches_for_blank_or_unrelated_queries(self):
        for question in ("", "Summarize cloud formation above mountains."):
            with self.subTest(question=question):
                self.assertEqual(self.hybrid.search(question), [])
