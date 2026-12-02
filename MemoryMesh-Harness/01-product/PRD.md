# Product requirements

## Goal
MemoryMesh maintains a trustworthy, time-aware claim store for AI agents. It must answer from active, context-appropriate knowledge; preserve historical knowledge; identify disputes; and show which decisions depend on changed facts. The technical engine is the product; UI is the demonstration client.

## Personas and jobs
Agent developer integrates ingestion/query APIs; reviewer investigates provenance and contradictions; jury injects updates and compares outcomes. Main story: Server A runtime migrated, an unverified conflicting message arrives, dependent deployment needs review. Secondary: synthetic assistive interface preferences by workplace/home.

## Scope
P0: structured and natural language entry (LLM optional degraded mode), candidate retrieval, NLI, deterministic resolution (ACCEPT/MERGE/SUPERSEDE/MODIFY/COEXIST/QUARANTINE/DISPUTE/REJECT), temporal and context queries, evidence, graph, dependency flags, isolation, measured benchmark, demo. P1: LLM narrative, advanced query interpretation, edge suggestions for review, stress lab tabs. P2: keyboard palette, animations, extra scenario, streaming. No accounts, billing, full autonomous truth verification, web crawling, general-purpose note taking.

## Success
All six official outputs proven by tests and actual video; same query returns Python 3.10 historically and 3.12 currently; weak claim cannot overwrite; trusted unresolved conflict returns uncertain; graph marks dependents for review; judge can add own claim. Benchmark targets are goals, not claims: F1 >=.85, current accuracy >=.90, historical >=.85; compare against honest baselines. See acceptance and quality docs. Public deployment recommended, local fallback documented.
