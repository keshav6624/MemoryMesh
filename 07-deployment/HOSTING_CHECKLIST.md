# Hosting and independent verification

- [ ] User approves hosting cost and provider terms; model ID/quota verified.
- [ ] Container build and startup tested with no secret in image.
- [ ] Persistent volume mounted; DB path writable; backup tested.
- [ ] CPU model weights cached, readiness visible, one worker.
- [ ] HTTPS, origin checks, secure cookie, scoped session, rate limits.
- [ ] Groq consent notice, secret server-side; no public Ollama port.
- [ ] Public URL opens from incognito/mobile with laptop off.
- [ ] Two isolated sessions: updates/reset in one do not affect other.
- [ ] Reload and restart preserve session data; invalid/expired session handled.
- [ ] Before public deployment, verify that the retention policy reclaims expired demo workspaces and preserves active workspaces and evaluation data.
- [ ] Run real claim extraction, NLI conflict, impact, timeline, query; record results.
- [ ] Actual benchmark report visible and not invented.
- [ ] Monitor quota and cost through evaluation period; release pinned.
- [ ] Document URL in README/PPT and check independently.
- [ ] If not deployed, mark DEFERRED and submit local demo/repo honestly.

Record timestamp, commit, host plan and observed memory/latency, issues and evidence. Do not put keys, registration ID or private account screenshots in public report.
