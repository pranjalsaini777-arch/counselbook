"""Build plain-language answers from reviewed claims and their official citations."""

from collections import defaultdict
from dataclasses import dataclass
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

from legal_rag import Passage


CLAIMS_PATH = Path(__file__).resolve().parent / "data" / "answer_claims.jsonl"


@dataclass(frozen=True)
class Claim:
    id: str
    source_id: str
    locator: str
    text: str
    default: bool
    focus: re.Pattern[str] | None


@dataclass(frozen=True)
class Citation:
    number: int
    source_id: str
    title: str
    locator: str
    url: str


@dataclass(frozen=True)
class CitedClaim:
    claim_id: str
    text: str
    citation: Citation


def load_claims(passages: list[Passage], path: Path = CLAIMS_PATH) -> dict[str, list[Claim]]:
    """Require a reviewed default answer for every passage and reject orphaned claims."""
    source_ids = {passage.id for passage in passages}
    grouped: dict[str, list[Claim]] = defaultdict(list)
    seen = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            pattern = row.pop("focus", None)
            claim = Claim(**row, focus=re.compile(pattern, re.IGNORECASE) if pattern else None)
            if not all(isinstance(value, str) and value.strip() for value in (claim.id, claim.locator, claim.text)):
                raise ValueError("Claim ID, text, and locator must be present")
            if claim.source_id not in source_ids or claim.id in seen:
                raise ValueError("Claim source is missing or claim ID is duplicated")
            if not isinstance(claim.default, bool) or (not claim.default and claim.focus is None):
                raise ValueError("A claim must be a default or have a matching pattern")
        except (AttributeError, KeyError, TypeError, ValueError, re.error) as exc:
            raise ValueError(f"Invalid claim on line {line_number}: {exc}") from exc
        seen.add(claim.id)
        grouped[claim.source_id].append(claim)

    uncovered = sorted(source_id for source_id in source_ids if not any(item.default for item in grouped[source_id]))
    if uncovered:
        raise ValueError(f"Sources without a default claim: {', '.join(uncovered)}")
    return dict(grouped)


def _order_with_optional_model(question: str, claims: list[Claim]) -> list[Claim]:
    """Accept only a permutation of reviewed claim IDs. Ignore all model prose."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "").strip()
    if len(claims) < 2 or not api_key or not model:
        return claims

    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": (
                'Rank the supplied claims in order of relevance to the question. Return JSON only, '
                'with the key "claim_ids" and a list containing every supplied ID exactly once.'
            )},
            {"role": "user", "content": json.dumps({
                "question": question,
                "claims": [{"id": claim.id, "text": claim.text} for claim in claims],
            }, ensure_ascii=False)},
        ],
    }
    try:
        request = Request(
            f"{base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read(16_384))
        order = json.loads(data["choices"][0]["message"]["content"])["claim_ids"]
        known = {claim.id: claim for claim in claims}
        if (
            isinstance(order, list)
            and all(isinstance(claim_id, str) for claim_id in order)
            and len(order) == len(known)
            and set(order) == known.keys()
        ):
            return [known[claim_id] for claim_id in order]
    except (OSError, HTTPException, ValueError, TypeError, KeyError, IndexError):
        pass  # An unavailable provider or invalid response falls back to the local order.
    return claims


def compose_answer(
    question: str, evidence: list[tuple[Passage, float]], catalog: dict[str, list[Claim]], *,
    use_model: bool = True, question_by_source: dict[str, str] | None = None
) -> list[CitedClaim]:
    """Choose focused claims for supported passages and number citations server side."""
    selected = []
    sources = {}
    for passage, _ in evidence:
        sources[passage.id] = passage
        claims = catalog[passage.id]
        source_question = (question_by_source or {}).get(passage.id, question)
        focused = [claim for claim in claims if claim.focus and claim.focus.search(source_question)]
        selected.extend(focused or [claim for claim in claims if claim.default])

    if use_model:
        selected = _order_with_optional_model(question, selected)

    citation_numbers = {}
    answer = []
    for claim in selected:
        source = sources[claim.source_id]
        number = citation_numbers.setdefault(source.id, len(citation_numbers) + 1)
        citation = Citation(number, source.id, source.title, claim.locator, source.source_url)
        answer.append(CitedClaim(claim.id, claim.text, citation))
    return answer


def format_answer(claims: list[CitedClaim]) -> str:
    """Plain-text form for API clients. The web app renders the inline links."""
    return "\n".join(f"{claim.text} [{claim.citation.number}]" for claim in claims)
