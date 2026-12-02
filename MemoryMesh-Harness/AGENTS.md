# Mandatory coding-agent instructions

Read START_HERE, PROJECT_CONTEXT, MASTER_PLAN, PROGRESS, DECISIONS and task-specific contracts before editing. Inspect repository and git status. The human is sole participant; you are a disclosed AI tool, not a teammate or an independent competitor. Do not share code with participants or impersonate the developer.

## Non-negotiable invariants
- React + TS + Vite, FastAPI, SQLite/SQLAlchemy, NetworkX, MiniLM, DeBERTa NLI. Ollama local, configurable Groq hosted. No Streamlit. No extra frameworks without documented approval.
- AI proposes claims; deterministic policy commits them. Never let model output assign source trust, issue SQL, mutate database directly or select session ownership. Validate all schemas. No fake model outputs outside clearly labelled test doubles. No network in unit tests.
- Scope all records, relationships, queries and resets to server-issued workspace session. No public trusted-source escalation except server-owned simulated fixtures explicitly labelled. Bound resource usage. Never commit secrets.
- Temporal intervals are half-open UTC; maintain recorded and valid axes. Never erase history when superseding. Unresolved conflicts abstain. Dependency changes flag review; do not declare dependent facts false. Commit atomic changes.
- UI follows Precision Light tokens; no generic metric-card landing, purple gradients, fabricated graphs or unearned confidence percentages. Render API outputs and accessible states.

## Working protocol
1. Identify milestone and acceptance tests. State files to change; do not alter unrelated code.
2. Implement small vertical slice and tests. Run lint/typecheck and applicable tests; record actual commands, exit codes, failures and limitations.
3. Update PROGRESS, DECISIONS if changed, DEVELOPMENT_LOG and AI_USAGE. Report paths, actual outcomes, manual reproduction and interview explanation. Ask human to review and commit.
4. Do not claim deployed/tested/compliant unless verified. Do not submit, incur charges, publish, install global tools or perform destructive operations without permission. Use approved provider credentials only. Do not expose Ollama publicly.

Stop on contradictions between contracts, report them and suggest a minimal ADR; continue non-conflicting work. Prioritize P0 official outputs over P1 features. A release with honest reduced scope beats a deceptive demo. Mock only at unit-test boundaries; production degraded mode is explicit. No generated fake logs, evidence or timestamps.
