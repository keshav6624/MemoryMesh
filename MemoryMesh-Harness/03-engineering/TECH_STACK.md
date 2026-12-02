# Technology stack and version policy

| Layer | Selected implementation |
|---|---|
| Frontend | React, TypeScript, Vite, React Router, Tailwind/shadcn, Lucide, React Flow, Dagre, TanStack Query, Recharts only if useful |
| Backend | Python 3.11/3.12, FastAPI, Pydantic v2, Uvicorn, SQLAlchemy 2.x |
| Models | sentence-transformers/all-MiniLM-L6-v2; cross-encoder/nli-deberta-v3-xsmall (verify exact card and label map); Ollama llama3.2:3b; Groq configurable model, initially openai/gpt-oss-20b if available |
| Storage | SQLite WAL, NetworkX, NumPy cosine; no vector DB needed |
| Testing | Pytest, httpx, Vitest, optionally Playwright |
| Deployment | multi-stage Docker, Railway or suitable alternative with volume, same-origin SPA |

Install compatible versions after smoke test; lock exact resolved dependencies (`pip freeze` or uv lock and npm lockfile), record Python/Node/model revision/provider ID in run metadata. Prefer CPU PyTorch wheel from official index, avoid CUDA dependencies. Confirm Hugging Face model repo and label mapping via config, no remote code. Hugging Face models are downloaded once; record resolved revision hash. Groq model availability and quotas must be verified live with API key, not assumed. No additional orchestration framework, no GNN or large LLM. Preserve provider interface if swapping. Docs: https://fastapi.tiangolo.com/, https://reactflow.dev/, https://docs.ollama.com/, https://console.groq.com/docs/structured-outputs, https://sbert.net/.
