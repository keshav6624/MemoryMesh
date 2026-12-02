# Docker build contract

Use multi-stage: Node 22 image builds frontend via `npm ci && npm run build`; Python 3.12 slim runtime installs CPU torch, pinned backend requirements, copies app and dist. Run nonroot if volume ownership supported; set writable /data and model cache. Expose only assigned HTTP port. Use `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1` via shell exec or entrypoint. FastAPI mounts `/assets` and SPA fallback only after API routers; never catch `/api` unknown path as index. Health endpoint no secrets. Pin model revision and warm download at build or startup; readiness false until required models available, optional provider degraded. No model weights in Git. Avoid Groq key in build args or layer. Example run once Dockerfile implemented:
```powershell
docker build -t memorymesh:local .
docker run --rm -p 8000:8000 --env-file .env -v mm-data:/data memorymesh:local
```
Use LLM_PROVIDER=disabled for container smoke without key; local Ollama inside Docker host requires explicit host.docker.internal configuration and is not production. .dockerignore excludes .git/.env/venv/node_modules/DB. Verify static deep link refresh, restart and volume persistence. Record actual image size/RSS. No claim build succeeded until command passes.
