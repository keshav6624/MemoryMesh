# Start here — first 60 minutes

1. Check kickoff email and spam for personal deadline, project allocation and registration ID. Public deadline 6 Dec 2026; retain 3 Dec/36 hours as personal target until confirmed. Keep IDs private.
2. Extract harness into a fresh `MemoryMesh` folder; open folder in VS Code. Check `git --version`, `py -3.12 --version`, `node --version`, `npm --version`, `ollama --version`. Use Python 3.11 or 3.12, Node 22 LTS or supported version. See local setup.
3. Run `git init`, inspect `.gitignore`, `git add .`, `git commit -m "Add AI-assisted engineering specifications"`. Do not backdate. Log actual assistance in AI_USAGE.md.
4. Open coding agent at repository root. Paste MASTER_PROMPT.md. Ask for M0 only. Review diff, launch health endpoint, run tests, update PROGRESS, commit.
5. Proceed M1 to M8. Give agent only relevant files plus AGENTS. Never accept a claimed pass without command output or independent verification.

First vertical slice: seed Server A/Python 3.10; submit a structured migration to 3.12; retrieve current and old versions; inspect graph and actual audit record. Do this before Ollama integration or UI polish. At hour 3, provision/test host; don't wait until submission day. At hour 30 freeze features. Submit even if optional cloud deployment fails; provide runnable repo and authentic video.

If context resets: ask agent to read AGENTS, PROGRESS, DECISIONS and git diff, then resume first unpassed milestone. No rewriting working code. No destructive commands on your machine without explicit approval. Ask agent to explain every completed core algorithm in plain English and test it yourself.
