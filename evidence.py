"""Check whether retrieved source notes cover the information requested."""

import re

from legal_rag import Passage


# These patterns describe the five original notes and support the historical comparison.
COVERED_REQUESTS = {
    "cp-act-s2-complaint": (
        r"(?:what (?:is|counts as|qualifies as|constitutes) (?:a |an )?(?:consumer )?complaint)"
        r"|\b(?:ground[s]?|alleg\w*|written|writing|written down|deficien\w*|shoddy|faulty)\b"
    ),
    "cp-act-s2-rights": (
        r"\b(?:consumer rights|right to|rights (?:of|as) (?:a )?(?:shopper|consumer|buyer)|"
        r"(?:buyer|shopper|consumer) rights|protections|protection (?:against|from)|safeguard[s]?|redress|hazardous|unsafe|dangerous|"
        r"right[s]? (?:do|does|have)|be heard)\b"
        r"|\b(?:learn|told|know)\b.*\b(?:quality|price|costs|safety)\b"
    ),
    "cp-act-s35": (
        r"\b(?:file|filing|submit|submitting|lodge|lodging|bring)\b.*"
        r"\b(?:complaint|case|grievance|commission|paperwork|electronically|online|together)\b"
        r"|\b(?:complaint|case|grievance)\b.*\b(?:filed|submitted|lodged)\b"
    ),
    "consumer-affairs-nch": (
        r"\b(?:1915|toll[- ]free|pre[- ]litigation|before litigation|web portal)\b"
        r"|\b(?:call|ring|phone|reach|contact|number)\b.*"
        r"\b(?:helpline|hotline|nch|purchase|shopping|grievance|seller|proceedings|court|bought|before)\b"
        r"|\b(?:helpline|hotline|nch)\b.*\b(?:number|online|portal)\b"
        r"|\b(?:what is|is there)\b.{0,35}\b(?:helpline|hotline|nch)\b"
        r"|\b(?:purchase|grievance|seller|shopping)\b.*\b(?:call|ring|phone|web portal)\b"
    ),
    "consumer-affairs-rules": (
        r"\b(?:amendments?|notifications?|(?:acts and )?rules index|index of (?:consumer protection )?acts and rules|revised .{0,35}regulations|"
        r"rules and regulations|changes to .{0,30}(?:rules|regulations))\b"
    ),
}

# Details that require specific evidence beyond the introductory notes.
MISSING_DETAILS = re.compile(
    r"\b(?:fees?|filing costs?|deadline[s]?|time limits?|how long|how soon|how much|minimum|maximum|"
    r"limitation period|(?:what|which) (?:day[s]?|hour[s]?|time[s]?)|opening hours|hours|open on|"
    r"weekend[s]?|holiday[s]?|warranty|refund[s]?|compensation|damages|penalt(?:y|ies)|fine[s]?|"
    r"evidence|attachments?|(?:what|which) (?:documents?|paperwork|forms?)|checklist|step[- ]by[- ]step|"
    r"jurisdiction|(?:which|what) (?:state |district |national )?commission|near me|in my state|"
    r"appeal\w*|status|track|docket|whatsapp|email|e-mail|sms|"
    r"effective date|in force|came into force|(?:what|which) .{0,20}amendments? (?:say|change)|"
    r"advertis\w*|tenant[s]?|landlord[s]?|lease|passport|income tax|"
    r"guarantee[sd]?|will i win|will i get|should i sue|money back|"
    r"(?:order|force|require) .{0,30}\b(?:repair|replace|pay))\b"
)

# Require both a topic and the requested detail. Override a blocker only for the
# exact detail covered by the cited new note, such as NCH hours rather than any hours.
EXPANDED_PATTERNS = {
    "cp-act-s39-remedies": (
        r"(?=.*\b(?:district commission|section 39(?:\(1\))?|consumer commission)\b)"
        r"(?=.*\b(?:remed\w*|repair|fix|replac\w*|refund\w*|return the (?:price|money)|money back|compensation|interest|pay|order)\b)",
        r"refunds?|money back|compensation|(?:order|force|require) .{0,30}\b(?:repair|replace|pay)",
    ),
    "cp-act-s69-limitation": (
        r"\blimitation period\b|(?=.*\b(?:consumer|complaint|section 69)\b)"
        r"(?=.*\b(?:deadline[s]?|time limit[s]?|how much time|how long.{0,32}\b(?:file|lodge|bring)|later filing|"
        r"two[- ]year[s]?|2[- ]year[s]?|cause of action|late filing|file.{0,20}late|file.{0,20}in time)\b)",
        r"deadline[s]?|time limit[s]?|how long|how much|limitation period",
    ),
    "cp-rules-2021-jurisdiction": (
        r"(?=.*\b(?:(?:district|state|national|consumer) commissions?|jurisdiction rules)\b)"
        r"(?=.*\b(?:monetary|pecuniary|threshold[s]?|value|lakh|crore|payment|amount paid|paid for|limit[s]?)\b)",
        r"minimum|maximum|how much|jurisdiction|(?:which|what) (?:state |district |national )?commission",
    ),
    "consumer-affairs-nch-hours": (
        r"(?=.*\b(?:consumer helpline|consumer hotline|nch|1915)\b)"
        r"(?=.*\b(?:hours|open|clos(?:e|es|ing)|sundays?|saturdays?|weekend[s]?|holiday[s]?|"
        r"callback|call back|after 8|when.{0,25}\b(?:call|phone))\b)",
        r"(?:what|which) (?:day[s]?|hour[s]?|time[s]?)|opening hours|hours|open on|weekend[s]?|holiday[s]?",
    ),
    "consumer-affairs-nch-digital": (
        r"(?=.*\b(?:consumer helpline|consumer hotline|nch|1915)\b)(?=.*\b(?:whatsapp|sms|email|e-mail)\b)",
        r"whatsapp|sms|email|e-mail",
    ),
    "cp-ecommerce-r6-marketplace": (
        r"\brule 6\s*\(3\)|(?=.*\b(?:online|e[- ]commerce|marketplace)\b)"
        r"(?=.*\b(?:return\w*|refund\w*|money back|take back)\b)"
        r"(?=.*\b(?:faulty|broken|defect\w*|deficien\w*|spurious|fake|counterfeit|late|delayed|"
        r"not as (?:advertised|described)|(?:different|differs).{0,25}\b(?:listing|advertised))\b)",
        r"refunds?|money back|advertis\w*",
    ),
    "cp-ecommerce-2026-start": (
        r"(?=.*\b2026\b)(?=.*\b(?:e[- ]commerce|online shopping)\b)(?=.*\bamendment\b)"
        r"(?=.*\b(?:start\w*|commence\w*|takes? effect|effective date|(?:into|in) force)\b)",
        r"effective date|in force|came into force",
    ),
}
EXPANDED_REQUESTS = {
    source_id: (re.compile(request), re.compile(covered_detail))
    for source_id, (request, covered_detail) in EXPANDED_PATTERNS.items()
}

UNPROVIDED_DETAILS = re.compile(
    r"\b(?:exact compensation|compensation amount|attach\w*|interpreters?|language support|eviction|rented home)\b"
)

SECTION_NUMBER = r"\d+[a-z]?(?:\s*\(\s*\w+\s*\))*"
REFERENCE = re.compile(rf"\b(?:sections?|secs?\.?)\s*({SECTION_NUMBER}(?:\s*(?:,|and|or)\s*{SECTION_NUMBER})*)")
NEW_QUESTION = re.compile(
    r"[?;]+|(?:,\s+|\s+)(?:and\s+|also\s+|and\s+also\s+)(?=(?:who|what|where|when|why|how|which|can|does|is|do|should|will)\b)"
)


def reference_numbers(text: str) -> set[str]:
    return {
        re.sub(r"\s+", "", number)
        for reference in REFERENCE.findall(text.casefold())
        for number in re.findall(SECTION_NUMBER, reference)
    }


def question_parts(question: str) -> list[str]:
    return [part.strip() for part in NEW_QUESTION.split(question.casefold()) if part.strip()]


def select_supporting_notes(
    question: str, candidates: list[tuple[Passage, float]], *, expanded: bool = True
) -> list[tuple[Passage, float]]:
    """Require coverage for each explicit ask and keep only matching retrieved notes."""
    clauses = question_parts(question)
    available = {passage.id for passage, _ in candidates}
    supported_ids = set()
    for clause in clauses:
        if expanded and UNPROVIDED_DETAILS.search(clause):
            return []
        references = reference_numbers(clause)
        details = [match.group() for match in MISSING_DETAILS.finditer(clause)]
        expanded_matches = {
            source_id: covered_detail
            for source_id, (request, covered_detail) in EXPANDED_REQUESTS.items()
            if expanded and request.search(clause)
        }
        if references:
            covered = set()
            for passage, _ in candidates:
                source_references = reference_numbers(passage.section)
                if expanded and passage.id == "cp-act-s39-remedies":
                    source_references.add("39")
                matched = references & source_references
                allowed_detail = expanded_matches.get(passage.id)
                if details and not all(allowed_detail and allowed_detail.fullmatch(detail) for detail in details):
                    continue
                if matched:
                    supported_ids.add(passage.id)
                    covered.update(matched)
            if covered != references:
                return []
        elif expanded_matches or details:
            if not expanded_matches or not expanded_matches.keys() <= available:
                return []
            if any(not any(rule.fullmatch(detail) for rule in expanded_matches.values()) for detail in details):
                return []
            supported_ids.update(expanded_matches)
        else:
            matches = {
                passage.id for passage, _ in candidates
                if passage.id in COVERED_REQUESTS and re.search(COVERED_REQUESTS[passage.id], clause)
            }
            if not matches:
                return []
            supported_ids.update(matches)

    return [(passage, score) for passage, score in candidates if passage.id in supported_ids]
