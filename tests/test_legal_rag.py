import json
from io import BytesIO
from pathlib import Path
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from app import create_server
from embeddings import FILE_DIGESTS, MODEL_DIR
from legal_rag import DEFAULT_CORPUS, TfidfRetriever, evidence_only_answer, load_corpus


class LegalRagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.passages = load_corpus(DEFAULT_CORPUS)
        cls.retriever = TfidfRetriever(cls.passages)

    def test_corpus_entries_have_sourceable_metadata(self):
        self.assertGreaterEqual(len(self.passages), 4)
        for passage in self.passages:
            self.assertTrue(passage.section)
            self.assertTrue(passage.source_url.startswith("https://"))

    def test_retrieves_complaint_filing_section(self):
        results = self.retriever.search("who may file a complaint before a District Commission", top_k=3)
        self.assertTrue(results)
        self.assertEqual(results[0][0].id, "cp-act-s35")

    def test_retrieves_national_consumer_helpline(self):
        results = self.retriever.search("what government helpline can I contact about a consumer grievance", top_k=3)
        self.assertTrue(results)
        self.assertEqual(results[0][0].id, "consumer-affairs-nch")

    def test_unsupported_question_returns_no_results(self):
        results = self.retriever.search("explain orbital mechanics for a Mars mission", top_k=3)
        self.assertEqual(results, [])
        self.assertIn("couldn't find supporting material", evidence_only_answer(results))

    def test_blank_query_returns_no_results(self):
        self.assertEqual(self.retriever.search("   "), [])


class AppSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_homepage_serves_chat_ui(self):
        with urlopen(self.base_url, timeout=3) as response:
            page = response.read().decode("utf-8")
        self.assertIn("India Legal Information Assistant", page)
        self.assertIn("Ask about Indian law", page)
        self.assertIn("Sample questions", page)
        self.assertIn('<option value="auto">Auto-detect</option>', page)
        self.assertIn('<option value="traffic">Traffic law</option>', page)
        self.assertIn('<option value="criminal">Criminal law and procedure</option>', page)
        self.assertIn("/api/chat", page)
        self.assertIn('aria-label="Ask question"', page)
        self.assertIn('aria-controls="citation-dialog"', page)
        self.assertIn('id="citation-dialog"', page)
        self.assertIn('id="recent-chats"', page)
        self.assertIn("New chat", page)
        self.assertIn('/assets/counselbook.css', page)
        with urlopen(f"{self.base_url}/assets/chat.js", timeout=3) as response:
            script = response.read().decode("utf-8")
        self.assertIn("View sources", script)
        self.assertIn("Browse the official source library", script)

    def test_chat_api_returns_cited_retrieval_results(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": "Who can file a complaint before a District Commission?"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with patch.dict("os.environ", {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}):
            with urlopen(request, timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
        self.assertIn("can file", payload["answer"])
        self.assertTrue(payload["claims"])
        self.assertEqual(payload["claims"][0]["citation"]["number"], 1)
        self.assertEqual(payload["claims"][0]["citation"]["url"], payload["sources"][0]["source_url"])
        self.assertEqual(payload["evidence_status"], "matching_notes")
        self.assertEqual(payload["topic"], {"id": "filing", "label": "Complaint filing"})
        self.assertEqual(payload["sources"][0]["section"], "Section 35 — manner in which complaint shall be made")
        self.assertTrue(payload["sources"][0]["source_url"].startswith("https://"))

    def test_chat_api_abstains_for_unmatched_query(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": "Explain orbital mechanics for a Mars mission"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with patch.dict("os.environ", {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}):
            with urlopen(request, timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["sources"], [])
        self.assertEqual(payload["evidence_status"], "insufficient_evidence")
        self.assertEqual(payload["topic"], {"id": "other", "label": "Other or unclear"})
        self.assertIn("couldn't find supporting material", payload["answer"])

    def test_chat_api_skips_generation_if_related_notes_do_not_answer(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": "What is the filing fee for an appeal from a District Consumer Commission order?"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with patch("app.compose_answer") as generate:
            with urlopen(request, timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
            generate.assert_not_called()
        self.assertEqual(payload["evidence_status"], "insufficient_evidence")
        self.assertEqual(payload["sources"], [])
        self.assertEqual(payload["claims"], [])
        self.assertIn("related source notes", payload["answer"])

    def test_chat_api_cites_new_official_notes(self):
        examples = (
            ("Is the National Consumer Helpline open on Sundays?", "Call centre hours", "national holidays", "consumeraffairs.gov.in"),
            ("What is the deadline to lodge a consumer complaint?", "Section 69", "cause of action", "indiacode.nic.in"),
            ("When does the 2026 e-commerce amendment take effect?", "Commencement date", "1 January 2027", "pib.gov.in"),
        )
        for question, section, detail, official_domain in examples:
            with self.subTest(question=question):
                request = Request(
                    f"{self.base_url}/api/chat",
                    data=json.dumps({"question": question}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with patch.dict("os.environ", {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}):
                    with urlopen(request, timeout=3) as response:
                        payload = json.loads(response.read().decode("utf-8"))
                self.assertEqual(payload["evidence_status"], "matching_notes")
                self.assertTrue(payload["sources"][0]["section"].startswith(section))
                self.assertIn(official_domain, payload["sources"][0]["source_url"])
                self.assertIn(detail, payload["answer"])

    def test_chat_api_keeps_each_claim_tied_to_its_own_source(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": "What phone number is toll free, and is the consumer helpline open on Sundays?"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with patch.dict("os.environ", {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}):
            with urlopen(request, timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual({item["claim_id"] for item in payload["claims"]}, {"nch-phone", "nch-hours"})
        sources = {source["citation_number"]: source for source in payload["sources"]}
        self.assertEqual(len(sources), 2)
        for claim in payload["claims"]:
            citation = claim["citation"]
            self.assertEqual(citation["url"], sources[citation["number"]]["source_url"])
            self.assertIn(f"[{citation['number']}]", payload["answer"])

    @unittest.skipUnless(all((MODEL_DIR / name).is_file() for name in FILE_DIGESTS), "Run py embeddings.py")
    def test_chat_api_serves_a_source_recovered_by_embeddings(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": "What protections do shoppers have when they buy something unsafe?"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with patch.dict("os.environ", {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""}):
            with urlopen(request, timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["retrieval_mode"], "hybrid")
        self.assertTrue(payload["sources"][0]["section"].startswith("Section 2(9)"))
        self.assertTrue(payload["sources"][0]["source_url"].startswith("https://"))

    def test_chat_api_rejects_blank_question(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": "   "}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=3)
        self.assertEqual(context.exception.code, 400)

    def test_chat_api_rejects_questions_that_are_not_text(self):
        request = Request(
            f"{self.base_url}/api/chat",
            data=b'{"question": ["Who can file?"]}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=3)
        with context.exception as response:
            self.assertEqual(response.code, 400)
            self.assertEqual(json.loads(response.read())["error"], "Enter a question as text")

    def test_api_can_switch_between_traffic_and_criminal_areas(self):
        for area, question, claim_id in (
            ("traffic", "Does a pillion rider need a helmet?", "traffic-helmet"),
            ("criminal", "Can the victim get a free copy of the FIR?", "criminal-fir-copy"),
        ):
            with self.subTest(area=area):
                payload = self._ask_in_area(question, area)
                self.assertEqual(payload["area"], area)
                self.assertEqual(payload["evidence_status"], "matching_notes")
                self.assertEqual(payload["claims"][0]["claim_id"], claim_id)
                self.assertTrue(payload["claims"][0]["citation"]["url"].startswith("https://www.indiacode.nic.in/"))

    def test_api_auto_mode_clarifies_an_ambiguous_question(self):
        payload = self._ask_in_area("How do I appeal?", "auto")
        self.assertEqual(payload["evidence_status"], "choose_area")
        self.assertIsNone(payload["area"])
        self.assertEqual(payload["claims"], [])

    def test_consumer_intake_uses_plain_language_and_history(self):
        formal = self._ask_in_area("Can the District Commission order repair or replacement for defective goods?", "auto")
        for question in ("They sent me something broken and won't help.",
                         "The headphones arrived broken and the shop won't replace them"):
            with self.subTest(question=question):
                result = self._ask_in_area(question, "auto")
                self.assertEqual(result["area"], "consumer")
                self.assertEqual(result["claims"], formal["claims"])
                self.assertIn("remedies-repair-replace", [claim["claim_id"] for claim in result["claims"]])
                self.assertEqual(result["sources"][0]["source_url"], formal["sources"][0]["source_url"])
        broad = self._ask_in_area("What are my rights as a buyer?", "auto")
        self.assertTrue(broad["claims"])
        self.assertIn("What happened with your purchase", broad["answer"])
        vague = self._ask_in_area("They won't give it back.", "auto")
        self.assertFalse(vague["claims"])
        self.assertIn("refusing to give back", vague["answer"])
        history = [{"area": "consumer", "question": "The headphones I bought online arrived broken."}]
        follow_up = self._ask_in_area("What if the seller ignores me?", "auto", history=history)
        self.assertIn("nch-phone", [claim["claim_id"] for claim in follow_up["claims"]])
        gap = self._ask_in_area("What's the warranty period for my phone?", "auto")
        self.assertEqual(gap["area"], "consumer")
        self.assertFalse(gap["claims"])
        unrelated = self._ask_in_area("How do I bake bread?", "auto")
        self.assertIsNone(unrelated["area"])
        self.assertFalse(unrelated["sources"])
        partial = self._ask_in_area("What are my consumer rights? What is the warranty period for my phone?", "auto")
        self.assertIn("rights-safety", [claim["claim_id"] for claim in partial["claims"]])
        self.assertIn("rest of your question", partial["answer"])

    def test_retrieval_failure_returns_temporary_error(self):
        with patch("app.HybridRetriever.search", side_effect=RuntimeError("test failure")), \
                patch("app.TfidfRetriever.search", side_effect=RuntimeError("test failure")):
            with self.assertRaises(HTTPError) as failure:
                self._ask_in_area("What are my consumer rights?", "auto")
        self.assertEqual(failure.exception.code, 503)
        self.assertIn("temporarily unavailable", json.load(failure.exception)["error"])

    def test_review_fixes_keep_mixed_topics_and_context_grounded(self):
        fixture = Path(__file__).parent / "fixtures" / "persona_audit.json"
        scenarios = json.loads(fixture.read_text(encoding="utf-8"))["scenarios"]
        mixed = self._ask_in_area(scenarios["P06-02"]["messages"][0], "auto")
        self.assertEqual({claim["claim_id"] for claim in mixed["claims"]},
                         {"property-allottee-information", "contracts-validity"})
        self.assertEqual(len(mixed["sources"]), 2)
        history = []
        for question in scenarios["P08-03"]["messages"]:
            result = self._ask_in_area(question, "auto", history=history)
            self.assertEqual(result["area"], "property")
            history.append({"area": result["area"], "question": result.get("resolved_question", question)})
        self.assertEqual(result["claims"][0]["claim_id"], "property-project-registration")
        self.assertIn("state rules", result["answer"])
        result = self._ask_in_area(scenarios["P10-05"]["messages"][0], "auto")
        self.assertEqual(result["claims"][0]["claim_id"], "contracts-validity")
        self.assertIn("can't guarantee", result["answer"])

    def test_new_official_sources_and_typo_routing(self):
        cases = {
            "Someone used my foto in an ad. What copyright information should I check?": "copyright-photo-reuse",
            "I work through a delivery app. What social security benefits does the Code discuss?": "sscode-gig-schemes",
            "What are company driector duties under Section 166?": "companies-director-duties",
            "How do I file a MahaRERA complaint about a registered project?": "maharera-registered-filing",
            "How do I submit a paper RTI application in Maharashtra?": "mh-rti-paper-filing",
            "rti onlin aplly kaise? wrng dept selectd": "rti-online-wrong-authority",
            "Do I need a dirving licence?": "traffic-licence",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                payload = self._ask_in_area(question, "auto")
                self.assertIn(expected, [claim["claim_id"] for claim in payload["claims"]])
                self.assertTrue(payload["sources"])
        for question in ("Give the exact fee for filing a MahaRERA complaint about an unregistered project",
                         "What is the exact payout I will get as a gig worker?"):
            self.assertEqual(self._ask_in_area(question, "auto")["claims"], [])

    def test_auto_detect_accepts_plain_language_without_an_area_name(self):
        cases = (
            ("consumer", "What are my rights as a shopper?"),
            ("traffic", "Do I need a licence to drive?"),
            ("criminal", "What counts as stealing?"),
            ("rti", "How do I ask the government for records?"),
            ("property", "Can I see the sanctioned plans for my new apartment?"),
            ("employment", "How long is leave after giving birth?"),
            ("cyber", "Where can I report a digital payment scam?"),
            ("contracts", "Who can sign a contract?"),
            ("environment", "Can the government shut down a polluting factory?"),
            ("ip", "How long is a novel protected?"),
        )
        for area, question in cases:
            with self.subTest(question=question):
                payload = self._ask_in_area(question, "auto")
                self.assertEqual(payload["area"], area)
                self.assertTrue(payload["claims"])
                self.assertTrue(payload["sources"])
        gap = self._ask_in_area("What is the fine for driving without a licence?", "auto")
        self.assertEqual(gap["area"], "traffic")
        self.assertFalse(gap["claims"])

    def test_api_answers_samples_from_all_eight_added_areas(self):
        samples = (
            ("family", "Can spouses file jointly for divorce by mutual consent under the Hindu Marriage Act?", "family-mutual-consent"),
            ("property", "Must a real estate project be registered under RERA before advertising?", "property-project-registration"),
            ("employment", "How many weeks of maternity leave does the Code on Social Security allow?", "employment-maternity-duration"),
            ("cyber", "Where can I report online financial fraud?", "cyber-reporting"),
            ("contracts", "What makes an agreement a valid contract under the Indian Contract Act?", "contracts-validity"),
            ("corporate", "Can one person form a One Person Company?", "corporate-formation"),
            ("environment", "Who can set pollution standards under the Environment Protection Act?", "environment-standards"),
            ("ip", "How long does copyright last for a book published during its author's lifetime?", "ip-copyright-term"),
        )
        with urlopen(self.base_url, timeout=3) as response:
            page = response.read().decode("utf-8")
        for area, question, claim_id in samples:
            for picker in (area, "auto"):
                with self.subTest(area=area, picker=picker):
                    self.assertIn(f'<option value="{area}">', page)
                    self.assertIn(question, page)
                    payload = self._ask_in_area(question, picker)
                    self.assertEqual(payload["area"], area)
                    self.assertEqual(payload["evidence_status"], "matching_notes")
                    self.assertEqual([claim["claim_id"] for claim in payload["claims"]], [claim_id])
                    citation = payload["claims"][0]["citation"]
                    self.assertEqual(citation["url"], payload["sources"][0]["source_url"])
                    self.assertEqual(citation["number"], payload["sources"][0]["citation_number"])

    def test_rti_first_appeal_fee_follows_the_public_authority(self):
        for question, claim_id, amount, host in (
            ("What is the first RTI appeal fee for a Central Government department in Maharashtra?",
             "rti-central-first-appeal-fee", "no fee", "rtionline.gov.in"),
            ("What is the first RTI appeal fee for a Maharashtra state department?",
             "rti-maharashtra-first-appeal-fee", "₹20", "sic.maharashtra.gov.in"),
        ):
            with self.subTest(question=question):
                payload = self._ask_in_area(question, "auto")
                self.assertEqual(payload["evidence_status"], "matching_notes")
                self.assertEqual([claim["claim_id"] for claim in payload["claims"]], [claim_id])
                self.assertIn(amount, payload["answer"])
                self.assertIn(host, payload["claims"][0]["citation"]["url"])

        payload = self._ask_in_area("What is the RTI first appeal fee?", "auto")
        self.assertIn("Central Government authority or a state authority", payload["answer"])
        self.assertEqual(payload["sources"], [])
        self.assertEqual(payload["claims"], [])

    def test_follow_up_keeps_context_within_the_request(self):
        first = "What is the RTI first appeal fee?"
        self.assertEqual(self._ask_in_area(first, "rti")["claims"], [])
        state = self._ask_in_area("Maharashtra", "rti", first)
        self.assertEqual(state["claims"][0]["claim_id"], "rti-maharashtra-first-appeal-fee")
        second = self._ask_in_area("What about the second appeal?", "rti", state["resolved_question"])
        self.assertEqual(second["claims"][0]["claim_id"], "rti-maharashtra-second-appeal-fee")
        central = self._ask_in_area("What about the second appeal?", "auto", history=[
            {"area": "rti", "question": "What is the filing fee for a central RTI application?"},
            {"area": "traffic", "question": "What are the helmet rules?"},
        ])
        self.assertEqual(central["area"], "rti")
        self.assertEqual(central["resolved_question"], "What is the RTI second appeal fee for a central government authority?")
        self.assertEqual(self._ask_in_area("Maharashtra", "rti")["claims"], [])
        self.assertEqual(self._ask_in_area("What about an unrelated patent?", "rti", first)["claims"], [])
        children = self._ask_in_area("What about children?", "traffic", "Do passengers need seat belts?")
        self.assertEqual(children["claims"][0]["claim_id"], "traffic-child-restraint")

    def test_multi_turn_follow_ups_across_all_fields(self):
        cases = [
            ("consumer", "What is the deadline to file a consumer complaint?", "What if I file late?", "deadline-late"),
            ("traffic", "Do passengers need seat belts?", "What about children?", "traffic-child-restraint"),
            ("criminal", "Can I report a cognizable offence and get an FIR?", "Can I get a copy of it?", "criminal-fir-copy"),
            ("rti", "How do I apply for RTI?", "How long does it take?", "rti-deadline"),
            ("family", "What are the conditions for divorce by mutual consent?", "Can the waiting period be waived?", "family-waiting-waiver"),
            ("property", "Does RERA require project registration?", "Can I see the approved plans?", "property-allottee-information"),
            ("employment", "How much maternity leave is available?", "What about nursing breaks?", "employment-nursing-breaks"),
            ("cyber", "What is online financial fraud?", "Where can I report it?", "cyber-reporting"),
            ("contracts", "What makes a valid contract?", "Who can sign it?", "contracts-capacity"),
            ("corporate", "What is a One Person Company?", "What happens after it is registered?", "corporate-effect"),
            ("environment", "Who sets emission standards?", "Can they shut a factory down?", "environment-directions"),
            ("ip", "How long does copyright last for a novel?", "What if it is published after the author dies?", "ip-copyright-posthumous"),
        ]
        paraphrases = {
            "consumer": ("Is it still possible to submit it once the deadline has passed?", "I missed the deadline. Can I lodge it anyway?"),
            "traffic": ("Do toddlers need one too?", "Is there a separate rule for infants riding in the back?"),
            "criminal": ("Will they charge me for a duplicate?", "Am I entitled to receive a copy at no cost?"),
            "rti": ("When should I expect to hear back?", "How many days can they take to respond?"),
            "family": ("Is there a way to skip those six months?", "Could the court dispense with that cooling-off period?"),
            "property": ("Am I allowed to inspect the blueprints?", "Could the builder show me the layout?"),
            "employment": ("Do I get time to breastfeed at work?", "Are there breaks to pump after I return?"),
            "cyber": ("Who should I notify about that?", "Is there a hotline number I can call?"),
            "contracts": ("Who is legally eligible to enter into that agreement?", "Who is allowed to sign on the dotted line?"),
            "corporate": ("Once it has been incorporated, what changes?", "Does its legal status change after registration?"),
            "environment": ("Are the authorities able to halt operations there?", "Could the government close the plant?"),
            "ip": ("Suppose the book only comes out after the writer has passed away?", "What changes if it is printed posthumously?"),
        }
        for area, first, question, expected in cases:
            history = [
                {"area": area, "question": first},
                {"area": "criminal", "question": "What are the grounds of arrest?"},
                {"area": "traffic", "question": "Does a pillion rider need a helmet?"},
            ]
            for wording in (question, *paraphrases[area]):
                with self.subTest(area=area, wording=wording):
                    answer = self._ask_in_area(wording, "auto", history=history)
                    self.assertEqual(answer["area"], area)
                    self.assertIn(expected, [claim["claim_id"] for claim in answer["claims"]])
                    self.assertTrue(answer["sources"])
        self.assertFalse(self._ask_in_area("Who can sign it?", "auto")["claims"])
        seat_belts = [{"area": "traffic", "question": "Do passengers need seat belts?"}]
        helmet = self._ask_in_area("Do toddlers need motorcycle helmets too?", "auto", history=seat_belts)
        self.assertNotIn("resolved_question", helmet)
        agreements = [{"area": "contracts", "question": "What makes a valid contract?"}]
        exception = self._ask_in_area("Who can sign it if they are underage?", "auto", history=agreements)
        self.assertNotIn("resolved_question", exception)

    def test_history_recap_and_ambiguity(self):
        history = [
            {"area": "rti", "question": "What is the RTI application fee for a Central Government authority?"},
            {"area": "rti", "question": "What is the RTI application fee for a Maharashtra state department?"},
            {"area": "traffic", "question": "Does a pillion rider need a helmet?"},
        ]
        recap = self._ask_in_area("Go back to my first question", "auto", history=history)
        self.assertEqual(recap["claims"][0]["claim_id"], "rti-central-application-fee")
        ambiguous = self._ask_in_area("What about the first appeal?", "auto", history=history)
        self.assertEqual(ambiguous["claims"], [])
        self.assertIn("Which earlier topic", ambiguous["answer"])
        fresh = self._ask_in_area("Who is competent to contract under the Indian Contract Act?", "auto", history=history)
        self.assertEqual(fresh["area"], "contracts")
        self.assertEqual(fresh["claims"][0]["claim_id"], "contracts-capacity")

    def test_model_resolves_unmatched_follow_ups_across_all_fields(self):
        cases = json.loads((Path(__file__).parent / "fixtures" / "llm_follow_ups.json").read_text(encoding="utf-8"))
        for area, earlier, follow_up, rewrite, claim_id in cases:
            with self.subTest(area=area):
                history = [
                    {"area": area, "question": earlier},
                    {"area": "traffic", "question": "Does a pillion rider need a helmet?"},
                    {"area": "criminal", "question": "What are the grounds of arrest?"},
                ]
                self.assertFalse(self._ask_in_area(follow_up, "auto", history=history)["claims"])
                body = {"choices": [{"message": {"content": json.dumps({"turn": 0, "question": rewrite})}}]}
                with patch("app.urlopen", return_value=BytesIO(json.dumps(body).encode())) as provider:
                    result = self._ask_in_area(follow_up, "auto", history=history, model=True)
                provider.assert_called_once()
                self.assertEqual(json.loads(provider.call_args.args[0].data)["messages"][1]["role"], "user")
                self.assertEqual(result["area"], area)
                self.assertEqual(result["resolved_question"], rewrite)
                self.assertIn(claim_id, [claim["claim_id"] for claim in result["claims"]])
                self.assertTrue(result["sources"])

    def test_model_fallback_rejects_bad_or_unsupported_rewrites(self):
        question = "What else can I do?"
        history = [{"area": "rti", "question": "How do I apply for RTI?"}]
        for output in (
            {},
            {"turn": 10, "question": "How long does an RTI response take?"},
            {"turn": 0, "question": "How long does an RTI response take?", "answer": "Fabricated advice"},
            {"turn": 0, "question": "What is the fee for an RTI appeal in an unindexed state?"},
            {"turn": 0, "question": "What are the helmet rules?"},
        ):
            with self.subTest(output=output):
                body = {"choices": [{"message": {"content": json.dumps(output)}}]}
                with patch("app.urlopen", return_value=BytesIO(json.dumps(body).encode())):
                    result = self._ask_in_area(question, "auto", history=history, model=True)
                self.assertEqual(result["claims"], [])
                self.assertEqual(result["sources"], [])
                self.assertNotIn("resolved_question", result)
        with patch("app.urlopen", side_effect=TimeoutError):
            result = self._ask_in_area(question, "auto", history=history, model=True)
        self.assertEqual(result["claims"], [])
        with patch("app.urlopen", side_effect=AssertionError("Multiple asks must stay intact")):
            result = self._ask_in_area("What else can I do? What will it cost?", "auto", history=history, model=True)
        self.assertEqual(result["claims"], [])
        consumer_history = [{"area": "consumer", "question": "What remedies follow a consumer complaint?"}]
        rewrite = {"turn": 0, "question": "Can I file a consumer complaint late after the deadline?"}
        body = {"choices": [{"message": {"content": json.dumps(rewrite)}}]}
        with patch("app.urlopen", return_value=BytesIO(json.dumps(body).encode())) as provider:
            result = self._ask_in_area("What exact compensation would I receive in that case?", "auto",
                                       history=consumer_history, model=True)
        provider.assert_called_once()
        self.assertEqual(result["claims"], [])
        self.assertNotIn("resolved_question", result)

    def _ask_in_area(self, question, area, previous_question="", history=None, model=False):
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps({"question": question, "area": area, "previous_question": previous_question, "history": history or []}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with patch.dict("os.environ", {
            "LEGAL_LLM_FOLLOWUPS": "1" if model else "",
            "OPENAI_API_KEY": "test-key" if model else "",
            "OPENAI_MODEL": "test-model" if model else "",
            "OPENAI_BASE_URL": "https://example.invalid/v1",
        }):
            with urlopen(request, timeout=3) as response:
                return json.loads(response.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
