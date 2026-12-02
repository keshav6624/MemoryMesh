import { useState, type ReactNode } from 'react'
import { ChartNoAxesColumn, ShieldAlert } from 'lucide-react'
import { api, errorText, inferenceLabel, type Filters, type QueryResult, type Revision } from './services/workspace'
import { localFallbackEnabled, type Health } from './services/foundation'
import { environments, predicates } from './Memories'
import { EvidenceList, RequestState, Status, TimeFields, Trace, useRead } from './shared'
import { BenchmarkReport } from './BenchmarkReport'

function ClaimSummary({ item, inspect }: { item: Revision; inspect: (id: string) => void }) {
  return <div className="page-stack">
    <div>
      <p className="muted">{item.entity} · {item.context.environment}{item.context.scope && ':' + item.context.scope}</p>
      <h3>{item.value}</h3>
      <p className="mono">{item.predicate}</p>
    </div>
    <Status state={item.state} review={item.review_required} />
    <p className="mono">{item.valid_from ?? 'Unknown'} to {item.valid_to ?? 'Open'} · UTC</p>
    <EvidenceList evidence={item.evidence} />
    <button className="quiet" onClick={() => inspect(item.id)}>Inspect revision</button>
  </div>
}

export function Conflicts({ version, inspect }: { version: number; inspect: (id: string) => void }) {
  const [state, setState] = useState('')
  const [offset, setOffset] = useState(0)
  const [selected, setSelected] = useState<string>()
  const data = useRead(JSON.stringify([version, state, offset]), signal => api.conflicts(state, offset, signal))
  const active = data.data?.items.find(item => item.id === selected) ?? data.data?.items[0]
  return <div className="page-stack">
    <div className="toolbar"><label className="inline">Conflict state<select value={state} onChange={e => { setState(e.target.value); setOffset(0) }}>
      <option value="">All conflicts</option><option value="OPEN">Open disputes</option><option value="QUARANTINED">Quarantined</option><option value="RESOLVED">Resolved</option>
    </select></label></div>
    <RequestState {...data} />
    {data.data && !active && <div className="empty"><ShieldAlert size={26} /><h3>No conflicts in this view</h3><p>Use the demo controls to compare competing claims.</p></div>}
    {active && <>
      <nav aria-label="Conflict records" className="record-list">{data.data?.items.map(item => <button key={item.id} className="row-link" aria-current={item.id === active.id} onClick={() => setSelected(item.id)}>
        {item.incoming.entity} · {item.incoming.value}<small>{item.state}</small>
      </button>)}</nav>
      <section className="panel page-stack">
        <h2>{active.state === 'QUARANTINED' ? 'Quarantined report' : active.state === 'OPEN' ? 'Unresolved dispute' : 'Resolved conflict'}</h2>
        <p className="muted">{active.state === 'QUARANTINED' ? 'The lower-authority report is retained for inspection and excluded from answers.' : active.state === 'OPEN' ? 'Competing claims remain visible. The workspace abstains on an unresolved dispute.' : 'Inspect the recorded resolution and both sources.'}</p>
        <Trace event={active.event} />
        <div className="split"><div><h2>Prior claim</h2><ClaimSummary item={active.old} inspect={inspect} /></div>
          <div><h2>Incoming claim</h2><ClaimSummary item={active.incoming} inspect={inspect} /></div></div>
      </section>
    </>}
    {(offset > 0 || data.data?.items.length === data.data?.limit) && <div className="toolbar">
      <button className="quiet" disabled={!offset} onClick={() => setOffset(offset - 20)}>Previous</button>
      <button className="quiet" disabled={!data.data || data.data.items.length < data.data.limit} onClick={() => setOffset(offset + 20)}>Next</button>
    </div>}
  </div>
}

const queryExamples: { label: string; question: string; filters: Filters }[] = [
  { label: 'Current production runtime', question: 'Which interpreter runs on Server A in production?',
    filters: { entity: 'Server A', predicate: 'uses_runtime', context: 'prod' } },
  { label: 'Runtime as known on Nov 27', question: 'What ran on Server A in production on Nov 26, 2026, as known on Nov 27, 2026?',
    filters: { entity: 'Server A', predicate: 'uses_runtime', context: 'prod', valid_at: '2026-11-26', known_at: '2026-11-27' } },
]

export function QueryLab({ version, inspect, health, offline, demo, refreshed }: {
  version: number; inspect: (id: string) => void; health?: Health; offline: boolean
  demo: boolean; refreshed: () => void
}) {
  const [question, setQuestion] = useState('')
  const [filters, setFilters] = useState<Filters>({})
  const [consent, setConsent] = useState(false)
  const [generate, setGenerate] = useState(false)
  const [showFilters, setShowFilters] = useState(false)
  const [phase, setPhase] = useState<'interpret' | 'query'>()
  const [preview, setPreview] = useState<QueryResult>()
  const [answer, setAnswer] = useState<{ version: number; result: QueryResult }>()
  const result = answer?.version === version ? answer.result : undefined
  const [error, setError] = useState('')
  const context = typeof filters.context === 'string' ? filters.context : [filters.context?.environment, filters.context?.scope].filter(Boolean).join(':')
  const hasFilters = Object.values(filters).some(Boolean)
  const cloud = health?.mode === 'groq'
  const cannotUseModel = offline || !health || health.llm === 'disabled' || health.llm === 'unconfigured'
  const localWithoutConsent = localFallbackEnabled(health) && !consent
  const modelControlsDisabled = cannotUseModel || (cloud && !consent && !localWithoutConsent)
  const modelNote = offline ? 'The API is unreachable. Model controls will return when it reconnects.'
    : health?.llm === 'disabled' ? 'The model provider is disabled. Use structured filters for a cited answer.'
    : health?.llm === 'unconfigured' ? 'The model provider needs server configuration. Structured filters are available.'
    : health?.llm === 'unavailable' ? 'The last model request failed. Retry the preview or use structured filters.'
    : localWithoutConsent ? 'Model requests use local Ollama without cloud consent.'
    : health?.llm === 'not_initialized' ? 'Model readiness is checked on the first request. Structured filters are available immediately.'
    : !health ? 'Checking model availability…' : ''

  function loadExample(example: typeof queryExamples[number]) {
    setQuestion(example.question)
    setFilters(example.filters)
    setShowFilters(true)
    setPreview(undefined)
    setAnswer(undefined)
    setError('')
  }

  async function run(interpret: boolean) {
    setError('')
    setPhase(interpret ? 'interpret' : 'query')
    try {
      const data = await (interpret
        ? api.query({}, question, false, cloud && consent)
        : api.query(filters, question, generate && !modelControlsDisabled, cloud && consent))
      if (interpret) {
        setAnswer(undefined)
        setPreview(data)
        setShowFilters(true)
        if (data.proposed_filters) setFilters(data.proposed_filters)
      } else {
        setPreview(undefined)
        setAnswer({ version, result: data })
      }
    } catch (error) { setError(errorText(error)) }
    finally { setPhase(undefined); refreshed() }
  }

  return <div className="page-stack">
    <section className="panel page-stack query-panel">
      <label className="query-input">Ask a question<textarea value={question} maxLength={8000} placeholder="Which interpreter runs on Server A in production?" rows={3} onChange={e => { setQuestion(e.target.value); setPreview(undefined); setAnswer(undefined) }} disabled={!!phase} /></label>
      {demo && <div className="toolbar query-examples" aria-label="Example queries">
        <span className="muted">Try an example</span>
        {queryExamples.map(example => <button key={example.label} className="quiet" disabled={!!phase} onClick={() => loadExample(example)}>{example.label}</button>)}
      </div>}
      {cloud && <label className="check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> Send this question and eligible evidence to Groq when using model features.</label>}
      <div className="toolbar"><button onClick={() => void run(true)} disabled={!!phase || !question.trim() || modelControlsDisabled} aria-describedby={modelNote ? 'query-model-status' : undefined}>{phase === 'interpret' ? 'Interpreting…' : 'Preview interpretation'}</button></div>
      {modelNote && <p id="query-model-status" className="muted">{modelNote}</p>}
      {preview && <div className="notice" role="status">{preview.proposed_filters
        ? 'Review and edit the proposed filters, then confirm and query.'
        : 'The provider could not propose filters. Enter structured filters below to continue.'}</div>}
      {preview?.inference && <p className="muted">Interpretation · {inferenceLabel(preview.inference)}</p>}
      <div className="query-filters">
        <button type="button" className="quiet" aria-expanded={showFilters} aria-controls="structured-query" onClick={() => setShowFilters(value => !value)}>{showFilters ? 'Hide structured filters' : 'Use structured filters'}</button>
      <form id="structured-query" hidden={!showFilters} className={showFilters ? 'page-stack' : ''} onSubmit={e => { e.preventDefault(); if (!phase) void run(false) }}>
        <fieldset className="form-grid" disabled={!!phase}>
          <legend>Structured filters</legend>
          <label>Entity<input value={filters.entity ?? ''} maxLength={120} onChange={e => setFilters({ ...filters, entity: e.target.value || undefined })} placeholder="e.g. Server A" /></label>
          <label>Predicate<select value={filters.predicate ?? ''} onChange={e => setFilters({ ...filters, predicate: e.target.value || undefined })}>
            <option value="">Any predicate</option>{predicates.map(item => <option key={item}>{item}</option>)}
          </select></label>
          <label>Context<input value={context} maxLength={120} placeholder="e.g. prod or prod:ops" list="query-environments" onChange={e => setFilters({ ...filters, context: e.target.value || undefined })} /></label>
          <datalist id="query-environments">{environments.map(item => <option key={item} value={item} />)}</datalist>
          <TimeFields value={filters} change={times => setFilters({ ...filters, ...times, valid_at: times.valid_at || undefined, known_at: times.known_at || undefined })} />
        </fieldset>
        <label className="check"><input type="checkbox" checked={generate} onChange={e => setGenerate(e.target.checked)} disabled={modelControlsDisabled} aria-describedby={modelNote ? 'query-model-status' : undefined} /> Generate a cited model answer when available</label>
        <div className="toolbar"><button type="submit" disabled={!!phase || (!hasFilters && !!question.trim())}>{phase === 'query' ? 'Querying…' : preview?.proposed_filters ? 'Confirm filters and query' : 'Run structured query'}</button></div>
      </form>
      </div>
    </section>
    <RequestState error={error} />
    {!result && !answer && !preview && !phase && !error && <div className="empty"><h3>No query yet</h3><p>Preview a question or apply structured filters to see answers and their sources.</p></div>}
    {answer && !result && <p role="status" className="notice">The workspace changed. Run the query again for an updated answer.</p>}
    {result && <section className="panel page-stack">
      <div role="status"><h2>{result.status === 'ANSWER' ? 'Answer' : result.status === 'ABSTAIN' ? 'Abstain' : 'Review required'}</h2></div>
      {result.answer ? <p className="answer">{result.answer}</p>
        : <p>{result.status === 'ABSTAIN' ? (result.disputed.length ? 'Competing claims prevent a definitive answer.' : 'No eligible evidence supports an answer.') : 'Review the available claims or refine the context before reaching a conclusion.'}</p>}
      <p className="muted">Provider · {result.inference ? inferenceLabel(result.inference) : result.provider}{result.trace.includes('GENERATION_UNAVAILABLE') && result.status === 'ANSWER' ? ' · Deterministic fallback' : ''}</p>
      <details><summary>Retrieval trace</summary><ul>{result.trace.map((line, index) => <li key={index} className="mono">{line}</li>)}</ul></details>
      {[...result.facts, ...result.disputed].map(item => <article key={item.id} className="panel-section">
        {result.cited_revision_ids.includes(item.id) && <p className="muted">Cited revision</p>}
        <ClaimSummary item={item} inspect={inspect} />
      </article>)}
    </section>}
  </div>
}

export function Evaluation({ version, demo }: { version: number; demo: ReactNode }) {
  const data = useRead('evaluation:' + version, api.evaluation)
  return <div className="page-stack">
    <RequestState {...data} />
    {data.data?.status === 'not_run' && <div className="empty"><ChartNoAxesColumn size={28} /><h3>Evaluation has yet to run</h3><p>Measured baseline results, latency and failure counts will appear after the held-out evaluation.</p></div>}
    {data.data?.status === 'complete' && <BenchmarkReport report={data.data.report} />}
    <ProjectComparison />
    {demo}
  </div>
}
import { ProjectComparison } from './ProjectJourney'
