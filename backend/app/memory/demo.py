from dataclasses import dataclass

from app.core.claims import Intent
from app.schemas.memory import ClaimInput, Context, EventKey


@dataclass(frozen=True)
class FixtureEvent:
    recorded: str
    value: str
    start: str
    quote: str
    environment: str = "prod"
    intent: Intent = "ASSERT"
    end: str | None = None
    verified: bool = True

    def proposal(self) -> ClaimInput:
        return ClaimInput(
            entity="Server A",
            predicate="uses_runtime",
            value=self.value,
            valid_from=self.start,
            valid_to=self.end,
            context=Context(environment=self.environment),
            evidence_quote=self.quote,
            intent=self.intent,
        )


EVENTS: dict[EventKey, FixtureEvent] = {
    "verified_migration": FixtureEvent(
        "2026-11-28",
        "Python 3.12",
        "2026-11-25",
        "Server A migrated to Python 3.12 in prod effective 2026-11-25.",
        intent="UPDATE",
    ),
    "untrusted_conflict": FixtureEvent(
        "2026-11-30",
        "Python 3.9",
        "2026-11-30",
        "An unverified report says Server A uses Python 3.9 in prod.",
        verified=False,
    ),
    "staging_runtime": FixtureEvent(
        "2026-12-01",
        "Python 3.10",
        "2026-12-01",
        "Server A uses Python 3.10 in staging from 2026-12-01.",
        environment="staging",
    ),
    "equal_authority_dispute": FixtureEvent(
        "2026-12-02",
        "Python 3.11",
        "2026-12-02",
        "Server A uses Python 3.11 in prod from 2026-12-02.",
    ),
}
