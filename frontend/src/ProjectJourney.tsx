import { RequestState, useRead } from './shared'

type Catalog = {
  name: string
  limitations: string[]
  records: { id: string; phase: string; status: string; source: string; quote: string }[]
}

export function ProjectJourney() {
  const data = useRead('project-journey', async signal => {
    const response = await fetch('/api/project-journey', { signal, credentials: 'same-origin' })
    if (!response.ok) throw new Error('Project sources could not be loaded.')
    return await response.json() as Catalog
  })
  return <details className="panel journey-evidence">
    <summary>MemoryMesh — Project Journey · lifecycle evidence</summary>
    <RequestState {...data} />
    {data.data && <>
      <p>Browse the sourced lifecycle below. Explorer and Query Lab contain only the supported runtime claims. No historical effective dates have been invented.</p>
      <p>Try structured filters: entity “Provider routing”, predicate “uses_runtime”, context “global”. Select Provider routing in Explorer to inspect the real dependency paths.</p>
      <details><summary>Scope and limitations</summary><ul>{data.data.limitations.map(line => <li key={line}>{line}</li>)}</ul></details>
      {data.data.records.map(item => <details key={item.id} className="panel-section">
        <summary>{item.phase} · {item.status} · {item.id}</summary>
        <p style={{ overflowWrap: 'anywhere' }}>{item.quote}</p><p className="muted">Source: {item.source}</p>
      </details>)}
    </>}
  </details>
}

type Comparison = { status: string; report?: { methodology: string; providers: Record<string, {
  status: string; model: string; reason?: string; median_ms?: number
  rows: { kind: string; fully_correct: boolean; schema_and_application_valid: boolean }[]
}> } }

export function ProjectComparison() {
  const data = useRead('project-comparison', async signal => {
    const response = await fetch('/api/evaluation/project-comparison', { signal, credentials: 'same-origin' })
    if (!response.ok) throw new Error('Project comparison report could not be loaded.')
    return await response.json() as Comparison
  })
  return <section className="panel page-stack">
    <h2>Project provider comparison</h2>
    <RequestState {...data} />
    {data.data?.status === 'not_run' && <p>Not run. No model comparison measurements exist.</p>}
    {data.data?.report && <>
      <p>{data.data.report.methodology}</p>
      {Object.entries(data.data.report.providers).map(([provider, result]) => <div key={provider}>
        <h3>{provider} · {result.model}</h3>
        <p>{result.status}{result.reason ? ' · ' + result.reason : ''}</p>
        {result.rows.length > 0 && <p>Fully correct: {result.rows.filter(row => row.fully_correct).length}/{result.rows.length} completed probes.
          {' '}Schema and application valid: {result.rows.filter(row => row.schema_and_application_valid).length}/{result.rows.length}.
          {result.median_ms !== undefined && <> Median: {result.median_ms.toFixed(1)} ms.</>}</p>}
      </div>)}
      <p>Separate from the original structured benchmark. These probes do not measure unrestricted narrative accuracy.</p>
    </>}
  </section>
}
