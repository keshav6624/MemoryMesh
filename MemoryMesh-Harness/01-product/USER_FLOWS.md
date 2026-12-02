# User flows

**First visit:** server issues opaque session; loads isolated infrastructure fixture; explorer shows real graph. Choose a node to inspect original quote and source. If initialization fails, show retry, do not fake graph.

**Ingest:** Memories > Add memory > choose structured form or text. Text extraction displays editable proposals, source selector restricted to unverified user input, dates optional; confirm -> backend transaction -> result with action and reason codes -> highlight affected nodes. Demo fixture action buttons use server-owned verified simulated records and are clearly labelled. Duplicate submits use idempotency key.

**Investigate conflict:** open Conflicts -> compare versions, validity, source and NLI output -> view affected graph. Disputed input cannot automatically override existing fact; user can review and add new evidence, no privilege escalation.

**Time travel:** Timeline -> choose valid-at and known-at UTC -> fetch snapshots -> graph and claims reflect both dates; back to now. Unknown date stays unknown; no date silently invented.

**Query:** enter question or structured filters; preview interpreted entity/context/date -> retrieve -> evidence panel and answer/abstention. If cloud inference disabled, deterministic result list remains. **Evaluation:** show actual artifact with run timestamp and hardware; allow safe prebuilt scenario reset. No long benchmark request in public UI.
