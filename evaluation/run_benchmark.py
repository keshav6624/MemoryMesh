"""Replay a frozen split and compare two raw-event baselines against the real engine."""

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from app.core.claims import instant
from app.core.clock import to_micros, utc_now
from app.core.config import Settings
from app.core.errors import ApiError
from app.database.fixtures import FIXTURE_ID
from app.database.models import Edge, Event, Fact, Revision, Workspace
from app.database.schema import initialize_schema, make_engine
from app.intelligence.assets import MODELS
from app.intelligence.neural import Neural
from app.memory.demo import FixtureEvent
from app.memory.ingestion import apply_fixture
from app.memory.retrieval import query
from app.schemas.memory import ClaimInput, Filters, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from evaluation.generate_cases import ROOT, dataset_path
from evaluation.neural_eval import nli_evaluation

SYSTEMS = ("semantic", "recency", "memorymesh")
WEIGHTS = (0.8, 0.2)


@dataclass(frozen=True, kw_only=True)
class ReplayFixture(FixtureEvent):
    claim: ClaimInput

    def proposal(self):
        return self.claim


def attach_dependencies(db, ws, dependencies, event_rows):
    for edge in dependencies:
        dependent = event_rows[edge["dependent"]]
        prerequisite = event_rows[edge["prerequisite"]]
        db.add(
            Edge(
                id=str(uuid4()),
                workspace_id=ws.id,
                from_fact_id=dependent[0],
                to_fact_id=prerequisite[0],
                kind=edge["kind"],
                valid_from=instant("2026-07-01"),
                tx_from=max(dependent[2], prerequisite[2]),
                provenance_evidence_id=dependent[1],
            )
        )


def replay(engine, case):
    now = utc_now()
    owner = str(uuid4())
    actions, failures, fixture_rows, observed_impacts = [], [], {}, []
    with Session(engine) as db, db.begin():
        ws = Workspace(
            id=owner,
            session_token_hash=owner,
            created_at=now,
            last_seen_at=now,
            expires_at=now + 1_000_000_000,
            fixture_id=FIXTURE_ID,
            clock_mode="SIMULATED",
            simulated_now=instant("2026-07-01"),
        )
        db.add(ws)
        db.flush()
        link_after = max((edge["evidence_event"] for edge in case["dependencies"]), default=-1)
        for index, raw in enumerate(case["events"]):
            claim = ClaimInput.model_validate(raw["claim"])
            if raw["authority"] not in {0, 3} or claim.evidence_quote != raw["text"]:
                raise ValueError("Unexpected evaluator-only fixture format")
            fixture = ReplayFixture(
                raw["recorded_at"],
                claim.value,
                claim.valid_from,
                claim.evidence_quote,
                verified=raw["authority"] == 3,
                claim=claim,
            )
            try:
                with db.begin_nested():
                    result = apply_fixture(db, ws, fixture, f"eval-{index}", str(index), 500)
                    event = db.get(Event, result.event_id)
                    if result.new_revision_ids:
                        revision = db.get(Revision, result.new_revision_ids[-1])
                        fixture_rows.setdefault(
                            claim.entity,
                            (revision.fact_id, event.incoming_evidence_id, event.created_at),
                        )
                    if index == link_after:
                        attach_dependencies(db, ws, case["dependencies"], fixture_rows)
                    observed_impacts.extend(result.impact_paths)
                actions.append(result.action)
            except ApiError as error:
                actions.append("ERROR")
                failures.append(
                    dict(case_id=case["id"], check="ingest", index=index, observed=error.code)
                )
        names = dict(
            db.execute(select(Fact.id, Fact.entity_key).where(Fact.workspace_id == owner)).all()
        )
        # Review state is scored separately from paths using the stored rows.
        reviewed = set(
            db.scalars(
                select(Fact.entity_key)
                .join(Revision, Revision.fact_id == Fact.id)
                .where(
                    Fact.workspace_id == owner,
                    Revision.workspace_id == owner,
                    Revision.tx_to.is_(None),
                    Revision.review_required,
                    Revision.valid_from <= instant("2026-07-24"),
                    (Revision.valid_to.is_(None) | (Revision.valid_to > instant("2026-07-24"))),
                )
            ).all()
        )
    paths = [[names.get(node, node) for node in item["path"]] for item in observed_impacts]
    actual = {names.get(item["fact_id"], item["fact_id"]) for item in observed_impacts}
    return owner, actions, actual, paths, reviewed, failures


def signature(claim):
    return (
        claim["entity"].casefold(),
        claim["predicate"],
        claim["context"]["environment"],
        claim["value"],
    )


def baseline(neural, events, question, recency=False):
    known = question["known_at"]
    eligible = [
        (index, event) for index, event in enumerate(events) if event["recorded_at"] <= known
    ]
    if not eligible:
        return "ABSTAIN", [], []
    scores = neural.similarities(
        question["question"], [(str(idx), event["text"]) for idx, event in eligible]
    )
    if scores is None:
        raise RuntimeError("MiniLM unavailable during raw-event retrieval")
    first, last = (instant(row[1]["recorded_at"]) for row in (eligible[0], eligible[-1]))

    def rank(row):
        index, event = row
        score = scores[str(index)]
        if recency:
            scale = (instant(event["recorded_at"]) - first) / (last - first) if first != last else 0
            score = WEIGHTS[0] * score + WEIGHTS[1] * scale
        return (-score, index)

    _, winner = min(eligible, key=rank)
    return (
        "ANSWER",
        [signature(winner["claim"])],
        [(winner["text"], winner["authority"], instant(winner["recorded_at"]))],
    )


def memorymesh(engine, owner, neural, question):
    fields = {
        key: question[key] for key in ("entity", "predicate", "context", "valid_at", "known_at")
    }
    with Session(engine) as db, db.begin():
        db.connection().exec_driver_sql("BEGIN")
        result = query(
            db,
            db.get(Workspace, owner),
            Query(filters=Filters(**fields), question=question["question"]),
            neural,
        )
    rows = result.facts if result.status == "ANSWER" else result.disputed
    chosen = (
        [r for r in rows if r.id in result.cited_revision_ids]
        if result.status == "ANSWER"
        else rows
    )
    return (
        result.status,
        [signature(r.model_dump()) for r in rows],
        [
            (e.exact_quote, e.authority, to_micros(e.recorded_at))
            for r in chosen
            for e in r.evidence
        ],
    )


def score(case, question, observed, duration, system, index):
    status, rows, evidence = observed
    expected = question["expected_status"]
    value = question["expected_value"]
    slot = (question["entity"].casefold(), question["predicate"], question["context"])
    correct = status == expected and (expected != "ANSWER" or rows == [(*slot, value)])
    stale = (
        not question["historical"]
        and status == "ANSWER"
        and any(row[:3] == slot and row[3] in question["stale_values"] for row in rows)
    )
    sources = question["expected_sources"]
    supported = {
        (event["text"], event["authority"], instant(event["recorded_at"]))
        for event in (case["events"][i] for i in sources)
    }
    provenance = None
    if sources:
        provenance = (
            bool(evidence)
            and set(evidence) <= supported
            and (expected != "ABSTAIN" or set(evidence) == supported)
        )
    return dict(
        case_id=case["id"],
        category=case["category"],
        query_index=index,
        system=system,
        correct=correct,
        stale=stale,
        historical=question["historical"],
        expected_status=expected,
        observed_status=status,
        expected_value=value,
        observed_values=[row[3] for row in rows],
        provenance=provenance,
        overwrite=(status == "ANSWER" and any(row[3] != value for row in rows))
        if case["category"] == "untrusted"
        else None,
        duration_ms=round(duration, 3),
    )


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def latency(values):
    ordered = sorted(values)
    return (
        dict(
            n=len(values),
            median_ms=round(median(ordered), 3),
            p95_ms=round(ordered[ceil(len(ordered) * 0.95) - 1], 3),
        )
        if ordered
        else dict(n=0, median_ms=None, p95_ms=None)
    )


def metrics(rows):
    n = len(rows)
    history = [row for row in rows if row["historical"]]
    current = [row for row in rows if not row["historical"]]
    answers = [row for row in rows if row["observed_status"] == "ANSWER"]
    provenance = [row["provenance"] for row in rows if row["provenance"] is not None]
    adversarial = [row["overwrite"] for row in rows if row["overwrite"] is not None]
    counts = Counter(row["observed_status"] for row in rows)
    correct = sum(row["correct"] for row in rows)
    return dict(
        n=n,
        correct=correct,
        accuracy=fraction(correct, n),
        failed=n - correct,
        stale_count=sum(row["stale"] for row in current),
        stale_rate=fraction(sum(row["stale"] for row in current), len(current)),
        current_n=len(current),
        current_accuracy=fraction(sum(row["correct"] for row in current), len(current)),
        abstain_count=counts["ABSTAIN"],
        abstain_coverage=fraction(counts["ABSTAIN"], n),
        coverage=fraction(len(answers), n),
        selective_accuracy=fraction(sum(row["correct"] for row in answers), len(answers)),
        history_n=len(history),
        history_accuracy=fraction(sum(row["correct"] for row in history), len(history)),
        provenance_n=len(provenance),
        provenance_accuracy=fraction(sum(provenance), len(provenance)),
        overwrite_n=len(adversarial),
        overwrite_prevention=fraction(len(adversarial) - sum(adversarial), len(adversarial)),
        **{k: v for k, v in latency([row["duration_ms"] for row in rows]).items() if k != "n"},
    )


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def peak_memory():
    if os.name == "nt":
        try:
            value = subprocess.check_output(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-Command",
                    f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64",
                ],
                text=True,
                timeout=10,
            )
            return dict(
                bytes=int(value.strip()),
                kind="peak Windows working set",
                scope="benchmark Python process",
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            return None
    import resource

    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(
        bytes=value * (1 if platform.system() == "Darwin" else 1024),
        kind="max RSS",
        scope="benchmark Python process",
    )


def benchmark(cases, neural, engine):
    rows, failures, action_expected, action_correct = [], [], 0, 0
    by_action = defaultdict(lambda: Counter(n=0, correct=0))
    impact = Counter(n=0, nonempty_n=0, exact=0, tp=0, fp=0, fn=0)
    operational = {name: {"cache_cold": [], "warm": []} for name in SYSTEMS}
    for case in cases:
        owner, actions, actual, paths, reviewed, errors = replay(engine, case)
        failures.extend(errors)
        for index, (expected, observed) in enumerate(
            zip(case["expected_actions"], actions, strict=True)
        ):
            action_expected += 1
            action_correct += expected == observed
            by_action[expected].update(n=1, correct=int(expected == observed))
            if expected != observed:
                failures.append(
                    dict(
                        case_id=case["id"],
                        check="action",
                        index=index,
                        expected=expected,
                        observed=observed,
                    )
                )
        expected_ids = {entity.casefold() for entity in case["expected_impact_ids"]}
        allowed_paths = {
            tuple(node.casefold() for node in path) for path in case["allowed_impact_paths"]
        }
        exact = (
            actual == expected_ids
            and reviewed == expected_ids
            and len(paths) == len(expected_ids)
            and all(tuple(path) in allowed_paths for path in paths)
        )
        impact.update(
            n=1,
            nonempty_n=int(bool(expected_ids)),
            exact=int(exact),
            tp=len(actual & expected_ids),
            fp=len(actual - expected_ids),
            fn=len(expected_ids - actual),
        )
        if not exact:
            failures.append(
                dict(
                    case_id=case["id"],
                    check="impact",
                    expected=sorted(expected_ids),
                    observed=sorted(actual),
                    reviewed=sorted(reviewed),
                    paths=paths,
                )
            )
        for index, question in enumerate(case["queries"]):
            operations = {
                "semantic": lambda: baseline(neural, case["events"], question),
                "recency": lambda: baseline(neural, case["events"], question, recency=True),
                "memorymesh": lambda: memorymesh(engine, owner, neural, question),
            }
            for name, run in operations.items():
                neural.vector.cache_clear()
                start = perf_counter()
                observed = run()
                elapsed = (perf_counter() - start) * 1000
                if len(operational[name]["cache_cold"]) < 20:
                    operational[name]["cache_cold"].append(elapsed)
                    start = perf_counter()
                    run()
                    operational[name]["warm"].append((perf_counter() - start) * 1000)
                row = score(case, question, observed, elapsed, name, index)
                rows.append(row)
                if not row["correct"] or row["provenance"] is False:
                    failures.append(
                        dict(
                            case_id=case["id"],
                            check="query",
                            system=name,
                            index=index,
                            expected_status=row["expected_status"],
                            observed_status=row["observed_status"],
                            expected_value=row["expected_value"],
                            observed_values=row["observed_values"],
                            correct=row["correct"],
                            provenance=row["provenance"],
                        )
                    )
    systems = {name: metrics([r for r in rows if r["system"] == name]) for name in SYSTEMS}
    by_category = {
        category: {
            name: metrics([r for r in rows if r["category"] == category and r["system"] == name])
            for name in SYSTEMS
        }
        for category in sorted({case["category"] for case in cases})
    }
    for name, summary in systems.items():
        summary["macro_accuracy"] = mean(item[name]["accuracy"] for item in by_category.values())
        summary.update({label: latency(values) for label, values in operational[name].items()})
    stale_a, stale_c = systems["semantic"]["stale_count"], systems["memorymesh"]["stale_count"]
    return rows, dict(
        systems=systems,
        by_category=by_category,
        failures=failures,
        arbitration=dict(
            n=action_expected,
            correct=action_correct,
            accuracy=fraction(action_correct, action_expected),
            by_action=by_action,
        ),
        blast_radius=dict(
            **impact,
            precision=fraction(impact["tp"], impact["tp"] + impact["fp"]),
            recall=fraction(impact["tp"], impact["tp"] + impact["fn"]),
        ),
        stale_reduction=fraction(stale_a - stale_c, stale_a),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--extraction", type=Path)
    opts = parser.parse_args()
    source = dataset_path(opts.split).read_bytes()
    cases = [json.loads(line) for line in source.splitlines()]
    expected = json.dumps(opts.seed)
    if any(str(case.get("seed")) != expected or case["split"] != opts.split for case in cases):
        raise SystemExit("Split/seed mismatch. Generate the requested cases first.")
    neural = Neural(Settings(_env_file=None, neural_enabled=True, llm_provider="disabled"))
    start = perf_counter()
    neural.vector("Cold model initialization probe.")
    cold_ms = (perf_counter() - start) * 1000
    with TemporaryDirectory(prefix="memorymesh-eval-") as directory:
        engine = make_engine(Path(directory) / "eval.db")
        initialize_schema(engine)
        try:
            rows, report = benchmark(cases, neural, engine)
        finally:
            engine.dispose()
    nli = nli_evaluation(neural)
    nli_sample = nli.pop("latencies_ms")
    nli["cold_first_ms"] = round(nli_sample[0], 3)
    nli["warm"] = latency(nli_sample[1:])
    settings = neural.settings
    metadata = dict(
        run_id=str(uuid4()),
        created_at=datetime.now(UTC).isoformat(),
        git_sha=git("rev-parse", "HEAD"),
        working_tree_dirty=bool(git("status", "--porcelain")),
        dataset_sha256=hashlib.sha256(source).hexdigest(),
        split=opts.split,
        seed=opts.seed,
        config={
            "recency_weights": WEIGHTS,
            "top_k_baselines": 1,
            "engine": "structured replay; MiniLM retrieval; arbitration isolated from NLI and LLM",
            "known_at": "identical cutoff for all",
            "current": "all probes not designated historical",
        },
        models={name: MODELS[name] for name in (settings.embedding_model, settings.nli_model)},
        hardware=dict(
            os=platform.platform(),
            cpu=os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor(),
            logical_cpus=os.cpu_count(),
            python=platform.python_version(),
            device="cpu",
            threads=4,
        ),
        n_cases=len(cases),
        n_queries=len(rows) // len(SYSTEMS),
        case_mix=dict(Counter(c["category"] for c in cases)),
        telemetry=dict(cold_embedding_ms=round(cold_ms, 3), peak_memory=peak_memory(), llm=None),
        nli=nli,
    )
    if opts.extraction:
        data = opts.extraction.read_bytes()
        extract = json.loads(data)
        metadata["extraction"] = {key: value for key, value in extract.items() if key != "cases"}
        metadata["extraction"]["sha256"] = hashlib.sha256(data).hexdigest()
        metadata["telemetry"]["llm"] = [
            dict(id=case["id"], error=case["error"], wall_ms=case["wall_ms"], calls=case["calls"])
            for case in extract["cases"][:3]
        ]
    opts.output.parent.mkdir(parents=True, exist_ok=True)
    csv_path = opts.output.with_suffix(".csv")
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    opts.output.write_text(json.dumps({**metadata, **report}, indent=2) + "\n", encoding="utf-8")
    print(f"{len(cases)} cases, {metadata['n_queries']} questions. Report: {opts.output}")
    for name, system in report["systems"].items():
        print(name, system["correct"], "/", system["n"], "correct;", system["stale_count"], "stale")
    print("NLI macro F1", round(nli["macro_f1"], 3), "| blast radius", report["blast_radius"])


if __name__ == "__main__":
    main()
