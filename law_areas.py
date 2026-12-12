"""Topic selection, independent legal libraries, and scope checks for new areas."""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import re

from answers import Claim, load_claims
from evidence import question_parts, reference_numbers, select_supporting_notes
from legal_rag import Passage, load_corpus


DATA_DIR = Path(__file__).resolve().parent / "data"
AREA_NAMES = {
    "consumer": "Consumer rights",
    "traffic": "Traffic law",
    "criminal": "Criminal law and procedure",
    "rti": "Right to Information",
    "family": "Family law",
    "property": "Property and housing",
    "employment": "Employment law",
    "cyber": "Cyber law",
    "contracts": "Contract law",
    "corporate": "Company law",
    "environment": "Environmental law",
    "ip": "Intellectual property",
    "legal_aid": "Legal aid",
}

AREA_HINTS = {
    "legal_aid": r"\b(?:nalsa|free legal (?:help|aid|assistance)|legal aid|cannot afford a lawyer)\b",
    "consumer": r"\b(?:consumer|district commission|refund|return policy|defective product|faulty product|e[- ]commerce|rights as (?:a |an )?(?:buyer|shopper)|buyer rights|shopper rights|consumer (?:complaint|helpline)|seller.{0,25}(?:cheat\w*|scam\w*)|helpline.{0,40}(?:purchase|shop)|rights of (?:a )?(?:buyer|shopper)|faulty (?:item|purchase)|defective (?:item|purchase)|national consumer helpline|1915)\b",
    "traffic": r"\b(?:motor vehicles act|vehicle insurance|traffic|challans?|driving licen[cs]e|helmets?|seat[- ]?belts?|pillion|speed limit|licen[cs]e to drive|licen[cs]e for (?:a )?car|driv\w*.{0,80}\blicen[cs]e|driv(?:e|ing) without (?:a )?licen[cs]e|learner(?:'s)? licen[cs]e|safety belts?|child restraints?|car seats?|third[- ]party (?:car|motor) insurance)\b",
    "criminal": r"\b(?:bns|bnss|ipc|crpc|fir|police station|arrest\w*|bail\w*|(?<!identity[ -])theft|criminal|cognizable|first information report|report (?:a |the )?crime to (?:the )?police|what counts as stealing|bharatiya (?:nyaya sanhita|nagarik suraksha sanhita))\b",
    "rti": r"\b(?:rti|right to information|information officer|information request|public records|government records|request (?:official )?(?:records|information) from (?:the )?government|ask (?:the )?government for (?:records|information))\b",
    "family": r"\b(?:hindu marriage act|hma|divorce|alimony|spousal maintenance|child custody|divorc\w*.{0,40}mutual consent|separat\w* by mutual consent|litigation expenses.{0,40}(?:divorce|marriage))\b",
    "property": r"\b(?:maharera|rera|real estate|allottees?|property registration|tenancy|landlord|tenant|sanctioned (?:(?:building|layout) )?plans?|developer.{0,24}(?:register|registration).{0,24}project|builder.{0,24}(?:register|registration).{0,24}project)\b",
    "employment": r"\b(?:code on social security|maternity (?:leave|benefits?)|gig workers?|platform workers?|delivery app|e[- ]?shram|social[- ]security (?:code|benefits?|information)|nursing breaks?|breastfeeding breaks?|gratuity|minimum wage|employment law|unpaid wages|breaks? (?:to|for) (?:nurs\w*|breastfeed\w*)|leave after (?:giving birth|childbirth))\b",
    "cyber": r"\b(?:information technology act|it act|cyber\s*(?:crimes?|fraud|law)|online (?:financial )?(?:fraud|scams?)|upi (?:fraud|scam)|identity[ -]theft|1930|66c|cybercrime\.gov\.in|cyber\s*scams?|scammed online|digital payment scam)\b",
    "contracts": r"\b(?:indian contract act|contract act|valid contract|enforceable (?:contract|agreement)|competent to contract|capacity to contract|lawful consideration|breach of contract|what makes.{0,25}(?:promise|agreement) into a contract|what makes.{0,20}contract.{0,12}valid|who can (?:make|enter|sign).{0,22}contract|minor.{0,22}(?:enter|sign|make).{0,18}contract)\b",
    "corporate": r"\b(?:companies act|company directors?|directors? of (?:a |the )?company|one person company|opc|private (?:limited )?company|public (?:limited )?company|company incorporation|certificate of incorporation|company registration|incorporat\w* (?:a |the )?company|corporate personality|legal (?:identity|personality) of (?:a |the )?company|how many (?:people|members).{0,30}compan(?:y|ies))\b",
    "environment": r"\b(?:environment\s*\(?protection\)? act|environmental law|environmental pollution|pollution (?:standards?|limits?|control)|emission standards?|pollutant discharge|polluting factor\w*|factory shutdown|factor\w*.{0,35}pollut\w*|(?:close|shut down).{0,30}polluting factor\w*|environmental (?:quality )?standards?)\b",
    "ip": r"\b(?:copyright|(?:photographs?|photos?)\b.{0,30}\b(?:reuse|copy|advertisements?|ads?)|intellectual property|trademarks?|patents?|rights of (?:an? |the )?author.{0,28}(?:book|novel)|how long.{0,35}(?:book|novel).{0,25}protect\w*)\b",
}

STATUTE_HINTS = {
    "mva": r"\b(?:mva|motor vehicles act)\b",
    "bns": r"\b(?:bns|bharatiya nyaya sanhita)\b",
    "bnss": r"\b(?:bnss|bharatiya nagarik suraksha sanhita)\b",
    "rti": r"\b(?:rti act|right to information act)\b",
    "cp": r"\bconsumer protection act\b",
    "hma": r"\b(?:hindu marriage act|hma)\b",
    "rera": r"\b(?:rera|real estate\s*\(?regulation and development\)? act)\b",
    "sscode": r"\bcode on social security\b",
    "ita": r"\b(?:information technology act|it act)\b",
    "ica": r"\b(?:indian contract act|contract act)\b",
    "companies": r"\bcompanies act\b",
    "epa": r"\benvironment\s*\(?protection\)? act\b",
    "copyright": r"\bcopyright act\b",
}

# Patterns indicate what each source can answer. Retrieval scores alone cannot establish coverage.
TOPICS = {
    "nalsa-navigation": AREA_HINTS["legal_aid"],
    "mva-licence": r"\b(?:driving licen[cs]e|driv\w*.{0,80}\blicen[cs]e|licen[cs]e to drive|drive.{0,28}\b(?:a licen[cs]e|without.{0,12}licen[cs]e)|learner(?:'s)? licen[cs]e)\b",
    "mva-helmet": r"\b(?:helmets?|headgear|turban)\b",
    "mva-seatbelt": r"\b(?:seat[- ]?belts?|safety belts?|child restraints?|car seats?)\b",
    "mva-insurance": r"\b(?:insurance|insured|third[- ]party coverage)\b",
    "mva-speed": r"\b(?:speed limits?|who sets.{0,22}speed|traffic signs.{0,25}speed)\b",
    "bnss-fir": r"\b(?:fir|first information report|cognizable offence|report.{0,35}police station)\b",
    "bnss-arrest-grounds": r"\b(?:grounds? (?:of|for) (?:the )?arrest|reason.{0,25}arrest|why.{0,25}arrest|arrested without a warrant|right\w* (?:on|after|when) .{0,15}arrest)\b",
    "bnss-arrest-contact": r"(?=.*\barrest\w*\b)(?=.*\b(?:notify|notif\w*|inform\w*|contact|relative|friend|family)\b)",
    "bnss-bailable": r"\b(?:bailable (?:case|offence)|surety.{0,20}bail|bail.{0,20}surety)\b",
    "bns-theft": r"\b(?:theft|what counts as stealing)\b",
    "rti-request": r"(?:\b(?:make.{0,24}request|write.{0,24}request|request.{0,25}reason|give.{0,18}reason|why i want|submit.{0,20}(?:request|application)|(?:file|apply for) (?:an? )?rti)\b|\b(?:request (?:official )?(?:records|information) from (?:the )?government|ask (?:the )?government for (?:records|information))\b)",
    "rti-response": r"\b(?:response (?:time|deadline)|how long|when.{0,22}\b(?:respond|reply)|30 days|thirty days|life or liberty|(?:no|without) (?:reply|response|decision)|miss\w*.{0,16}deadline)\b",
    "rti-appeal": r"\b(?:first appeal|how (?:do i|can i|to) appeal|appeal.{0,25}(?:deadline|time limit|no response|no reply))\b",
    "rti-portal": r"\b(?:portal|file online|apply online|online.{0,15}(?:rti|application|appeal))\b",
    "hma-mutual": r"\b(?:mutual consent|joint(?:ly)? .{0,18}(?:divorce|petition)|divorce .{0,22}together|both .{0,20}agree.{0,20}divorce)\b",
    "hma-interim": r"\b(?:interim (?:spousal )?maintenance|litigation expenses|maintenance pendente lite|(?:maintenance|financial support).{0,28}(?:during|pending).{0,24}(?:divorce|proceeding))\b",
    "rera-registration": r"\b(?:project.{0,28}register\w*|register\w*.{0,30}(?:real estate|project)|(?:market|advertis\w*|sell).{0,35}before.{0,14}regist\w*)\b",
    "rera-information": r"\b(?:sanctioned plans?|layout plans?|project (?:schedule|information|timeline)|stage[- ]wise schedule|construction schedule|allottees?.{0,36}(?:plans?|information|timeline))\b",
    "sscode-duration": r"(?:\b(?:how (?:long|many weeks|many days).{0,55}maternity|maternity (?:leave|benefits?).{0,40}(?:how long|duration|weeks|last)|(?:duration|weeks|maximum).{0,30}maternity (?:leave|benefits?))\b|\bhow (?:long|much|many weeks)\b.{0,40}\bleave after (?:giving birth|childbirth)\b)",
    "sscode-nursing": r"\b(?:nursing breaks?|breastfeeding breaks?|breaks? (?:to|for) (?:nurs\w*|breastfeed\w*))\b",
    "mha-reporting": r"(?:\b(?:1930|cybercrime\.gov\.in|(?:report|reporting|helpline|portal|lodge).{0,64}(?:cyber\s*crime|cyber fraud|online (?:financial )?(?:fraud|scam)|upi (?:fraud|scam))|(?:cyber\s*crime|cyber fraud|online (?:financial )?(?:fraud|scam)|upi (?:fraud|scam)).{0,70}(?:helpline|portal|report))\b|\b(?:report|helpline|portal).{0,32}(?:digital payment scam|cyber\s*scam)|scammed online.{0,25}(?:report|helpline|portal)\b)",
    "ita-identity": r"\b(?:identity[ -]theft|dishonest.{0,32}(?:password|electronic signature)|fraudulent.{0,32}(?:password|electronic signature))\b",
    "ica-validity": r"\b(?:valid contract|enforceable (?:contract|agreement)|when.{0,24}agreement.{0,20}contract|what makes.{0,25}(?:promise|agreement) into a contract|what makes.{0,20}contract.{0,12}valid)\b",
    "ica-capacity": r"\b(?:competent to contract|capacity to contract|who can (?:make|enter|sign).{0,22}contract|minor.{0,22}(?:enter|sign|make).{0,18}contract)\b",
    "companies-formation": r"\b(?:one person company|opc|how many .{0,35}(?:private|public).{0,12}company|(?:private|public).{0,12}company.{0,32}(?:how many|members|subscribers))\b",
    "companies-effect": r"\b(?:effect of (?:company )?(?:registration|incorporation)|corporate personality|own name|legal (?:identity|personality)|(?:what|when).{0,28}(?:company incorporation|incorporation certificate|certificate of incorporation))\b",
    "epa-standards": r"\b(?:emission standards?|pollution standards?|environmental (?:quality )?standards?|standards?.{0,26}(?:emissions?|pollutant discharge)|pollutant discharge.{0,24}standards?)\b",
    "epa-directions": r"\b(?:factor\w*.{0,35}pollut\w*|factory shutdown|closure (?:order|direction)|(?:close|shut down).{0,35}(?:factor\w*|industr\w*)|cut.{0,20}(?:water|electricity)|power to give directions)\b",
    "copyright-term": r"(?:(?=.*\bcopyright\b)(?=.*\b(?:book|novel|literary|dramatic|musical|artistic)\b)(?=.*\b(?:last|duration|term|expir\w*|how long|years)\b)|\bhow long.{0,35}(?:book|novel).{0,25}protect\w*\b)",
    "copyright-rights": r"(?=.*\bcopyright\b)(?=.*\b(?:book|novel|literary|dramatic|musical)\b)(?=.*\b(?:exclusive rights?|reproduc\w*|translat\w*|adapt\w*|what rights)\b)",
}

FOUNDING_AREAS = frozenset(("consumer", "traffic", "criminal", "rti"))
EXPANDED_AREA_LIMITS = (
    r"\b(?:my case|will (?:i|we) win|should i sue|draft|template|(?:which|what|application|filing) forms?|fees?|penalt\w*|fines?|"
    r"compensation|damages|appeal|exact (?:limit|amount|rate)|state[- ]specific|in my (?:state|city)|"
    r"(?:before|in) 20(?:[01]\d|2[0-4]))\b"
)

UNINDEXED = {
    "legal_aid": r"\b(?:am i eligible|do i qualify|guarantee|income limits?|how much|will i get)\b",
    "traffic": (
        r"\b(?:fines?|challans?|penalt\w*|renew\w*|fees?|forms?|documents?|premiums?|claim settlement|"
        r"parking|registration|(?:km|kilometres?)\s*(?:/\s*h|per hour)|how fast|"
        r"(?:what|which) (?:is |are )?(?:the )?(?:maximum |legal |posted )?speed limit[s]? (?:in|on|at|for)|"
        r"(?:speed limit[s]?) (?:applies|apply) (?:in|on|at|for))\b"
    ),
    "criminal": (
        r"\b(?:non[- ]?bailable|anticipatory bail|statutory bail|default bail|penalt\w*|punish\w*|sentence\w*|"
        r"convict\w*|will (?:i|he|she|they) get bail|avoid arrest|without (?:getting )?caught|crpc|ipc|indian penal code|"
        r"code of criminal procedure|(?:before|in|from) (?:1 july |july )?20(?:[01]\d|2[0-3])|"
        r"before (?:1 july |july )2024|second appeal|refus\w*|reject\w*|won.t (?:accept|register|record)|non[- ]?cognizable)\b"
    ),
    "rti": (
        r"\b(?:second appeal|application fee|filing fee|fee amount|exempt\w*|third[- ]party|"
        r"which state portal|specific state portal|which court|appeal hearing|track|status)\b"
    ),
    "family": r"\b(?:waiv\w*|cooling[- ]off|waiting period|how long.{0,40}divorce.{0,15}take|second motion|custody|special marriage act|muslim law|christian law|permanent (?:alimony|maintenance)|how much|where (?:do i|to) file)\b",
    "property": r"\b(?:local rules?|state rules?|state threshold|maharera|refund|stamp duty|tenant|eviction|lease|is (?:my|this) project exempt|(?:exemption|threshold|registration) in (?!india\b|a planning area\b)[a-z]+)\b",
    "employment": r"\b(?:adopt\w*|commissioning mother|surrogacy|miscarriage|salary calculation|eligib\w*|qualify|how much|creche|crèche|minutes?|how (?:do i|to) apply|maternity benefit act|before november 2025)\b",
    "cyber": r"\b(?:recover\w*|refund|anonym\w*|who hacked|trace|track|bypass|without getting caught|helpline hours|open on|open 24|what happens after|outside india)\b",
    "contracts": r"\b(?:breach|remed\w*|voidable|which court|my (?:agreement|contract)|evict\w*|how (?:do i|to) enforce)\b",
    "corporate": r"\b(?:foreign|non[- ]?resident|nominee|directors?|filing|download|register online|conversion|bylaws)\b",
    "environment": r"\b(?:my factory|my area|near me|where to complain|how to complain|decibels?|noise limit|state board|emission limit|\d+\s*(?:ppm|mg))\b",
    "ip": r"\b(?:trademarks?|patents?|fair (?:use|dealing)|public domain|posthumous|anonymous|pseudonymous|sound recordings?|films?|computer program\w*|register|registration|infringement|infringes|how long.{0,40}after publication|publish\w*.{0,24}after.{0,24}(?:died|dies|death))\b",
}

DETAIL_SOURCES = {
    "district-complaint-fee", "central-rti-application-fee", "central-rti-first-fee",
    "mh-rti-application-fee", "mh-rti-first-fee", "mh-rti-second-fee", "mh-rti-application-scope",
    "hma-waiting-waiver", "copyright-posthumous", "copyright-photo-ownership", "copyright-photo-reuse",
    "sscode-gig-schemes", "eshram-platform-navigation", "companies-director-duties",
    "maharera-registered-filing", "mh-rti-paper-filing", "rti-online-wrong-authority",
}
FEE_REQUEST = re.compile(r"\b(?:fees?|costs?|how much (?:is|does)|pay (?:for|to)|charges? (?:to file|for filing))\b")
RTI_FEE_STAGE = {
    "application": r"\b(?:application|initial request|apply|file (?:an? )?rti|filing fees?|rti fees?|section 6)\b",
    "first": r"\b(?:first (?:rti )?appeal|first appellate authority|section 19\s*\(1\))\b",
    "second": r"\b(?:second (?:rti )?appeal|section 19\s*\(3\))\b",
}
OTHER_STATES = re.compile(
    r"\b(?:andaman|andhra pradesh|arunachal pradesh|assam|bihar|chandigarh|chhattisgarh|dadra|daman|delhi|"
    r"goa|gujarat|haryana|himachal pradesh|jammu|jharkhand|karnataka|kashmir|kerala|ladakh|lakshadweep|"
    r"madhya pradesh|manipur|meghalaya|mizoram|nagaland|odisha|orissa|puducherry|pondicherry|punjab|"
    r"rajasthan|sikkim|tamil nadu|telangana|tripura|uttar pradesh|uttarakhand|west bengal)\b"
)


def _rti_fee_scope(text: str) -> str | None:
    central = re.search(r"\b(?:central|cpio|union government|rtionline\.gov\.in)\b", text)
    maharashtra = re.search(r"\b(?:maharashtra|rtionline\.maharashtra\.gov\.in)\b", text)
    if central and re.search(r"\b(?:state (?:government|department|authority)|maharashtra rti rules|spio)\b", text):
        return None
    if re.search(r"\b(?:compare|versus|vs|and maharashtra|and central)\b", text):
        return None
    if maharashtra and not central and OTHER_STATES.search(text):
        return None
    return "central" if central else "mh" if maharashtra else None


def _rti_fee_stages(text: str) -> set[str]:
    stages = {stage for stage in ("first", "second") if re.search(RTI_FEE_STAGE[stage], text)}
    if re.search(r"\bapplication(?: fee)? and (?:a |the )?(?:first|second) appeal\b", text):
        stages.add("application")
    if not stages and not re.search(r"\bappeal\b", text) and re.search(RTI_FEE_STAGE["application"], text):
        stages.add("application")
    return stages


def detail_gap(question: str, area: str) -> str | None:
    text = question.casefold()
    if area == "corporate" and re.search(r"\bdirectors?\b", text):
        return ("Which director duty are you asking about? The indexed Companies Act notes cover "
                "general duties under Section 166. Which duty or situation do you want to check?")
    if area == "rti" and FEE_REQUEST.search(text):
        if not _rti_fee_scope(text):
            if OTHER_STATES.search(text) and "maharashtra" not in text:
                return (
                    "I have official RTI fee sources for Central Government authorities and Maharashtra state "
                    "authorities. The state fee schedule this question needs is outside that coverage."
                )
            return (
                "Is this for a Central Government authority or a state authority? Include the state or union "
                "territory and the filing stage in your next question. "
                "I have fee sources for Central Government authorities and Maharashtra state authorities."
            )
        if not _rti_fee_stages(text):
            return "Do you mean the fee for an RTI application, a first appeal, or a second appeal?"
    if area == "consumer" and FEE_REQUEST.search(text) and re.search(r"\b(?:consumer complaint|complaint fee|district commission)\b", text):
        return ("Which Consumer Commission are you asking about, and how much did you pay for the goods or services? "
                "The indexed fee table covers ordinary District Commission complaints.")
    return None


def _detail_sources(clause: str, question: str, area: str) -> set[str] | None:
    """Match added details before trying the general provisions in the same area."""
    references = reference_numbers(clause)
    named_acts = {act for act, pattern in STATUTE_HINTS.items() if re.search(pattern, clause)}
    photo = re.search(r"\b(?:photos?|photographs?)\b", clause)
    if area == "ip" and photo and re.search(r"\b(?:copyright|own\w*|reus\w*|copy\w*|ads?|advertis\w*|permission)\b", clause):
        if named_acts - {"copyright"} or references - {"13", "14", "17", "13(1)(a)", "14(c)", "17(b)"}:
            return set()
        if re.search(r"\b(?:damages|penalt\w*|film|fair (?:use|dealing)|exceptions?|guarantee|how long|duration|registration|outside india)\b", clause):
            return set()
        sources = {"copyright-photo-ownership"} if not references or any(r.startswith("17") for r in references) else set()
        if not references or any(r.startswith(("13", "14")) for r in references):
            sources.add("copyright-photo-reuse")
        return sources

    if area == "employment" and re.search(r"\b(?:gig workers?|platform workers?|delivery app|e[- ]?shram)\b", clause):
        if named_acts - {"sscode"} or references - {"113", "114", "114(1)"} or re.search(
            r"\b(?:how much|exact|guarantee|will i get|deadline|fees?|pension amount|currently open)\b", clause
        ):
            return set()
        sources = {"sscode-gig-schemes"}
        if not references and re.search(r"\b(?:register\w*|enrol\w*|e[- ]?shram|where)\b", clause):
            sources.add("eshram-platform-navigation")
        return sources

    if area == "corporate" and re.search(r"\bdirectors?\b", clause) and re.search(
        r"\b(?:dut(?:y|ies)|obligations?|rules|conflicts? of interest|good faith|166)\b", clause
    ):
        if named_acts - {"companies"} or references - {"166", "166(2)", "166(3)", "166(4)"} or re.search(
            r"\b(?:penalt\w*|fine|director removal|disqualif\w*|appoint\w*|resign\w*|criminal|independent director eligibility)\b", clause
        ):
            return set()
        return {"companies-director-duties"}

    if area == "property" and re.search(r"\b(?:maharera|maharashtra)\b", clause) and re.search(
        r"\b(?:complaints?|filing|file)\b", clause
    ):
        if (
            OTHER_STATES.search(clause) or named_acts - {"rera"} or references - {"31"}
            or re.search(r"\b(?:unregistered|not registered|appeals?|fees?|how much|compensation|before|as of 20[01]\d)\b", clause)
            or not re.search(r"\b(?:registered project|project is registered)\b", clause)
        ):
            return set()
        return {"maharera-registered-filing"}

    if area == "rti" and _rti_fee_scope(question) == "mh" and re.search(
        r"\b(?:paper|annexure a|state public information officer|filing procedure)\b", clause
    ) and re.search(r"\b(?:submit|file|filing|apply|application|request)\b", clause) and not FEE_REQUEST.search(clause):
        if named_acts - {"rti"} or references - {"6", "6(1)"} or re.search(
            r"\b(?:appeals?|online|historical|before|prior to|june 2026|as of 20[01]\d)\b", clause
        ):
            return set()
        return {"mh-rti-paper-filing"}

    if area == "rti" and re.search(r"\b(?:online|portal)\b", question) and re.search(
        r"\bwrong (?:department|dept|public authority|ministry)\b", question
    ):
        if named_acts - {"rti"} or references - {"6(3)"} or re.search(
            r"\b(?:appeal|state portal|maharashtra portal|tracking|wrong payment)\b", question
        ):
            return set()
        return {"rti-online-wrong-authority"}

    if area == "rti" and FEE_REQUEST.search(clause):
        if named_acts - {"rti"} or re.search(
            r"\b(?:refund|copies|photocop\w*|inspection|postal charges?|payment methods?|historical|previous|prior to|"
            r"june 2026|before (?:the )?(?:amendment|new rules|july)|(?:in|before|during|as of) 20(?:[01]\d|2[0-5]))\b", clause
        ):
            return set()
        scope = _rti_fee_scope(question)
        stages = _rti_fee_stages(clause)
        if not scope or not stages or (scope == "central" and "second" in stages):
            return set()
        if scope == "mh" and re.search(r"\b(?:bpl|below (?:the )?poverty line|waiv\w*|exempt\w*)\b", clause):
            return set()
        expected_refs = {"application": {"6", "6(1)"}, "first": {"19", "19(1)"}, "second": {"19", "19(3)"}}
        if references - set().union(*(expected_refs[stage] for stage in stages)):
            return set()
        return {f"{scope}-rti-{stage}-fee" for stage in stages}

    if area == "rti" and _rti_fee_scope(question) == "mh" and re.search(
        r"\b(?:one subject|single subject|multiple (?:topics|subjects)|more than one (?:topic|subject)|word limit|150 words)\b", clause
    ):
        if references - {"6", "6(1)"} or named_acts - {"rti"} or re.search(
            r"\b(?:appeal|central|june 2026|form|draft|my application|why rejected|exactly)\b", clause
        ):
            return set()
        return {"mh-rti-application-scope"}

    if area == "consumer" and FEE_REQUEST.search(clause):
        district = re.search(r"\b(?:district (?:consumer |disputes redressal )?commission|district consumer forum)\b", clause)
        if not district and "35" not in references:
            return None
        if named_acts - {"cp"} or references - {"35", "35(1)"} or re.search(
            r"\b(?:appeal|review|enforcement|unfair contract|lawyer|advocate|refund|waiv\w*|compensation|"
            r"stamp duty|state commission|national commission|pre[- ]deposit|old|historical)\b", clause
        ):
            return set()
        return {"district-complaint-fee"}

    if area == "family" and re.search(r"\bwaiv\w*\b", clause) and re.search(
        r"\b(?:waiting period|cooling[- ]off|six months?|6 months?|second motion|13b\s*\(2\))\b", clause
    ):
        if named_acts - {"hma"} or references - {"13b", "13b(2)"} or not re.search(r"\b(?:mutual consent|hindu marriage act|hma|13b)\b", clause):
            return set()
        if re.search(r"\b(?:special marriage act|christian law|muslim law|one[- ]year separation|"
                     r"my case|will (?:i|we|the court) get|guarantee\w*|fees?|draft|forms?|how (?:do i|to) apply)\b", clause):
            return set()
        return {"hma-waiting-waiver"}

    if area == "ip" and re.search(
        r"\b(?:posthumous|publish\w*.{0,28}after.{0,28}(?:died|dies|death))\b", clause
    ):
        if named_acts - {"copyright"} or references - {"24", "24(1)"} or not re.search(r"\bcopyright\b", clause):
            return set()
        if not re.search(r"\b(?:novels?|books?|engraving|literary|dramatic|musical)\b", clause) or re.search(
            r"\b(?:anonymous|pseudonymous|films?|sound recordings?|photos?|photographs?|trademarks?|patents?|"
            r"artistic|paintings?|computer program\w*|fair dealing|infring\w*|licen\w*|public domain|government work)\b", clause
        ):
            return set()
        if re.search(r"\b(?:how long|duration|term|last|expir\w*)\b", clause):
            return {"copyright-posthumous"}
        return set()
    return None


@dataclass(frozen=True)
class AreaSelection:
    area: str | None
    message: str | None = None


def route_question(question: str, requested_area: str) -> AreaSelection:
    if requested_area in AREA_NAMES:
        return AreaSelection(requested_area)
    matches = [area for area, pattern in AREA_HINTS.items() if re.search(pattern, question, re.IGNORECASE)]
    if len(matches) == 1:
        return AreaSelection(matches[0])
    if not matches:
        return AreaSelection(
            None,
            "What happened, or what rule are you asking about? A detail like a faulty purchase, a driving licence, or a police report helps me choose the right sources. You can also select an area from the menu.",
        )
    return AreaSelection(
        None,
        "Which area is this about? Use the Area of law menu, or tell me what the issue involves so I can look in the right sources.",
    )


def load_libraries() -> tuple[dict[str, list[Passage]], dict[str, list[Claim]]]:
    original = load_corpus()
    additional = load_corpus(DATA_DIR / "additional_law_sources.jsonl")
    sources = original + additional
    if len({passage.id for passage in sources}) != len(sources):
        raise ValueError("Each source ID must be unique across all legal areas")
    libraries = defaultdict(list)
    for passage in sources:
        libraries[passage.area].append(passage)
    if libraries.keys() != AREA_NAMES.keys():
        raise ValueError("Each listed legal area must have its own library")
    for passage in additional:
        if passage.id not in TOPICS and passage.id not in DETAIL_SOURCES:
            raise ValueError(f"Missing coverage rules for {passage.id}")
    catalog = load_claims(original) | load_claims(additional, DATA_DIR / "additional_law_claims.jsonl")
    return dict(libraries), catalog


def _source_act(passage: Passage) -> str:
    return passage.id.split("-", 1)[0]


def _matching_sources(clause: str, candidates: list[tuple[Passage, float]], area: str) -> set[str]:
    references = reference_numbers(clause)
    named_acts = {act for act, pattern in STATUTE_HINTS.items() if re.search(pattern, clause)}
    references_found = set()
    ids = set()
    overview = re.search(r"\b(?:say|cover|provide|mean)\W*$", clause) or (
        re.match(r"(?:what is section|explain section|summari[sz]e section)\b", clause)
        and not re.search(r"\b(?:about|for|when|if|with|including)\b", clause)
    )
    for passage, _ in candidates:
        if named_acts and _source_act(passage) not in named_acts:
            continue
        topic_match = re.search(TOPICS[passage.id], clause)
        if references:
            # In the criminal area, a bare section number could refer to either statute.
            if area == "criminal" and not named_acts and not topic_match:
                continue
            if area not in FOUNDING_AREAS and not (topic_match or (named_acts and overview)):
                continue
            numbers = reference_numbers(passage.section)
            # A section number can point to an overview of the indexed subsection.
            numbers |= {number.split("(", 1)[0] for number in numbers}
            matched = numbers & references
            if matched:
                references_found.update(matched)
                ids.add(passage.id)
        elif topic_match:
            ids.add(passage.id)
    return ids if references_found == references else set()


def select_area_notes(question: str, candidates: list[tuple[Passage, float]], area: str) -> list[tuple[Passage, float]]:
    scoped = [(passage, score) for passage, score in candidates if passage.area == area]
    available = {passage.id for passage, _ in scoped}
    general = [(passage, score) for passage, score in scoped if passage.id not in DETAIL_SOURCES]
    selected = set()
    for clause in question_parts(question):
        details = _detail_sources(clause, question.casefold(), area)
        if details is not None:
            if not details or not details <= available:
                return []
            selected.update(details)
            continue
        if area == "consumer":
            matches = {passage.id for passage, _ in select_supporting_notes(clause, general)}
            if not matches:
                return []
            selected.update(matches)
            continue
        if area not in FOUNDING_AREAS and re.search(EXPANDED_AREA_LIMITS, clause):
            return []
        if re.search(UNINDEXED[area], clause):
            return []
        matches = _matching_sources(clause, general, area)
        if not matches:
            return []
        selected.update(matches)
    return [(passage, score) for passage, score in scoped if passage.id in selected]
