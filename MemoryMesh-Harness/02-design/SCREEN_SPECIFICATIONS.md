# Screen specifications

| Route | Layout | Critical action | Data contract |
|---|---|---|---|
| / | Sidebar, header, graph, right inspector | select node, try migration | GET graph, memories/{id}, impact |
| /memories | Table + add dialog | text extraction then explicit confirm or structured form | POST extract, ingest; GET memories |
| /conflicts | List + split detail | compare evidence, inspect audit | GET conflicts |
| /timeline | Dual time controls + graph/list | apply valid_at/known_at | GET graph/memories with filters |
| /query | Input + editable structured filters + answer/evidence | retrieve, inspect cited ID | POST query |
| /evaluation | baseline table + report details + stress actions | inspect measured result and inject fixture event | GET evaluation; POST demo/event |

Explorer wireframe: top app bar and small breadcrumb; toolbar 40px; graph flexible height (min 400px); bottom legend. Right inspector sections title/status, exact quote, provenance, validity, history, impact. Conflicts split equally at >=1100px, stacked on mobile. Memories rows include entity, predicate, value, scope, state, source, dates; no more than 8 columns before horizontal scroll. Timeline dates show UTC and snapshot semantics. Query shows abstention rather than empty hallucinated answer. Evaluation displays run ID, split, actual n, median/p95 and failures. Design all loading, no data, offline and error states before adding animation.
