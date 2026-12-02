"""Offline checks for benchmark methodology and label integrity."""

import json
from random import Random

from evaluation.generate_cases import DEV_MIX, MIX, dataset_path, scenario
from evaluation.run_benchmark import baseline, metrics, score


class FixedSimilarity:
    def similarities(self, question, candidates):
        return {key: 0.90 if key == "0" else 0.89 for key, _ in candidates}


def test_cutoff_is_shared_and_recency_weights_are_frozen():
    case = scenario("test", "update", 1, Random(42))
    events = case["events"]
    question = case["queries"][0]
    old, new = [event["claim"]["value"] for event in events]
    semantic = baseline(FixedSimilarity(), events, question)
    recency = baseline(FixedSimilarity(), events, question, recency=True)
    assert semantic[1][0][-1] == old and recency[1][0][-1] == new
    before = {**question, "known_at": "2026-07-17"}
    for weighted in (False, True):
        assert baseline(FixedSimilarity(), events, before, recency=weighted)[1][0][-1] == old


def test_metrics_count_incorrect_definite_answer_against_abstention_gold():
    case = scenario("test", "dispute", 1, Random(42))
    question = case["queries"][0]
    judged = score(case, question, ("ABSTAIN", [], []), 1, "memorymesh", 0)
    wrong = score(
        case, question, ("ANSWER", [("entity", "predicate", "prod", "wrong")], []), 5, "recency", 0
    )
    result = metrics([judged, wrong])
    assert result["correct"] == 1 and result["failed"] == 1
    assert result["abstain_coverage"] == 0.5 and result["selective_accuracy"] == 0
    assert result["p95_ms"] == 5


def test_splits_preserve_authored_gold_and_disjoint_entities():
    entities = []
    for split, mix in (("dev", DEV_MIX), ("test", MIX)):
        cases = [
            json.loads(line)
            for line in dataset_path(split).read_text(encoding="utf-8").splitlines()
        ]
        assert len(cases) == sum(mix.values())
        assert {
            category: sum(case["category"] == category for case in cases) for category in mix
        } == mix
        assert all(case["split"] == split and case["seed"] == 42 for case in cases)
        entities.append({item["claim"]["entity"] for case in cases for item in case["events"]})
    assert entities[0].isdisjoint(entities[1])
