"""Reproduce G4 with isolated FastAPI/SQLite and time the production BFS separately."""

import asyncio
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import httpx
import networkx as nx

from app.core.config import Settings
from app.graph.engine import downstream
from app.main import create_app


async def exercise(client):
    async def call(method, path, **kwargs):
        response = await client.request(method, "/api/" + path, **kwargs)
        response.raise_for_status()
        output = response.json()
        # Session cookies stay inside the client.
        print(
            json.dumps(
                dict(
                    method=method,
                    path=path,
                    request=kwargs,
                    status=response.status_code,
                    output=output,
                )
            ),
            flush=True,
        )
        return output

    await call("POST", "session")
    before = await call("GET", "graph")
    names = {n["entity"]: n["id"] for n in before["nodes"]}
    root, service, job = [names[k] for k in ("server a", "service b", "job c")]
    update = await call(
        "POST",
        "demo/event",
        json=dict(event_key="verified_migration", idempotency_key="g4-migration"),
    )
    assert update["affected"] == [service, job]
    impact = await call("GET", "impact/" + root)
    assert [i["path"] for i in impact["items"]] == [[root, service], [root, service, job]]
    after = await call("GET", "graph?include_history=true")
    assert {n["id"] for n in after["nodes"] if n["review_required"]} == {service, job}
    historical = await call("GET", "graph?valid_at=2026-11-26&known_at=2026-11-27")
    assert not any(n["review_required"] for n in historical["nodes"])
    await call(
        "POST", "demo/event", json=dict(event_key="untrusted_conflict", idempotency_key="weak")
    )
    conflicts = await call("GET", "conflicts?state=QUARANTINED")
    assert len(conflicts["items"]) == 1


async def main():
    with TemporaryDirectory() as folder:
        app = create_app(
            Settings(
                _env_file=None,
                db_path=Path(folder) / "g4.db",
                llm_provider="disabled",
                neural_enabled=False,
            )
        )
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://localhost"
            ) as client,
        ):
            await exercise(client)
    for size in (32, 128, 500):
        graph = nx.DiGraph()
        for i in range(1, size):
            graph.add_edge((i - 1) // 2, i)
            if i > 2:
                graph.add_edge((i - 2) // 2, i)
        samples = []
        for _ in range(21):
            start = perf_counter_ns()
            items = downstream(graph, [0])
            samples.append((perf_counter_ns() - start) / 1e6)
            assert len(items) == size - 1
        print(f"BFS {size} nodes {graph.number_of_edges()} edges median {median(samples):.3f} ms")


if __name__ == "__main__":
    asyncio.run(main())
