# Master plan and release sequence

| Milestone | Elapsed hours | Deliverable / gate |
|---|---:|---|
| M0 | 0–2 | Setup, API health, DB schema, fixture and git; G1 |
| M1 | 2–7 | Structured ingestion, policy, source, temporal retrieval; G2 |
| M2 | 7–10 | MiniLM/NLI, Ollama/Groq adapters, schema extraction; G3 |
| M3 | 10–12 | Dependency graph, impact, required outputs; G4 |
| Rest | 12–18 | Sleep and meals; no feature work |
| M4 | 18–25 | React explorer, conflicts, timeline, query, memory entry; G5 |
| M5 | 25–29 | Held-out evaluation, security tests, UI review; G6/G7 |
| M6 | 29–32 | Docker deploy and remote smoke; G8 |
| M7 | 32–34 | Audit, PPT, README, measured telemetry; G9 |
| M8 | 34–36 | Video <=5 min, check links, submit; G10 |

At M0 verify host resources and model/provider access; try a real one-request smoke, no spend without approval. At M3 checkpoint core before sleep. Cut P2 immediately if slipped. At M5 freeze features; if cloud host fails, use local video and complete required form. Public URL optional per form; never claim deployed without verifying. If more official time remains, improve correctness/eval, not scope; stop changes at deadline unless authorized.

Read 05-development/TASKS.md for ordering, 06-quality/QUALITY_GATES.md for evidence. Plan is a budget, not a promise of completion.
