import re
from dataclasses import dataclass
from typing import Literal

from app.core.claims import MULTIVALUED_PREDICATES, Claim, key

Action = Literal[
    "ACCEPT", "MERGE", "SUPERSEDE", "MODIFY", "COEXIST", "QUARANTINE", "DISPUTE", "REJECT"
]


@dataclass(frozen=True)
class Candidate:
    id: str
    fact_id: str
    context: str
    value: str
    start: int | None
    end: int | None
    state: str
    authority: int
    review_required: bool = False


@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str
    targets: tuple[Candidate, ...] = ()


def overlaps(c: Candidate, incoming: Claim) -> bool:
    return (c.end is None or incoming.start is None or incoming.start < c.end) and (
        incoming.end is None or c.start is None or c.start < incoming.end
    )


def arbitrate(claim: Claim | None, authority: int, related: list[Candidate]) -> Decision:
    """Candidates share entity and predicate and are visible at this recorded snapshot."""
    if claim is None or claim.predicate == "depends_on":
        return Decision("REJECT", "INVALID_CLAIM")
    same_slot = [c for c in related if c.context == claim.context]
    equivalent = [
        c
        for c in same_slot
        if (c.value, c.start, c.end) == (claim.value, claim.start, claim.end)
        and (c.state != "QUARANTINED" or authority <= c.authority)
    ]
    if equivalent:
        # A quarantined report can predate independent confirmation of the same claim.
        target = min(equivalent, key=lambda c: (c.state == "QUARANTINED", c.id))
        return Decision("MERGE", "SAME_VALUE", (target,))
    relevant = [c for c in related if c.state != "QUARANTINED"]
    if not relevant:
        return Decision("ACCEPT", "NEW_SLOT")
    candidates = tuple(c for c in same_slot if c.state != "QUARANTINED" and overlaps(c, claim))
    if not candidates:
        reason = (
            "NON_OVERLAP"
            if any(c.context == claim.context for c in relevant)
            else "DIFFERENT_CONTEXT"
        )
        return Decision("COEXIST", reason)
    if claim.predicate in MULTIVALUED_PREDICATES:
        return Decision("COEXIST", "MULTI_VALUE")
    if any(c.authority > authority and c.value != claim.value for c in candidates):
        return Decision("QUARANTINE", "LOW_AUTHORITY", candidates)
    if claim.start is None or any(c.start is None for c in candidates):
        return Decision("DISPUTE", "UNKNOWN_TIME", candidates)
    # Multiple overlapping lineages or an open dispute require review as a group.
    if len(candidates) == 1 and authority >= 2:
        old = candidates[0]
        explicit_update = re.search(
            r"\b(migrated|updated|switched|upgraded|changed)\b", claim.quote, re.I
        )
        correction = re.search(r"\b(corrected|correction|incorrect|mistaken)\b", claim.quote, re.I)
        quote = key(claim.quote)
        uncertain = re.search(r"\b(not|never|may|might|possibly|if|unconfirmed)\b|n't\b", quote)
        confirms_value = re.search(r"(?<!\w)" + re.escape(claim.value) + r"(?!\w|\.\d)", quote)
        if (
            old.state != "DISPUTED"
            and not old.review_required
            and old.value != claim.value
            and not uncertain
            and confirms_value
        ):
            if claim.intent == "UPDATE" and explicit_update:
                return Decision("SUPERSEDE", "VERIFIED_UPDATE", candidates)
            if (
                claim.intent == "CORRECT"
                and correction
                and claim.end is not None
                and old.start <= claim.start
                and (old.end is None or claim.end <= old.end)
            ):
                return Decision("MODIFY", "VERIFIED_CORRECTION", candidates)
    return Decision("DISPUTE", "AMBIGUOUS_CONFLICT", candidates)
