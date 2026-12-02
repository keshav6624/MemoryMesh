"""Canonical structured claims. Date-only input always means UTC midnight."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Literal, overload

from app.core.clock import to_micros

PREDICATES = frozenset(
    {
        "uses_runtime",
        "has_installed_runtime",
        "requires_runtime",
        "captions_enabled",
        "guidance_mode",
        "deployment_status",
        "depends_on",
    }
)
ENVIRONMENTS = {"global", "prod", "staging", "home", "work"}
MULTIVALUED_PREDICATES = frozenset({"has_installed_runtime"})
Intent = Literal["ASSERT", "UPDATE", "CORRECT"]


def key(text: str) -> str:
    result = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    if not result or any(unicodedata.category(c) == "Cc" for c in result):
        raise ValueError("Expected a nonempty normalized value")
    return result


def predicate_key(text: str) -> str:
    normalized = key(text)
    normalized = {"runs": "uses_runtime"}.get(normalized, normalized)
    if normalized not in PREDICATES:
        raise ValueError("Unsupported structured predicate")
    return normalized


def context_key(environment: str, scope: str | None = None) -> str:
    env = key(environment)
    env = {"production": "prod"}.get(env, env)
    if env not in ENVIRONMENTS:
        raise ValueError("Unsupported environment")
    return env if scope is None else f"{env}:{key(scope)}"


@overload
def instant(text: str) -> int: ...


@overload
def instant(text: None) -> None: ...


def instant(text: str | None) -> int | None:
    if text is None:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        value = datetime.combine(date.fromisoformat(text), time.min, UTC)
    else:
        if not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?"
            r"(Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)",
            text,
        ):
            raise ValueError("Expected an ISO date or timestamp with UTC offset")
        value = datetime.fromisoformat(text)
    return to_micros(value.astimezone(UTC))


@dataclass(frozen=True)
class Claim:
    entity: str
    predicate: str
    context: str
    value: str
    display: str
    start: int | None
    end: int | None
    precision: str
    end_precision: str
    quote: str
    intent: Intent


def normalize(
    *,
    entity: str,
    predicate: str,
    environment: str,
    scope: str | None,
    value: str,
    valid_from: str | None,
    valid_to: str | None,
    evidence_quote: str,
    input_text: str,
    intent: Intent,
) -> Claim:
    if "\x00" in input_text:
        raise ValueError("input_text contains a NUL character")
    if not evidence_quote.strip() or evidence_quote not in input_text:
        raise ValueError("Evidence quote must occur verbatim in input_text")
    start, end = instant(valid_from), instant(valid_to)
    if start is not None and end is not None and start >= end:
        raise ValueError("Valid interval must have positive duration")
    precision = "unknown" if valid_from is None else ("day" if len(valid_from) == 10 else "instant")
    pred = predicate_key(predicate)
    normalized = key(value)
    if pred == "captions_enabled" and normalized not in {"true", "false"}:
        raise ValueError("captions_enabled requires true or false")
    end_precision = "unknown" if valid_to is None else ("day" if len(valid_to) == 10 else "instant")
    return Claim(
        key(entity),
        pred,
        context_key(environment, scope),
        normalized,
        value.strip(),
        start,
        end,
        precision,
        end_precision,
        evidence_quote,
        intent,
    )
