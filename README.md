# Counselbook · India Legal Information Assistant

A RAG chatbot for selected questions across 12 Indian law fields. It searches the selected legal library, checks what the sources cover, and assembles plain-language answers with clickable official citations.

**[Try the live demo](https://pranjalsaini777-arch.github.io/counselbook/)**

The demo runs the same local Python retrieval and evidence checks in your browser. The first question can take longer while the runtime and embedding model load. Chat processing and history stay in the browser, and the demo works without an API key.

## Current scope

- Areas: consumer rights, traffic, criminal law, RTI, family law, housing, employment, cyber law, contracts, company law, environmental law, and intellectual property. **Auto-detect** chooses among the 12 law fields and can also find NALSA legal-aid guidance.
- Sources: 60 reviewed notes from India Code, government departments, the Central RTI portal, the Maharashtra Government Gazette, and the Supreme Court.
- Search: hybrid keyword and embedding retrieval with a TF-IDF fallback when the model files are unavailable.
- Query classification: supervised logistic regression labels consumer questions. The area picker and a separate keyword router select the legal library.
- Answering: Reviewed claims across the law and legal-aid libraries. An optional model can reorder the selected statements.
- Interface: Counselbook uses a cream, navy, and brass chat layout with a collapsible history sidebar and an area picker in the message box. **Sample questions** opens examples. **View sources** beneath a reply opens the official links, excerpts, and reference details for that answer. The sidebar also opens the source library and pinned references.
- Recent chats: start a separate conversation with **New chat**, then reopen a previous transcript from the sidebar. Completed exchanges are saved in the current browser with their citations. Use the delete control beside a chat to remove it from that browser.

This is an educational prototype, not legal advice. Its small sample corpus is not complete or guaranteed current. Always open the linked official source and seek qualified advice for an individual dispute.

## Run locally

```powershell
py embeddings.py
py app.py
```

Then open [the local chat](http://127.0.0.1:8000). The first command downloads about 8 MB of model files and checks their SHA-256 digests. Run it once per checkout. The app uses Python's standard library and was tested with Python 3.13. On systems without the `py` launcher, use `python` or `python3`. If the embedding files are unavailable, the terminal reports that the app is using TF-IDF.

The browser assets in `web/` ship with the app. Source Serif 4, Inter, and JetBrains Mono are served locally with their font licenses in `web/fonts/`.

For the static browser build, run `py browser_demo.py work/counselbook-pages` from a checkout. The public demo is published from `gh-pages`. The browser loads pinned [Pyodide](https://pyodide.org/en/0.27.7/usage/downloading-and-deploying.html) and the pinned [Potion embedding files](https://huggingface.co/minishlab/potion-base-2M). If the embedding files are unavailable, search falls back to TF-IDF.

The local answer mode requires no API key. To enable optional claim ordering, set these environment variables in PowerShell before starting `app.py`:

```powershell
$env:OPENAI_API_KEY = "your-key"
$env:OPENAI_MODEL = "your-supported-model"
py app.py
```

Optionally set `OPENAI_BASE_URL` for an OpenAI-compatible endpoint. When configured, the app sends the question and selected public claims to that endpoint when there are two or more claims to order. The service returns claim IDs. The app supplies the wording and links and falls back to its local order if validation fails. Chat history stays in browser storage for the current site address and browser profile. The local server does not store transcripts. Keep API keys in your environment and avoid entering personal details in demo questions.

To also enable LLM interpretation of follow-ups, set `$env:LEGAL_LLM_FOLLOWUPS = "1"` before starting the app with the same provider settings. When the local checks leave a question unresolved, the app can send the current question and up to eight questions from that chat to the configured provider. The model selects an earlier question and proposes a standalone search query. The app checks the rewrite and the original wording against the indexed official sources before showing any reviewed claims. Local follow-up rules still work when the provider is disabled or unavailable.

In PowerShell 7, enter the key with `$env:OPENAI_API_KEY = Read-Host 'OpenAI API key' -MaskInput` to keep it out of the command history. Use a Chat Completions model your API project can access for `OPENAI_MODEL`. Run `py evaluate_live_follow_ups.py` in that terminal to compare local and live follow-ups on 12 synthetic conversations. Each passing live case prints the indexed official citation. The evaluator starts and stops its own server and makes billable provider requests.

## Try the demo

| Ask | What to look for |
| --- | --- |
| What is the filing deadline in Section 69? | A short answer with the general deadline and the exception for a late filing, both linked to the Act. |
| What phone number is toll free, and is the consumer helpline open on Sundays? | Two claims in the reply and their references under **View sources**. |
| What safeguards are available to buyers exposed to dangerous merchandise? | Semantic search finds a rights note even with different wording. |
| What fee do I have to pay for a District Commission complaint? | The chatbot cites the filing-fee brackets for ordinary District Consumer Commission complaints. |
| What is the first RTI appeal fee for a Maharashtra state department? | The chatbot uses the state Gazette. Try specifying a Central Government department to see the central rule. |
| Does a pillion rider need a helmet? | Select Traffic law to see the Motor Vehicles Act citation. |
| Can the victim get a free copy of the FIR? | Switch to Criminal law and procedure to see the BNSS citation. |
| How do I appeal? | Pick Right to Information for a general first-appeal explanation, or use Auto-detect to see the clarification step. |
| Can spouses file jointly for divorce by mutual consent under the Hindu Marriage Act? | Auto-detect selects Family law and cites Section 13B(1). |
| Where can I report online financial fraud? | Auto-detect selects Cyber law and cites the Ministry of Home Affairs reply. |
| What is the RERA project registration threshold in Maharashtra? | Choose Property and housing to see the coverage gap for a state-specific question. |

Choose an area in the composer or leave it on **Auto-detect**. Each chat can use its last eight saved questions and their resolved topics for follow-ups across all 12 law fields. Reopening a chat restores that context. For example, after asking about an RTI application and then moving on to other topics, you can ask “How long does it take?” For supported follow-up intents, different wording can work too, such as “When should I expect to hear back?” If more than one earlier topic fits, the assistant asks you to name the topic. You can also say “Go back to my first question” to revisit the oldest question within the retained window.

## Run tests and evaluations

```powershell
py -m unittest discover -s tests -v
py evaluate_classifier.py
py evaluate_retrieval.py
py evaluate_answerability.py
py evaluate_source_expansion.py
py evaluate_grounding.py
py evaluate_law_areas.py
```

## Legal areas and source boundaries

Each area has its own hybrid index and evidence rules. The area picker selects the index before retrieval. If words in a question suggest multiple areas, **Auto-detect** asks for clarification. Section numbers are checked against the named statute or supported subject matter because different Acts can reuse the same number.

| Area | Indexed coverage |
| --- | --- |
| Consumer rights | Complaint routes and deadlines, remedies, commission thresholds, ordinary District Commission filing fees, helpline contacts, and selected e-commerce rules. [Fee table](https://consumeraffairs.gov.in/public/upload/files/CDRC%20Amendment%20Rules%202023-1_1732707073.pdf#page=2) |
| Traffic law | Driving licences, helmets, seat belts, third-party insurance, and the legal framework for setting speed limits. [Motor Vehicles Act](https://www.indiacode.nic.in/bitstream/123456789/1798/1/eng.pdf) |
| Criminal law and procedure | Reporting a cognizable offence, FIR copies, information after arrest, bail in bailable cases, and the definition of theft. [BNSS](https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse) · [BNS](https://www.indiacode.nic.in/indiacode/handle/123456789/20062?view_type=browse) |
| Right to Information | Requests, response time, first appeals, central application and first-appeal fees, and Maharashtra's application rules and appeal fees. [Central rules](https://dopt.gov.in/sites/default/files/RTIRules_2012_English_0.pdf#page=2) · [RTI Online FAQ](https://www.rtionline.gov.in/faq.php) · [Maharashtra July 2026 Gazette](https://sic.maharashtra.gov.in/SITE/PDF/Maharashtra_RTI_Rules_2026.pdf#page=7) |
| Family law | Joint petitions for mutual-consent divorce, interim maintenance, and judicial discretion to waive the six-month waiting period under the Hindu Marriage Act. [Hindu Marriage Act](https://www.indiacode.nic.in/bitstream/123456789/1560/1/A1955-25Eng.pdf) · [Supreme Court judgment](https://webapi.sci.gov.in/supremecourt/2021/29132/29132_2021_38_3_32025_Judgement_11-Dec-2021.pdf#page=9) |
| Property and housing | General RERA project registration rules and access to approved plans and completion schedules. [RERA](https://www.indiacode.nic.in/indiacode/handle/123456789/19164?view_type=browse) |
| Employment law | Maternity benefit duration around childbirth and post-return nursing breaks. [Code on Social Security](https://www.indiacode.nic.in/bitstream/123456789/16823/1/aA2020-36.pdf) · [Commencement notification](https://www.labour.gov.in/static/uploads/2025/12/b602569a9cd014c49d91472b6a22b24c.pdf#page=2) |
| Cyber law | Online financial fraud reporting and the statutory definition of identity theft. [Ministry of Home Affairs reply](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2287039&lang=1&reg=48) · [Information Technology Act](https://upload.indiacode.nic.in/showfile?actid=AC_CEN_45_76_00001_200021_1517807324077&filename=a2000-21.pdf&type=actfile#page=24) |
| Contract law | Conditions for a valid contract and who is competent to contract. [Indian Contract Act](https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf) |
| Company law | Minimum subscriber counts, One Person Companies, and the legal effect of incorporation. [Companies Act](https://www.indiacode.nic.in/bitstream/123456789/15198/1/the_companies_act%2C_2013_no._18_of_2013_date_29.08.2013.pdf) |
| Environmental law | Central powers to set pollution standards and issue closure or utility directions. [Environment (Protection) Act](https://www.indiacode.nic.in/bitstream/123456789/12848/1/the_environment_protection_act_1986_no._29_of_1986_date_23.05.1986.pdf) |
| Intellectual property | Copyright duration for eligible works published during the author's lifetime or after death, and selected exclusive rights. [Copyright Act](https://www.indiacode.nic.in/bitstream/123456789/1367/5/a1957-14.pdf) |

Include the public authority and filing stage when asking about RTI fees. The authority determines the rules even if the office is located in another jurisdiction. Maharashtra state RTI answers use the 7 July 2026 notification, which superseded the 12 June notification. State-specific RERA thresholds, RTI fee schedules for other states, incorporation fees, and patent registration remain outside the library. Each new note in `data/additional_law_sources.jsonl` records its legal area and jurisdiction. Its paraphrases and source checks are in `data/additional_law_claims.jsonl` and `tests/fixtures/additional_law_claim_review.json`.

The 93-question area benchmark returned the expected claims for all 59 answerable questions and declined or asked for clarification on all 34 remaining cases. All 62 displayed claim instances matched their official source review. Two earlier gap cases now have reviewed answers, covering the divorce waiting-period waiver and posthumous copyright.

## How answers and citations are checked

The default answer is assembled from reviewed paraphrases. Each statement names its source note and cites a subsection, rule, or location on the official page. **View sources** opens the references and excerpts for each answer. The API accepts `area` with `consumer`, `traffic`, `criminal`, `rti`, `family`, `property`, `employment`, `cyber`, `contracts`, `corporate`, `environment`, `ip`, or `auto`. It returns structured `claims` with a `citation` for each statement, along with a plain-text `answer`. Requests without `area` use the consumer route.

The source review in `tests/fixtures/claim_support_review.json` records why each statement is supported by its official source. Its digest binds the exact wording, locator, and URL. Changing one of those requires rechecking the source before updating the review record.

The original consumer grounding benchmark exercises all 27 consumer claims. It returned exactly the expected claims for 24 of 24 answerable questions and declined all five unsupported questions. All 36 emitted claim instances matched their official source review. Separate tests reject invented claim IDs, omitted claims, and altered citations. The source review is a manual check against the cited document. The automated tests check that the app preserves that reviewed relationship. These small English test sets are a demonstration, and the provider tests use mocked responses.

## How hybrid search works

At startup, the app turns each source note into a 64-dimensional vector using the pretrained [Potion Base 2M model](https://huggingface.co/minishlab/potion-base-2M), released under the MIT license. This prototype uses an English WordPiece lookup and pools the pretrained vectors locally. It reuses the weights without fine-tuning. During a search, it embeds the question and computes cosine similarity against the stored passage vectors.

When TF-IDF finds candidates, the app ranks them using 75% keyword score and 25% embedding similarity. When there are no keyword candidates, it returns at most one semantic match. That match needs a cosine similarity of at least 0.52 and a lead of at least 0.05 over the runner-up. These thresholds are retrieval heuristics. Scores measure similarity and do not establish that a source answers the question.

This historical benchmark keeps the original TF-IDF retriever and uses the original five passages for both methods. The final comparison uses 30 labeled questions, including 22 with supporting sources and eight without. The initial trial helped reveal that filtering keyword matches too aggressively dropped exact references. The final benchmark questions are separate from the examples used to revise the ranking strategy.

| Metric | TF-IDF | Hybrid |
| --- | ---: | ---: |
| Relevant first result, all answerable questions | 18/22 | 19/22 |
| Relevant first result, paraphrases | 11/15 | 12/15 |
| Relevant first result, exact references | 5/5 | 5/5 |
| Mean recall in first three results | 86.4% | 90.9% |
| No result for unsupported questions | 3/8 | 3/8 |

The benchmark measures retrieval from this small English corpus. It does not measure legal accuracy or generated answer quality. Both methods still retrieve related material for five of the eight unsupported questions.

## When the source notes are insufficient

After search, the app checks the retrieved notes against the requested topic, any named sections, and details that need their own sources, such as filing fees or helpline hours. The check applies to each explicit question in a multi-part message. If a request lacks support, the app explains the gap and links to the official source library. That response has an `insufficient_evidence` status and no citation cards. The optional ordering call runs only for supported claims.

`py evaluate_answerability.py` reproduces the evidence check comparison on the original library. It compares that first check with the earlier behavior of returning every search match in source notes mode. Both versions use the same hybrid rankings, source notes, and 36 hand-written questions. The benchmark includes questions about missing details, unknown section numbers, unrelated topics, and questions that combine supported and unsupported asks.

| Metric | Previous | With evidence check |
| --- | ---: | ---: |
| Supported questions with all expected sources | 18/18 | 18/18 |
| Unsupported questions declined | 2/18 | 18/18 |

On the earlier set of 30 retrieval questions, correct declines went from 3/8 to 8/8. Both versions found the expected notes for 20/22 supported questions. The check uses hand-written rules specific to the source notes. Review the rules when the corpus changes. These evaluations cover the source notes path and do not measure the factual accuracy of answers from a live LLM.

## Expanded source library

`data/consumer_rights_expansion.jsonl` adds seven reviewed notes to the original five. The app indexes both files at startup. Each note records the provision or page topic, jurisdiction, official link, and review date. The evidence check requires a matching note for each new topic before giving it to the chatbot. The 2026 amendment note covers only the announced commencement date.

- Complaint filing deadlines and possible District Commission remedies. [Section 69](https://upload.indiacode.nic.in/showfile?actid=AC_UK_89_1171_00002_00002_1630393876767&filename=a2019-35.pdf&type=actfile#page=28) · [Section 39](https://www.indiacode.nic.in/bitstream/123456789/15256/1/a2019-35.pdf#page=22)
- Monetary thresholds for ordinary consumer complaints. [2021 jurisdiction rules](https://consumeraffairs.gov.in/public/upload/files/232278_1732705029.pdf#page=2)
- National Consumer Helpline hours and digital contact channels. [Department of Consumer Affairs](https://consumeraffairs.gov.in/pages/nch)
- Marketplace seller returns and refunds in the circumstances listed in Rule 6(3), plus the announced effective date of the 2026 amendment. [2020 E-Commerce Rules](https://consumeraffairs.gov.in/public/upload/files/E%20commerce%20rules_1732703966.pdf#page=10) · [PIB announcement](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2308759&lang=1&reg=48)

`py evaluate_source_expansion.py` compares the previous five-note app and the expanded app on the same 34 hand-written questions, using hybrid search in both cases.

| Metric | Previous | Expanded |
| --- | ---: | ---: |
| New-topic questions with all expected notes | 0/19 | 19/19 |
| Existing-topic questions with all expected notes | 6/6 | 6/6 |
| Unsupported questions declined | 8/9 | 9/9 |

## How the classifier was trained

`data/query_topics_train.json` contains 96 fictional English questions with 16 examples per topic. The six labels are refunds and returns, defective goods, misleading advertisements, complaint filing, consumer helpline, and other or unclear. The `other` class includes unrelated questions and consumer questions outside the five named topics.

On startup, the app builds a TF-IDF vocabulary from the training questions using words and adjacent word pairs after removing common filler words. Multiclass logistic regression learns a weight for each feature and topic. Each of 300 gradient descent steps reduces average cross-entropy with L2 regularization. At prediction time, the model uses the top scoring topic. Queries with no recognized features or a gap below five percentage points between the top two softmax scores get the other or unclear label.

`tests/fixtures/query_topics_test.json` contains 36 separate examples, six per topic. Only the evaluation script and tests read it. On this set the classifier got 27 of 36 correct (75%) with a macro F1 of 0.77. A classifier that always predicts one class gets 16.7% accuracy on this balanced set. Misleading advertisements had 50% recall, and some unrelated questions with consumer vocabulary were assigned a specific topic. These hand-written examples measure performance on a small demonstration set. The evaluation script prints per-topic precision, recall, F1, and individual mistakes.

## Data and attribution

The corpus consists of concise paraphrases with citations to these official sources:

- [Consumer Protection Act, 2019 on India Code](https://www.indiacode.nic.in/indiacode/handle/123456789/15256?sam_handle=123456789%2F1362&view_type=browse)
- [Department of Consumer Affairs: Consumer Protection Acts and Rules](https://consumeraffairs.gov.in/index.php/pages/consumer-protection-acts)
- [Department of Consumer Affairs: National Consumer Helpline](https://consumeraffairs.gov.in/index.php/pages/nch)

The prototype uses selected, manually reviewed summaries. See the coverage table for indexed filing fees and state procedures. Review the cited documents for updates when refreshing the corpus.

## Architecture

```text
Question + area -> select legal library -> hybrid search -> coverage check -> cited claims or explain the gap
               -> consumer classifier (consumer questions only) -> likely topic in chat
```

## Persona audit

Run `py evaluate_personas.py local outputs/persona-local.jsonl` to replay the synthetic scenarios and check source retrieval and attribution. The runner starts a loopback server with provider calls disabled. See `outputs/persona-findings.md` for the baseline, retest, and live-source verification limits.

The source expansion includes photograph ownership and reuse, gig/platform-worker scheme and registration information, general company director duties, Maharashtra paper RTI procedure, and MahaRERA complaints for registered projects. Auto-detect also uses a small legal vocabulary to repair common missing or swapped letters. Confirm unclear terms before relying on a result.
