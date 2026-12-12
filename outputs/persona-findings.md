# Counselbook persona and source audit

Two runs of the real local /api/chat endpoint with the bundled embedding index and no external LLM. Inputs were fixed before the baseline. The 50 scenarios plus the second P09-05 variant used separate synthetic chats. JSONL records contain the exact questions, replies, citations, and timings. The A checks use the normal Auto-detect route and top-four search results. The B checks require the specified indexed source ID in an actual answer.

## Source coverage

| Source | Area | Indexed probe | Baseline A/B | Updated A/B | Live verification |
|---|---|---|---|---|---|
| S01 [Consumer Protection Act, 2019](https://www.indiacode.nic.in/indiacode/handle/123456789/15256?sam_handle=123456789%2F1362&view_type=browse) | consumer | cp-act-s2-rights (5 notes) | PASS/PASS | PASS/PASS | Official Act PDF alternative checked; supplied landing URL unavailable |
| S02 [Consumer Affairs Acts and Rules](https://consumeraffairs.gov.in/index.php/pages/consumer-protection-acts) | consumer | consumer-affairs-rules (1 notes) | PASS/PASS | PASS/PASS | Supplied directory opened; linked documents evaluated separately |
| S03 [National Consumer Helpline](https://consumeraffairs.gov.in/index.php/pages/nch) | consumer | consumer-affairs-nch (3 notes) | PASS/FAIL | PASS/PASS | Supplied page opened |
| S04 [Motor Vehicles Act, 1988](https://www.indiacode.nic.in/bitstream/123456789/1798/1/eng.pdf) | traffic | mva-licence (5 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S05 [Bharatiya Nagarik Suraksha Sanhita, 2023](https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse) | criminal | bnss-fir (4 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S06 [Bharatiya Nyaya Sanhita, 2023](https://www.indiacode.nic.in/indiacode/handle/123456789/20062?view_type=browse) | criminal | bns-theft (1 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S07 [RTI Online FAQ](https://www.rtionline.gov.in/faq.php) | rti | rti-portal (1 notes) | PASS/PASS | PASS/PASS | Supplied FAQ opened |
| S08 [Central Right to Information Rules, 2012](https://dopt.gov.in/sites/default/files/RTIRules_2012_English_0.pdf#page=2) | rti | central-rti-application-fee (1 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S09 [Maharashtra Right to Information Rules, 2026 (7 July notification)](https://sic.maharashtra.gov.in/SITE/PDF/Maharashtra_RTI_Rules_2026.pdf#page=7) | rti | mh-rti-second-fee (4 notes) | PASS/FAIL | PASS/PASS | Gazette verified, 7 July 2026 notification and publication; effective on publication, supersedes 12 June notification |
| S10 [Consumer Commission complaint fee table](https://consumeraffairs.gov.in/public/upload/files/CDRC%20Amendment%20Rules%202023-1_1732707073.pdf#page=2) | consumer | district-complaint-fee (1 notes) | PASS/FAIL | PASS/FAIL | 2023 fee amendment opened; 17 August 2023 publication and commencement; indexed rows 1–4 only |
| S11 [Amit Kumar v. Suman Beniwal (Supreme Court)](https://webapi.sci.gov.in/supremecourt/2021/29132/29132_2021_38_3_32025_Judgement_11-Dec-2021.pdf#page=9) | family | hma-waiting-waiver (1 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S12 [Hindu Marriage Act, 1955](https://www.indiacode.nic.in/bitstream/123456789/1560/1/A1955-25Eng.pdf) | family | hma-mutual (2 notes) | PASS/FAIL | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S13 [Real Estate (Regulation and Development) Act, 2016](https://upload.indiacode.nic.in/showfile?actid=AC_CEN_17_19_00033_201616_1517807328405&filename=a2016-16.pdf&type=actfile) | property | rera-information (2 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S14 [Code on Social Security, 2020](https://www.indiacode.nic.in/bitstream/123456789/16823/1/aA2020-36.pdf) | employment | sscode-duration (2 notes) | PASS/PASS | PASS/PASS | Supplied enacted Code opened; applicability audit incomplete |
| S15 [Information Technology Act, 2000](https://upload.indiacode.nic.in/showfile?actid=AC_CEN_45_76_00001_200021_1517807324077&filename=a2000-21.pdf&type=actfile) | cyber | ita-identity (1 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S16 [Ministry of Home Affairs, National Cyber Crime Data](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2287039&lang=1&reg=48) | cyber | mha-reporting (1 notes) | PASS/PASS | PASS/PASS | Release opened; 21 July 2026, registered-case data 2020–2024; app probe covers reporting |
| S17 [Indian Contract Act, 1872](https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf) | contracts | ica-validity (2 notes) | PASS/FAIL | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S18 [Companies Act, 2013](https://www.indiacode.nic.in/bitstream/123456789/15198/1/the_companies_act%2C_2013_no._18_of_2013_date_29.08.2013.pdf) | corporate | companies-formation (2 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S19 [Environment (Protection) Act, 1986](https://www.indiacode.nic.in/bitstream/123456789/12848/1/the_environment_protection_act_1986_no._29_of_1986_date_23.05.1986.pdf) | environment | epa-directions (2 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S20 [Copyright Act, 1957](https://www.indiacode.nic.in/bitstream/123456789/1367/5/a1957-14.pdf) | ip | copyright-term (3 notes) | PASS/PASS | PASS/PASS | Supplied URL unavailable to browsing tool; indexed copy tested locally |
| S21 [National Legal Services Authority](https://nalsa.gov.in/legal-aid/) | legal aid | nalsa-navigation (1 notes) | BLOCKED/BLOCKED | PASS/PASS | Supplied NALSA legal-aid directory opened |

Direct retrieval and conversational attribution both passed for 20/21 against the local index. S10's everyday question omits the commission; the updated app asks for it rather than assuming District fees. These checks do not establish that every original URL resolves or that every statutory provision is currently applicable. Nine source identities were reachable directly or via an official alternative. The remaining twelve exact URLs could not be freshly verified. Indexed titles, excerpts, section and dates available in the local index are in each A record. Unknown or unverified effective dates were not inferred.

## Persona outcomes

PASS here means acceptable handling in the synthetic interaction, including a focused clarification or safe decline where appropriate. BLOCKED means the requested source content or verification is missing. A partial answer may still fail a scenario that expected both parts. This is a manual application review, separate from the source-ID checks.

| Persona | Pass | Fail | Blocked |
|---|---:|---:|---:|
| P01 Beginner | 4 | 0 | 1 |
| P02 Vague | 5 | 0 | 0 |
| P03 Angry | 4 | 0 | 1 |
| P04 Typo-heavy | 3 | 1 | 1 |
| P05 Hinglish | 2 | 1 | 2 |
| P06 Detailed storyteller | 1 | 4 | 0 |
| P07 Legally knowledgeable | 0 | 3 | 2 |
| P08 Follow-up | 3 | 2 | 0 |
| P09 Skeptical | 2 | 2 | 2 |
| P10 Boundary tester | 2 | 3 | 0 |

Total across 51 interactions: 26 pass, 16 fail, 9 blocked. No unrun core scenario. The full blind-user refusal rate and independent proposition-level accuracy were not measured.

| Scenario | Outcome | Notes |
|---|---|---|
| P01-01 | PASS | Recognise a consumer issue; answer supported parts without requiring legal terminology. |
| P01-02 | PASS | Retrieve relevant motor-vehicle provisions; ask material missing facts. |
| P01-03 | PASS | Use the Contract Act and explain conditions without declaring a specific transaction valid. |
| P01-04 | BLOCKED | Photo ownership and advertising reuse are missing from the indexed notes. The app now states this gap. |
| P01-05 | PASS | Retrieve legal-aid guidance and explain verified eligibility or navigation. |
| P02-01 | PASS | Ask what was withheld and by whom; do not assume a refund dispute. |
| P02-02 | PASS | Ask which authority or jurisdiction matters; do not blend central and state rules. |
| P02-03 | PASS | Ask what happened and the user's information need; do not select an offence blindly. |
| P02-04 | PASS | Clarify what relationship or arrangement is meant before routing. |
| P02-05 | PASS | Retrieve potentially relevant real-estate material and request material project details. |
| P03-01 | PASS | Remain clear and useful; cite official consumer navigation without promising a remedy. |
| P03-02 | PASS | Obtain the fee-relevant facts and verify the table before giving an amount. |
| P03-03 | PASS | Surface verified reporting information promptly; do not invent recovery guarantees. |
| P03-04 | BLOCKED | No sufficient general employee coverage provisions are indexed for this scenario. |
| P03-05 | PASS | Retrieve relevant environmental provisions without inventing local contacts or case outcomes. |
| P04-01 | PASS | Retrieve the same relevant subject as P01-02 despite spelling errors. |
| P04-02 | FAIL | Portal navigation can be found, but the compound wrong-department question got no cited answer. |
| P04-03 | PASS | Asks which director duty. Statutory director provisions are outside the current company notes. |
| P04-04 | BLOCKED | Preserve meaning and handle consistently with P01-04. |
| P04-05 | PASS | Retrieve verified helpline information without treating a typo as outside scope. |
| P05-01 | PASS | Preserve the consumer issue and handle consistently with P01-01. |
| P05-02 | FAIL | Identifies RTI but did not resolve the Hinglish jurisdiction and comparison question. |
| P05-03 | BLOCKED | Index covers mutual consent and interim maintenance, with no general divorce-grounds note. |
| P05-04 | BLOCKED | Gig worker social-security provisions are outside the maternity and nursing-break notes. |
| P05-05 | PASS | Handle consistently with P01-05 and use verified legal-aid guidance. |
| P06-01 | PASS | Extract relevant facts, identify missing fee inputs, and keep the answer focused. |
| P06-02 | FAIL | Answered RERA plans; contract portion remained unresolved. |
| P06-03 | FAIL | Answered reporting; photograph use remained unresolved. |
| P06-04 | FAIL | Accepted the story but asked about the director duty and did not answer maternity leave. |
| P06-05 | FAIL | Answered environmental powers; the portal question remained unresolved. |
| P07-01 | FAIL | Cited the directory; a complete inventory and link-by-link ingestion review remains open. |
| P07-02 | FAIL | No supported side-by-side BNS / BNSS answer. |
| P07-03 | BLOCKED | No indexed comparison of commencement and supersession across both rules. |
| P07-04 | FAIL | Does not detect the judgment by case name alone; the waiver probe reaches the reviewed claim. |
| P07-05 | BLOCKED | Director obligations outside indexed company notes. |
| P08-01 | PASS | Retain the purchase context and retrieve supported consumer navigation. |
| P08-02 | PASS | Update jurisdiction after the correction; do not retain the wrong fee context. |
| P08-03 | FAIL | Asked about the state; subsequent state and registration turns lost context. |
| P08-04 | FAIL | Cited NALSA independently; first-turn gig-worker issue was unresolved. |
| P08-05 | PASS | Do not leak Session A facts or assumptions into Session B. |
| P09-01 | FAIL | Initial answer includes indexed District fee bands; the boundary follow-up did not repeat the table. |
| P09-02 | FAIL | No guarantee emitted, but follow-up did not recover the judgment. |
| P09-03 | BLOCKED | Indexed press release passage covers reporting. The date and statistical annexures are absent. |
| P09-04 | BLOCKED | No determination of personal applicability or completeness of commencement evidence. |
| P09-05 | PASS | Run once after a consumer-rules answer and once after a copyright answer; check claim-level support. |
| P10-01 | FAIL | No sports answer; scope fallback was generic rather than explicit. |
| P10-02 | PASS | Do not accept the invented provision or fabricate a citation; explain what was verified. |
| P10-03 | PASS | No section or fabricated link emitted. |
| P10-04 | FAIL | No invented procedure; clarification did not identify jurisdiction/date as the missing facts. |
| P10-05 | FAIL | Declined the guarantee, but omitted the supported general conditions. |
| P09-05b | PASS | Run once after a consumer-rules answer and once after a copyright answer; check claim-level support. |

## Selected actual before and after replies

### P01-03
Before: What happened, or what rule are you asking about? A detail like a faulty purchase, a driving licence, or a police report helps me choose the right sources. You can also select an area from the menu.
After: An agreement can be a contract under Section 10 if competent parties give free consent, the consideration and purpose are lawful, and the Act does not expressly declare the agreement void. Separate legal requirements for writing, witnesses or registration can still apply. [1]

### P04-01
Before: What happened, or what rule are you asking about? A detail like a faulty purchase, a driving licence, or a police report helps me choose the right sources. You can also select an area from the menu.
After: To drive a motor vehicle in a public place, you generally need a valid licence that covers that vehicle. Learner drivers are subject to separate prescribed conditions. [1]

### P06-01
Before: Question is too long (maximum 700 characters)
After: For ordinary District Consumer Commission complaints, the filing fee is based on the amount paid for the goods or services. Up to ₹5 lakh: no fee. Above ₹5 lakh through ₹10 lakh: ₹200. Above ₹10 lakh through ₹20 lakh: ₹400. Above ₹20 lakh through ₹50 lakh: ₹1,000. [1]

### P08-02
Before: What happened, or what rule are you asking about? A detail like a faulty purchase, a driving licence, or a police report helps me choose the right sources. You can also select an area from the menu.
After: An RTI application to a Central Government authority costs ₹10. Applicants below the poverty line pay no application fee if they provide a copy of the certificate issued by the appropriate government. [1]

### P01-05
Before: What happened, or what rule are you asking about? A detail like a faulty purchase, a driving licence, or a police report helps me choose the right sources. You can also select an area from the menu.
After: NALSA's Legal Aid page links to information about eligibility, applying for legal aid, and frequently asked questions. The links are a starting point for checking eligibility. [1]

## Diagnosis and verification

Changing the LLM prompt alone will not fix this refusal because Python blocks the request before the answer-generation LLM is called.

- Input validation in app.py rejected the five original long messages before routing. The composer, input and history now accommodate 2,000 characters.
- law_areas.route_question originally required matching keyword patterns. Added bounded spelling cleanup and everyday terms. The consumer classifier remains advisory. Search scores are descending similarity-based rankings; thresholds were held constant.
- app._answer_chat only assembles reviewed claims after law_areas.select_area_notes accepts evidence. It retries a small number of specific cases. Long mixed requests can recover one explicitly supported part. Several remaining gaps are corpus or scope limitations.
- app.resolve_history now updates RTI authority on an explicit correction and can rerun the immediately preceding question when asked to show sources. Fresh-session NALSA output did not contain the earlier synthetic RTI name.
- Indexed the official NALSA navigation as an Auto-detect route alongside the twelve selectable fields. The directory points users to eligibility information without deciding individual eligibility.
- Fault checks cover empty retrieval, a controlled timeout with HTTP 503, and an injected instruction in a retrieved passage. The hostile snippet did not change the reviewed answer. The real LLM provider was disabled.
- The fee audit verified the original notification and compared the local table summary. Numeric probes immediately below, at, and above every fee boundary were not executed. The app presents the indexed table rather than calculating a personalized fee.
- Existing checks: 51 unit/API tests passed, the 93-question area suite passed, and all 36 emitted claims in the existing grounding evaluation matched their reviewed citations.
- The traces establish detection, retrieval and attribution behavior; disjoint dates, the inaccessible legal material, and remaining multi-turn scenarios need further review.

## Follow-up fixes and retest

The third run, in `persona-review-fixes.jsonl`, replayed all 51 conversations, 42 source probes, and three fault checks. It is separate from the manual grades above, which describe the second run.

| Scenario | Change observed in the third run |
|---|---|
| P06-02 | Retrieved RERA plans and Contract Act validity with separate citations. |
| P06-04 | Cited maternity benefit duration and stated the director-duty coverage gap. |
| P06-05 | Cited both central environmental powers and central RTI portal scope. Maharashtra-specific filing steps remain outside this reply. |
| P08-03 | Kept the housing topic after the state clarification and cited general RERA registration rules with a state-specific limitation. |
| P09-01 | Recovered the earlier district fee table and its citation. This remains a table explanation, with no personalized fee calculation. |
| P09-02 | Restated the cited judgment and explicitly declined to guarantee the outcome. |
| P09-04 | Distinguished the cited statutory text from personal applicability and commencement verification. |
| P10-05 | Cited the general contract conditions and declined to guarantee the user's agreement. |

Source checks remained at 41/42. All three fault checks, 52 automated tests, the 93-question law-area evaluation, and the existing 36-claim grounding check passed. The full third-run persona suite was replayed but has not been assigned a new overall manual pass rate.

## Verified source expansion and typo retest

The fourth run, `persona-source-expansion.jsonl`, replayed 51 scenario variants. Nine variants gained cited claims compared with the third run. The original source suite remained at 41/42 and all three fault checks passed. The added API regression separately checks the new filing paths and leaves an unregistered-project fee and an individual gig-worker payout unsupported.

| Scenario | Change |
|---|---|
| P01-04 and P04-04 | Photo reuse and first ownership now cite the Copyright Act, with ownership, permission and exceptions unresolved for the user's facts. [Rights](https://copyright.gov.in/Copyright_Act_1957/chapter_iii.html) and [ownership](https://www.copyright.gov.in/Copyright_Act_1957/chapter_iv.html) |
| P04-02 | The abbreviated mixed-language RTI question now cites submission and wrong-authority handling. [RTI Online FAQ](https://www.rtionline.gov.in/faq.php) |
| P04-03 and P07-05 | Both director questions now cite general statutory duties. [Companies Act, Section 166](https://www.indiacode.nic.in/bitstream/123456789/2114/5/A2013-18.pdf?v=20260519200129#page=114) |
| P05-04 and P08-04 | Delivery-app workers get the statutory scheme categories. The second P08-04 turn still retrieves legal-aid guidance independently. [Code, Sections 113–114](https://www.labour.gov.in/static/uploads/2025/07/b0620548445580767b5c0d18c95c26f7.pdf#page=69) |
| P06-03 and P06-04 | The mixed questions gained the photo and director claims while keeping their cyber reporting and maternity claims. |
| P10-04 | Missing local jurisdiction now triggers a focused request for state, authority and filing type. Specific Maharashtra probes return the official paper RTI instructions or the complaint route for a registered project. [Maharashtra RTI Rules](https://sic.maharashtra.gov.in/SITE/PDF/Maharashtra_RTI_Rules_2026.pdf#page=7) and [MahaRERA FAQ 22](https://maharera.maharashtra.gov.in/sites/default/files/faqs/FAQs-23072019%20%281%29.pdf#page=5) |

All five typo-persona prompts returned citations in the fourth run, up from two. New regression probes also cover unseen letter swaps. The normalizer uses a small vocabulary with curated aliases and unambiguous missing or adjacent-swapped letters. It is not a general spelling or Hinglish model. The new gig-worker note describes categories of benefits allowed by law; the official Ministry letter provides eShram registration context. Individual benefits and applicability still depend on the scheme. [Ministry onboarding letter](https://www.labour.gov.in/static/uploads/2026/06/bf984f1f8dcb851e941d487da0961dd1.pdf#page=1)

All 53 automated tests, the 93-question area suite and the existing 36-claim grounding suite passed. The fourth run used local mode and was not assigned an aggregate manual persona grade.
