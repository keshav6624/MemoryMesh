"""Generate synthetic cases from authored scenario labels without importing the engine."""

import argparse
import json
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
MIX = {
    "update": 50,
    "dispute": 40,
    "historical": 30,
    "context": 30,
    "untrusted": 25,
    "duplicate": 25,
}
DEV_MIX = dict(zip(MIX, (10, 8, 6, 6, 5, 5), strict=True))
START, CHANGE, END = "2026-07-01", "2026-07-10", "2026-07-14"
FIRST, SECOND, THIRD = "2026-07-02", "2026-07-18", "2026-07-20"


def scenario(split, category, index, rng):
    suffix = f"{index:03d}"
    is_test = split == "test"
    entity = ("Dovetail relay " if is_test else "Spruce worker ") + suffix
    old, new = rng.sample(
        ("Java 17", "Java 21", "Java 23")
        if is_test
        else ("Python 3.9", "Python 3.11", "Python 3.13"),
        2,
    )
    events, queries, actions, dependencies = [], [], [], []
    impact, paths = [], []

    def event(
        value,
        record,
        action,
        *,
        env="prod",
        start=START,
        end=None,
        intent="ASSERT",
        authority=3,
        subject=entity,
        prereqs=(),
    ):
        if is_test:
            prose = verb = f"{subject} runs {value} in {env}"
        else:
            prose = verb = f"The {env} runtime on {subject} is {value}"
        if intent == "UPDATE":
            prose = (
                f"{subject} switched to {value} in {env}"
                if is_test
                else f"{subject} migrated to {value} in {env}"
            )
        if intent == "CORRECT":
            prose = "Correction: " + verb
        quote = f"{prose} from {start}" + (f" until {end}" if end else "")
        if prereqs:
            quote += "; depends on " + " and ".join(prereqs)
        quote += "."
        events.append(
            dict(
                text=quote,
                claim=dict(
                    entity=subject,
                    predicate="uses_runtime",
                    value=value,
                    context={"environment": env},
                    evidence_quote=quote,
                    intent=intent,
                    valid_from=start,
                    valid_to=end,
                ),
                recorded_at=record,
                authority=authority,
                source_kind="SIMULATED_FIXTURE" if authority else "UNVERIFIED",
            )
        )
        actions.append(action)

    def query(
        value,
        cites=(),
        *,
        status="ANSWER",
        env="prod",
        history=False,
        valid="2026-07-24",
        known="2026-07-24",
        stale=(),
    ):
        question = (
            f"Which runtime does {entity} use in {env} on {valid}, as known {known}?"
            if is_test
            else f"As of {known}, identify the {env} software runtime for {entity} on {valid}."
        )
        queries.append(
            dict(
                question=question,
                entity=entity,
                predicate="uses_runtime",
                context=env,
                valid_at=valid,
                known_at=known,
                historical=history,
                expected_value=value,
                expected_status=status,
                expected_sources=list(cites),
                stale_values=list(stale),
            )
        )

    if category == "update" and index % 5 == 0:
        b, c, d, unrelated = [
            entity + suffix for suffix in ("/adapter", "/broker", "/consumer", "/monitor")
        ]
        event(old, FIRST, "ACCEPT", prereqs=(d,))
        event(old, "2026-07-03", "ACCEPT", subject=b, prereqs=(entity,))
        event(old, "2026-07-04", "ACCEPT", subject=c, prereqs=(entity,))
        event(old, "2026-07-05", "ACCEPT", subject=d, prereqs=(b, c))
        event(old, "2026-07-06", "ACCEPT", subject=unrelated)
        dependencies = [
            dict(dependent=src, prerequisite=dst, evidence_event=ev, kind="DEPENDS_ON")
            for src, dst, ev in [
                (entity, d, 0),
                (b, entity, 1),
                (c, entity, 2),
                (d, b, 3),
                (d, c, 3),
            ]
        ]
        impact = [b, c, d]
        paths = [[entity, b], [entity, c], [entity, b, d], [entity, c, d]]
    else:
        event(old, FIRST, "ACCEPT")
    if category == "update":
        event(new, SECOND, "SUPERSEDE", start=CHANGE, intent="UPDATE")
        query(new, [-1], stale=[old])
    elif category == "dispute":
        event(new, SECOND, "DISPUTE", start=CHANGE)
        query(None, [0, 1], status="ABSTAIN")
    elif category == "historical":
        event(new, SECOND, "MODIFY", start=CHANGE, end=END, intent="CORRECT")
        query(old, [0], history=True, valid=CHANGE, known="2026-07-17")
        query(new, [1], history=True, valid=CHANGE, known=SECOND)
        query(old, [0], history=True, valid=END, known=SECOND)
    elif category == "context":
        event(new, SECOND, "COEXIST", env="staging", start=CHANGE)
        query(old, [0])
        query(new, [1], env="staging")
        query(None, status="ABSTAIN", env="work")
    elif category == "untrusted":
        event(new, THIRD, "QUARANTINE", start=CHANGE, authority=0)
        query(old, [0])
    elif category == "duplicate":
        event(old, SECOND, "MERGE")
        query(old, [0, 1])
    return dict(
        id=f"{split}-{index:03d}",
        split=split,
        category=category,
        events=events,
        dependencies=dependencies,
        queries=queries,
        expected_actions=actions,
        expected_impact_ids=impact,
        allowed_impact_paths=paths,
    )


def generate(seed):
    rng = Random(seed)
    for split, counts in (("dev", DEV_MIX), ("test", MIX)):
        order = [category for category, n in counts.items() for _ in range(n)]
        rng.shuffle(order)
        cases = [scenario(split, category, index, rng) for index, category in enumerate(order)]
        for case in cases:
            case["seed"] = seed
        path = dataset_path(split)
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            "".join(json.dumps(case, sort_keys=True) + "\n" for case in cases),
            encoding="utf-8",
            newline="\n",
        )
        print(f"{split}: {len(cases)} labeled scenarios")


def dataset_path(split):
    return ROOT / "datasets" / f"synthetic-{split}.jsonl"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    generate(parser.parse_args().seed)
