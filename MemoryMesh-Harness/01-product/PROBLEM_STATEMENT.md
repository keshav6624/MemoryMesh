# Challenge mapping

Official challenge: SNH-AI-03, conflict-aware long-term AI memory. Source: https://snh.hiringspectov.com/tracks/ai/ (checked 2026-12-02). In plain terms, an agent must manage changes to claims rather than simply append every incoming statement. Temporal validity, provenance, confidence, disagreement, context and dependencies are first-class.

Example: server runtime version changes, old fact remains historically valid; a later unverified message conflicts with the update. Distinguish actual change (new valid interval) from correction (revised knowledge of past interval) and independent context (e.g. staging versus prod). Neither NLI nor recency alone can establish truth. Show a graph, conflict engine, temporal engine, provenance, context-aware retrieval and deliberately conflicting inputs. See traceability matrix for verification paths. Original extensions: impact propagation, explicit abstention and side-by-side evidence UI. Not a claim of first-ever invention.
