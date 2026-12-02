from dataclasses import replace

import pytest

from app.core.arbitration import Candidate, arbitrate
from app.core.claims import Claim, context_key, instant
from app.schemas.memory import ClaimInput, Context


def proposal(**changes) -> Claim:
    fields = dict(
        entity="  Ｓerver   A ",
        predicate="RUNS",
        context=Context(environment="Production"),
        value="Python 3.12",
        valid_from="2026-11-25",
        intent="UPDATE",
        evidence_quote="Server A migrated to Python 3.12.",
    )
    fields.update(changes)
    return ClaimInput(**fields).normalized(fields["evidence_quote"])


def prior(**changes) -> Candidate:
    return replace(
        Candidate("old", "fact", "prod", "python 3.10", instant("2026-11-01"), None, "ACTIVE", 3),
        **changes,
    )


@pytest.mark.parametrize(
    ("changes", "tier", "rows", "action", "reason"),
    [
        ({"predicate": "depends_on"}, 3, [], "REJECT", "INVALID_CLAIM"),
        ({}, 0, [], "ACCEPT", "NEW_SLOT"),
        ({}, 0, [prior(value="python 3.12", start=instant("2026-11-25"))], "MERGE", "SAME_VALUE"),
        ({}, 0, [prior(context="staging")], "COEXIST", "DIFFERENT_CONTEXT"),
        ({"intent": "ASSERT"}, 0, [prior()], "QUARANTINE", "LOW_AUTHORITY"),
        ({}, 3, [prior()], "SUPERSEDE", "VERIFIED_UPDATE"),
        (
            {
                "intent": "CORRECT",
                "quote": "Correction: Python 3.12.",
                "end": instant("2026-11-27"),
            },
            3,
            [prior()],
            "MODIFY",
            "VERIFIED_CORRECTION",
        ),
        ({"intent": "ASSERT"}, 3, [prior()], "DISPUTE", "AMBIGUOUS_CONFLICT"),
        ({}, 0, [prior()], "QUARANTINE", "LOW_AUTHORITY"),
        ({}, 0, [prior(end=instant("2026-11-25"))], "COEXIST", "NON_OVERLAP"),
        (
            {},
            3,
            [prior(), prior(id="other", value="python 3.7", state="DISPUTED")],
            "DISPUTE",
            "AMBIGUOUS_CONFLICT",
        ),
        ({}, 1, [prior(authority=1)], "DISPUTE", "AMBIGUOUS_CONFLICT"),
        (
            {"intent": "CORRECT", "quote": "Correction: Python 3.12."},
            3,
            [prior()],
            "DISPUTE",
            "AMBIGUOUS_CONFLICT",
        ),
        ({"quote": "Server A uses Python 3.12"}, 3, [prior()], "DISPUTE", "AMBIGUOUS_CONFLICT"),
        (
            {"quote": "Server A has not migrated to Python 3.12"},
            3,
            [prior()],
            "DISPUTE",
            "AMBIGUOUS_CONFLICT",
        ),
        (
            {"quote": "Server A migrated to Python 3.120"},
            3,
            [prior()],
            "DISPUTE",
            "AMBIGUOUS_CONFLICT",
        ),
        ({}, 3, [prior(review_required=True)], "DISPUTE", "AMBIGUOUS_CONFLICT"),
        ({"start": None}, 3, [prior()], "DISPUTE", "UNKNOWN_TIME"),
        ({"predicate": "has_installed_runtime"}, 0, [prior()], "COEXIST", "MULTI_VALUE"),
        ({}, 3, [prior(value="python 3.12")], "DISPUTE", "AMBIGUOUS_CONFLICT"),
    ],
)
def test_policy(changes, tier, rows, action, reason):
    decision = arbitrate(replace(proposal(), **changes), tier, rows)
    assert (decision.action, decision.reason) == (action, reason)


def test_normalization_preserves_version_scope_and_date_precision():
    claim = proposal(value="Python 3.10")
    assert (claim.entity, claim.predicate, claim.context, claim.value) == (
        "server a",
        "uses_runtime",
        "prod",
        "python 3.10",
    )
    assert proposal(value="Python 3.1").value != claim.value
    assert context_key("Prod", "  Team: Ａ ") == "prod:team: a"
    assert claim.precision == "day"
    assert instant("2026-11-25") == instant("2026-11-25T05:30:00+05:30")
    assert proposal(valid_from=None).precision == "unknown"


@pytest.mark.parametrize("eligible_first", [False, True])
def test_duplicate_prefers_eligible_lineage_to_quarantine(eligible_first):
    claim = proposal()
    verified = prior(value=claim.value, start=claim.start)
    weak = replace(verified, id="held", fact_id="other", state="QUARANTINED", authority=0)
    rows = [verified, weak] if eligible_first else [weak, verified]
    decision = arbitrate(claim, 0, rows)
    assert decision.action == "MERGE" and decision.targets == (verified,)


@pytest.mark.parametrize(
    "changes",
    [
        {"predicate": "arbitrary"},
        {"entity": "   "},
        {"valid_from": "Nov 25"},
        {"valid_from": "2026-11-25T12:00:00"},
        {"valid_from": "2026-11-25T12:00:00+03:90"},
        {"valid_to": "2026-11-25"},
        {"valid_to": "2026-11-01"},
        {"predicate": "captions_enabled", "value": "probably"},
        {"context": Context(environment="unknown")},
        {"value": ["3.10", "3.12"]},
    ],
)
def test_invalid_structured_input(changes):
    with pytest.raises(ValueError):
        proposal(**changes)
