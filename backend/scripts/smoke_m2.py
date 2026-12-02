"""Use temporary SQLite and actual CPU models and Ollama. No cloud requests."""

import asyncio
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import httpx

from app.core.config import Settings
from app.intelligence.provider import Provider
from app.main import create_app


class ObservedProvider(Provider):
    """Print validated provider output for the synthetic smoke only."""

    async def structured(self, system, data, schema, **options):
        parsed, meta = await super().structured(system, data, schema, **options)
        print(
            "provider output",
            json.dumps(dict(input=data, output=parsed.model_dump(), meta=meta)),
            flush=True,
        )
        return parsed, meta


async def main():
    with TemporaryDirectory() as tmp:
        app = create_app(
            Settings(
                _env_file=None,
                db_path=Path(tmp) / "live.db",
                llm_provider="ollama",
                neural_enabled=True,
            )
        )
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://localhost"
            ) as c,
        ):

            async def post(path, data):
                res = await c.post("/api/" + path, json=data)
                print(
                    json.dumps(
                        dict(path=path, input=data, status=res.status_code, output=res.json())
                    ),
                    flush=True,
                )
                res.raise_for_status()
                return res.json()

            app.state.provider = ObservedProvider(app.state.settings)
            cold = (await c.get("/api/health")).json()
            print("cold", cold, flush=True)
            assert cold["status"] == "degraded" and cold["db"] == "ready"
            neural = app.state.neural
            start = perf_counter()
            scores = neural.similarities(
                "What interpreter runs on the production server?",
                [
                    ("runtime", "The production server runs Python 3.12."),
                    ("other", "The kitchen light is blue."),
                ],
            )
            print(
                "embedding",
                scores,
                "dimensions",
                len(neural.vector("What interpreter runs on the production server?")),
                "ms",
                round(1000 * (perf_counter() - start)),
                flush=True,
            )
            assert scores["runtime"] > scores["other"]
            for a, b in [
                ("The door is open.", "The door is closed."),
                ("A dog is running.", "An animal is moving."),
                ("The door is open.", "The wall is blue."),
            ]:
                start = perf_counter()
                print(
                    "nli",
                    a,
                    b,
                    neural.relation(a, b),
                    "ms",
                    round(1000 * (perf_counter() - start)),
                    flush=True,
                )
            await c.post("/api/session")

            async def event(key):
                return await post("demo/event", dict(event_key=key, idempotency_key=key))

            await event("verified_migration")
            text = "Server A uses Python 3.9 in prod from 2026-11-30."
            proposals = await post("memories/extract", dict(text=text))
            claim = proposals["claims"][0]
            result = await post(
                "memories/ingest", dict(input_text=text, claim=claim, idempotency_key="weak")
            )
            assert result["action"] == "QUARANTINE" and result["nli"]
            filters = dict(entity="Server A", predicate="uses_runtime", context="prod")
            q = "Which interpreter runs on Server A in production?"
            preview = await post("query", dict(question=q))
            reviewed = preview["proposed_filters"]
            assert reviewed and reviewed["entity"] == "server a" and reviewed["context"] == "prod"
            current = await post("query", dict(question=q, filters=reviewed, generate=True))
            assert current["status"] == "ANSWER" and "SEMANTIC_RANKING" in current["trace"]
            assert [row["value"] for row in current["facts"]] == ["Python 3.12"]
            assert current["cited_revision_ids"] == [current["facts"][0]["id"]]
            hist = await post(
                "query",
                dict(filters={**filters, "valid_at": "2026-11-26", "known_at": "2026-11-27"}),
            )
            assert hist["facts"][0]["value"] == "Python 3.10"
            await event("staging_runtime")
            assert (await post("query", dict(filters={"entity": "Server A"})))["status"] == "REVIEW"
            await event("equal_authority_dispute")
            assert (await post("query", dict(filters=filters, generate=True)))[
                "status"
            ] == "ABSTAIN"
            warm = (await c.get("/api/health")).json()
            print("warm", warm, flush=True)
            assert warm["status"] == "ready"
            app.state.settings.ollama_base_url = "http://127.0.0.1:1"
            failed = await c.post("/api/memories/extract", json={"text": text})
            print(
                "provider outage",
                failed.status_code,
                failed.json(),
                (await c.get("/api/health")).json(),
            )
            assert failed.status_code == 503
            recovered = await post(
                "query",
                dict(
                    filters={**filters, "valid_at": "2026-11-26", "known_at": "2026-11-27"},
                    generate=True,
                ),
            )
            assert recovered["provider"] == "deterministic" and recovered["status"] == "ANSWER"
            assert [row["value"] for row in recovered["facts"]] == ["Python 3.10"]
            if os.name == "nt":
                peak = subprocess.check_output(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-Command",
                        f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64",
                    ],
                    text=True,
                )
                print("Backend peak working set bytes", peak.strip())


if __name__ == "__main__":
    asyncio.run(main())
