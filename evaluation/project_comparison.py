"""Fixed project-related model probes. Not held out; never overwrite M5 reports.

Run from root with PYTHONPATH=backend. Each provider is isolated, without fallback.
Only --cloud-consent permits sending these sanitized inputs to Groq.
"""

import argparse
import asyncio
import hashlib
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from time import monotonic

from app.core.config import ROOT, Settings
from app.main import create_app
from httpx import ASGITransport, AsyncClient

CASES = ROOT / "evaluation" / "project_cases.json"
REPORT = ROOT / "artifacts" / "reports" / "project-comparison.json"


def matching_claims(actual):
    return [
        dict(
            entity=c["entity"].casefold(),
            predicate=c["predicate"],
            value=c["value"].casefold(),
            context=c["context"]["environment"],
            valid_from=c.get("valid_from"),
            valid_to=c.get("valid_to"),
            intent=c["intent"],
            evidence_quote=c["evidence_quote"],
        )
        for c in actual
    ]


async def run(kind, consent):
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    digest = hashlib.sha256(CASES.read_bytes()).hexdigest()
    report = (
        json.loads(REPORT.read_text())
        if REPORT.exists()
        else dict(dataset_sha256=digest, methodology=cases["methodology"], providers={})
    )
    if report["dataset_sha256"] != digest:
        raise SystemExit("Dataset changed; preserve old report and choose a new version.")
    if kind == "groq" and not consent:
        raise SystemExit("Groq requires --cloud-consent for the fixed sanitized dataset.")
    model = "openai/gpt-oss-20b" if kind == "groq" else "llama3.2:3b"
    result = dict(
        status="incomplete",
        provider=kind,
        model=model,
        started_at=datetime.now(UTC).isoformat(),
        rows=[],
    )
    report["providers"][kind] = result

    def save():
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="mm-project-eval-") as folder:
        # Read credentials only via runtime settings. No secret values enter the report.
        settings = Settings(
            app_env="test",
            db_path=Path(folder) / "evaluation.db",
            llm_provider=kind,
            llm_model=model,
            llm_fallback_enabled=False,
            neural_enabled=False,
        )
        if kind == "groq" and not settings.groq_api_key.get_secret_value().strip():
            result.update(status="not_run", reason="GROQ_UNCONFIGURED")
            save()
            print("groq: not_run (GROQ_UNCONFIGURED)")
            return
        app = create_app(settings)
        async with (
            app.router.lifespan_context(app),
            AsyncClient(
                transport=ASGITransport(app),
                base_url="http://evaluation",
                timeout=70,
                headers={"X-MM-Cloud-Consent": "true" if consent else "false"},
            ) as client,
        ):
            (await client.post("/api/session/project-journey")).raise_for_status()
            for case in cases["cases"]:
                # Reserve two slots for extraction's bounded repair. Never bypass production quota.
                provider = app.state.provider
                recent = [stamp for stamp, _, _ in provider.requests if stamp > monotonic() - 60]
                if len(recent) >= 8:
                    await asyncio.sleep(max(0, recent[-8] + 60.1 - monotonic()))
                start = monotonic()
                extraction = case["kind"] == "extraction"
                response = await client.post(
                    "/api/memories/extract" if extraction else "/api/query",
                    json={"text": case["text"]} if extraction else {"question": case["text"]},
                )
                payload = response.json()
                meta = payload if extraction else payload.get("inference") or {}
                valid = response.status_code == 200 and (
                    "claims" in payload
                    if extraction
                    else payload.get("proposed_filters") is not None
                )
                row = dict(
                    id=case["id"],
                    kind=case["kind"],
                    http_status=response.status_code,
                    schema_and_application_valid=valid,
                    duration_ms=round((monotonic() - start) * 1000, 2),
                    actual_provider=meta.get("provider"),
                    actual_model=meta.get("model"),
                    usage=meta.get("usage"),
                    provider_attempts=meta.get("provider_attempts", []),
                    fully_correct=False,
                    end_to_end_correct=None,
                )
                if valid and extraction:
                    actual = matching_claims(payload["claims"])
                    row["observed"] = actual
                    row["exact_evidence"] = all(c["evidence_quote"] in case["text"] for c in actual)
                    row["fully_correct"] = actual == case["expected_claims"]
                elif valid:
                    actual = {
                        k: v.casefold() if isinstance(v, str) else v
                        for k, v in payload["proposed_filters"].items()
                        if v is not None
                    }
                    row["observed"] = actual
                    row["fully_correct"] = actual == case["expected_filters"]
                    if case.get("expected_answer") is not None and actual:
                        answered = (
                            await client.post("/api/query", json={"filters": actual})
                        ).json()
                        row["end_to_end_correct"] = (
                            answered["status"] == case["expected_answer"]["status"]
                            and [f["value"] for f in answered["facts"]]
                            == case["expected_answer"]["values"]
                        )
                else:
                    row["error"] = (
                        payload.get("error", {}).get("code")
                        if isinstance(payload.get("error"), dict)
                        else None
                    )
                    row["trace"] = payload.get("trace", [])
                result["rows"].append(row)
                save()
                print(
                    f"{kind} {case['id']}: valid={valid} correct={row['fully_correct']}", flush=True
                )
            result.update(
                status="complete",
                completed_at=datetime.now(UTC).isoformat(),
                median_ms=median(r["duration_ms"] for r in result["rows"]),
            )
            result["health"] = app.state.provider.details()
            save()
            print(
                f"{kind}: {sum(r['fully_correct'] for r in result['rows'])}"
                f"/{len(result['rows'])}; median {result['median_ms']:.1f} ms"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=["groq", "ollama"], required=True)
    parser.add_argument("--cloud-consent", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.provider, args.cloud_consent))
