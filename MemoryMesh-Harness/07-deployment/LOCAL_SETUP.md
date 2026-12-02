# Windows local setup

From fresh folder verify `git --version`, `py -3.12 --version`, `node --version`, `npm --version`. Install from official sources if missing. After scaffold creates backend requirements and frontend package files:
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Other terminal `cd frontend; npm ci; npm run dev`. If lock not created yet `npm install` then commit lock. Vite `/api` proxy http://127.0.0.1:8000. Backend config loads `.env` explicitly from repo or backend (choose and document), absolute data path. Local cookie Secure false only on localhost; production true. Install Ollama separately, `ollama pull llama3.2:3b`, run smoke. Verify `Invoke-RestMethod http://127.0.0.1:8000/api/health`. Download HF models via smoke with cache, then test offline. Run pytest and npm build. Do not paste API key into terminal history or commit .env. If execution policy blocks activation, invoke venv python directly as above. No scripts have been executed on user machine by this harness.
