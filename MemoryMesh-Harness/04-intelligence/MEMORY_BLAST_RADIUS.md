# Memory Blast Radius — dependency revalidation

Persist typed edges dependent -> prerequisite, DEPENDS_ON and DERIVED_FROM only for traversal. SUPPORTS/CONTRADICTS/SUPERSEDES not automatically dependencies. Dependencies explicitly seeded or user-confirmed proposals; never assume semantic similarity means dependency. On mutation that invalidates/changes definiteness of prerequisite, get graph active at event snapshot (or prior snapshot for old prerequisite edges) and reverse adjacency. For affected old fact IDs (not new value IDs), BFS:
```python
from collections import deque
q = deque((r, 0, [r]) for r in sorted(roots))
seen = set(roots)
impact = []
while q:
    node, depth, path = q.popleft()
    for dependent in sorted(reverse_adj.get(node, [])):
        if dependent in seen:
            continue
        seen.add(dependent)
        impact.append((dependent, depth + 1, path + [dependent]))
        q.append((dependent, depth + 1, path + [dependent]))
```
This returns one deterministic shortest path per impacted node; O(V+E) traversal plus sorting/path materialization; memory O(V+E+output). Detect cycles via seen; no duplicates for diamonds. Scope graph workspace, valid/recorded time. Mark active dependent revisions review_required using same tx timestamp and evidence/event; never change fact value or claim false. If only historical correction, flag affected decisions within affected interval, not all current records; for MVP restrict impact to overlap with mutation interval and disclose coarse review. Graph visual flags and depth/path actual backend output. Test root A, B->A, C->A, D->B,D->C, unrelated E, cycle; expect B,C,D once, E unaffected. Revalidation clearing requires explicit new evidence (optional); no automatic clearing. Cap display, not traversal, within workspace limits.
