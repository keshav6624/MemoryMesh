# Third-party inventory and license verification

This is a proposed dependency inventory; actual installed versions/licenses must be verified before release. No legal conclusion from this table. Record exact version/revision, license text/URL, attribution obligations, usage and inclusion in repo. Include notices for transitive dependencies as applicable.

| Component | Source to verify | Usage |
|---|---|---|
| React/Vite/TS/Tailwind/shadcn | https://github.com/facebook/react ; https://github.com/vitejs/vite ; https://github.com/microsoft/TypeScript ; https://github.com/tailwindlabs/tailwindcss ; https://github.com/shadcn-ui/ui | frontend |
| React Flow/Dagre/Lucide/Geist | https://github.com/xyflow/xyflow ; https://github.com/dagrejs/dagre ; https://lucide.dev/ ; https://github.com/vercel/geist-font | graph/icons/fonts |
| FastAPI/Pydantic/SQLAlchemy/NetworkX | https://github.com/fastapi/fastapi ; https://github.com/pydantic/pydantic ; https://github.com/sqlalchemy/sqlalchemy ; https://github.com/networkx/networkx | backend |
| SQLite/NumPy/PyTorch/Sentence Transformers | https://sqlite.org/copyright.html ; https://numpy.org/ ; https://pytorch.org/ ; https://sbert.net/ | persistence/inference |
| MiniLM | https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 | embeddings |
| DeBERTa NLI | https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall | NLI; check card and license |
| Ollama/Llama | https://github.com/ollama/ollama ; https://www.llama.com/llama-downloads/ | local; model terms separate |
| Groq/cloud model | https://console.groq.com/docs/ ; provider model card | hosted; terms/ID verify |
| LongMemEval (optional) | https://github.com/xiaowu0162/LongMemEval | separate dataset evaluation |

Record all actual additional dependencies incl. TanStack Query, router, Recharts, pytest, etc. Inspect installed package metadata and upstream licenses; preserve notices. Do not redistribute weights unless allowed. Synthetic data own generation, label as such. Fonts/icons license check, no reference screenshots in app. Remove unused deps from final list. Add actual LICENSE for own code only after user choice; do not license third-party material as own.
