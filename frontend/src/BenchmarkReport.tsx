import { useState } from 'react'
import type { EvaluationReport } from './services/workspace'

const names: Record<string, string> = {
  semantic: 'Semantic RAG',
  recency: 'Semantic + recency',
  memorymesh: 'MemoryMesh',
}

function percent(value: number | null) {
  return value === null ? '—' : new Intl.NumberFormat('en', { style: 'percent', maximumFractionDigits: 1 }).format(value)
}

export function BenchmarkReport({ report }: { report: EvaluationReport }) {
  const [category, setCategory] = useState('')
  const [system, setSystem] = useState('')
  const results = category ? report.by_category[category] : report.systems
  const failures = report.failures.filter(item => !system || item.system === system)
  return <>
    <section className="panel page-stack">
      <div>
        <h2>Held-out benchmark</h2>
        <p>{report.n_cases} synthetic cases · {report.n_queries} questions per system · Seed {report.seed}</p>
        <p className="mono"><time dateTime={report.created_at}>{report.created_at}</time> · Base commit {report.git_sha.slice(0, 12)}{report.working_tree_dirty ? ' + working-tree changes' : ''}</p>
      </div>
      <label className="inline">Scenario category
        <select value={category} onChange={event => setCategory(event.target.value)}>
          <option value="">All categories</option>
          {Object.keys(report.by_category).map(item => <option key={item}>{item}</option>)}
        </select>
      </label>
      <div className="table-scroll" tabIndex={0} aria-label="Retrieval benchmark comparison">
        <table>
          <thead><tr>{['System', 'Correct / n', 'Historical', 'Stale', 'Abstained', 'Failed', 'Median (ms)', 'p95 (ms)'].map(label => <th key={label} scope="col">{label}</th>)}</tr></thead>
          <tbody>{Object.entries(results).map(([name, values]) => <tr key={name}>
            <th scope="row">{names[name] ?? name}</th>
            <td>{values.correct} / {values.n} ({percent(values.accuracy)})</td>
            <td>{percent(values.history_accuracy)} {values.history_n ? '(' + values.history_n + ')' : ''}</td>
            <td>{values.stale_count}</td><td>{values.abstain_count}</td><td>{values.failed}</td>
            <td>{values.median_ms.toFixed(2)}</td><td>{values.p95_ms.toFixed(2)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      <p className="muted">Same raw events, model and known-at cutoff for each system. Semantic RAG ranks by cosine similarity. The recency variant gives timestamp recency 20% weight. MemoryMesh uses the supplied structured filters and persisted conflict state.</p>
      <details><summary>Run identity and operational details</summary>
        <dl>
          <dt>Run ID</dt><dd><code>{report.run_id}</code></dd>
          <dt>Dataset SHA-256</dt><dd><code>{report.dataset_sha256}</code></dd>
          <dt>First embedding</dt><dd>{report.telemetry.cold_embedding_ms.toFixed(2)} ms</dd>
          {report.telemetry.peak_memory && <><dt>Peak memory</dt><dd>{(report.telemetry.peak_memory.bytes / 1048576).toFixed(1)} MiB · {report.telemetry.peak_memory.kind}</dd></>}
        </dl>
      </details>
    </section>
    <section className="panel page-stack">
      <h2>Separate checks</h2>
      <dl>
        <dt>Arbitration</dt><dd>{report.arbitration.correct} / {report.arbitration.n} expected actions</dd>
        <dt>DeBERTa</dt><dd>Macro F1 {report.nli.macro_f1.toFixed(3)} · {report.nli.n} labeled pairs</dd>
        <dt>Blast Radius</dt><dd>{report.blast_radius.exact} / {report.blast_radius.n} exact sets, paths and flags · {report.blast_radius.nonempty_n} affected scenarios</dd>
        {report.extraction && <><dt>Ollama extraction</dt><dd>{report.extraction.exact_supported} / {report.extraction.supported_n} supported inputs fully correct · {report.extraction.n} total inputs · {report.extraction.errors} errors</dd></>}
      </dl>
    </section>
    <section className="panel page-stack">
      <h2>Failure examples</h2>
      <label className="inline">System<select value={system} onChange={event => setSystem(event.target.value)}>
        <option value="">All checks</option>
        {Object.entries(names).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
      </select></label>
      <p className="muted">{failures.length} checks with a result or provenance mismatch{failures.length > 5 ? ' · First 5 shown' : ''}</p>
      <ul className="plain-list">{failures.slice(0, 5).map((item, index) => <li className="panel-section" key={index}>
        <strong>{item.case_id} · {item.system ? names[item.system] : item.check}</strong>
        {item.expected_status && <p>Expected {item.expected_status} {item.expected_value ?? ''} · Observed {item.observed_status} {item.observed_values?.join(', ')}</p>}
        {item.provenance === false && <p>Provenance mismatch</p>}
      </li>)}</ul>
    </section>
  </>
}
