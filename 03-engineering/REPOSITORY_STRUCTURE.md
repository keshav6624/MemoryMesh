# Application repository structure

```text
MemoryMesh/
  AGENTS.md and harness directories
  frontend/src/{components,features,lib,services,types}/
  frontend/src/App.tsx
  frontend/package.json
  backend/app/{api,core,intelligence,memory,graph,database,schemas}/
  backend/app/main.py
  backend/app/intelligence/providers/{base,ollama_provider,groq_provider,factory}.py
  backend/tests/{unit,integration,model_smoke}/
  backend/requirements.txt
  evaluation/{generate_cases,baselines,run_benchmark,metrics}.py
  datasets/{demo,dev,test}/
  artifacts/{reports,figures}/
  Dockerfile
  .env.example
  .gitignore
```
Use one import root `app` when running from backend. `core` contains pure arbitration and time, `memory` orchestration, `database` persistence. Avoid duplicate business logic in routers/UI. Graph module reads snapshots and returns DTO. Model adapters in intelligence. Tests mirror modules. Actual README top section can be expanded with install/run instructions while preserving harness navigation. Keep docs and code in same repo for traceability; private IDs, local DBs, model weights excluded. Store benchmark reports only after execution and scrub sensitive fields. No committed cloud credentials. Build `frontend/dist` in CI/Docker, not repo.
