from types import SimpleNamespace

from app.graph.engine import downstream, reverse_graph


def test_diamond_cycle_self_duplicate_and_ineligible_edges():
    def edge(dep, prereq, kind="DEPENDS_ON", end=None):
        return SimpleNamespace(
            from_fact_id=dep, to_fact_id=prereq, kind=kind, valid_from=1, valid_to=end
        )

    edges = [
        edge("B", "A"),
        edge("C", "A"),
        edge("D", "B", "DERIVED_FROM"),
        edge("D", "C"),
        edge("A", "D"),
        edge("A", "A"),
        edge("B", "A"),
        edge("E", "A", "SUPPORTS"),
        edge("F", "A"),
        edge("G", "A", end=2),
    ]
    contexts = dict.fromkeys("ABCDEFG", "prod")
    contexts["F"] = "staging"
    expected = [["A", "B"], ["A", "C"], ["A", "B", "D"]]
    for order in (edges, reversed(edges)):
        result = downstream(reverse_graph(order, contexts, 2), ["A"])
        assert [i["path"] for i in result] == expected
        assert [i["depth"] for i in result] == [1, 1, 2]
