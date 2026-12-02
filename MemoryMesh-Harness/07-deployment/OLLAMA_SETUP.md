# Local inference setup

Install official Windows Ollama https://ollama.com/download/windows. `ollama pull llama3.2:3b` then `ollama run llama3.2:3b`; `/bye` exits interactive. `ollama list` verifies downloaded weights. Test:
```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```
Set `LLM_PROVIDER=ollama`, `LLM_MODEL=llama3.2:3b`, `OLLAMA_BASE_URL=http://127.0.0.1:11434`. Backend calls `/api/chat` via adapter, not browser. Use format JSON schema, context 4096, temp0 and bounded output. Test extraction on actual text and log tokens/time. If slow, reduce context/output, serialize calls, consider `llama3.2:1b` after quality test. Model may use several GB memory plus runtime overhead; measure actual RAM. Stop Ollama to verify fallback: structured entry, NLI and graph remain available if weights cached. Localhost on cloud is cloud, not laptop. Never open port 11434 to Internet. Verify license for Llama model and model provider terms. Docs https://docs.ollama.com/; model https://ollama.com/library/llama3.2. No cloud key required for local.
