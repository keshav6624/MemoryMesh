# Feature specification

| ID | Priority | Trigger / result | Acceptance |
|---|---|---|---|
| F1 | P0 | Structured claim with source/context/interval -> atomic event and resolution | DB contains correct revisions, audit |
| F2 | P0 | Text -> proposed claims with exact quotes; confirm | No commit before confirm; degraded manual input |
| F3 | P0 | Candidate search + NLI -> relationship and policy action | Same slot differs, contexts do not collide |
| F4 | P0 | Query at valid/recorded timestamps -> facts or abstain | Late corrections reconstruct old belief |
| F5 | P0 | Click node -> evidence, authority, versions | Real API IDs, no invented evidence |
| F6 | P0 | Change fact -> impacted nodes/decisions | Reverse dependency BFS, review flags |
| F7 | P0 | Conflict page -> compare old/new and reasons | Quarantine/dispute visible, no auto-overwrite |
| F8 | P0 | Query Lab -> filtered evidence and optional generated answer | Every cited ID returned by engine |
| F9 | P0 | Evaluation tab -> actual artifact | missing report displays not run |
| F10 | P0 | Reset own demo -> seeded dataset | Other sessions unchanged |
| F11 | P1 | Natural language query parser and explanations | Typed filter preview; fallback |
| F12 | P1 | Proposed dependency from text | Human confirmation; no auto-persist |

The Memory Passport combines provenance and audit records, not cryptographic proof. Poisoning resistance is policy-based quarantine, not a complete adversarial security guarantee. All features must surface failure states and actual model availability. Acceptance criteria take precedence over visual embellishment.
