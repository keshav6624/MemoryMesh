import { useEffect, useRef, useState, type ReactNode } from 'react'
import { AlertCircle, History, ShieldCheck, X } from 'lucide-react'
import { api, errorText, type Detail, type Evidence, type Resolution, type State, type Times } from './services/workspace'

export function useRead<T>(key: string, load: (signal: AbortSignal) => Promise<T>) {
  const [retry, setRetry] = useState(0)
  const [result, setResult] = useState<{ key: string; retry: number; data?: T; error?: string }>()
  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal).then(data => {
      if (!controller.signal.aborted) setResult({ key, retry, data })
    }).catch(error => {
      if (!controller.signal.aborted) setResult(previous => ({
        key, retry, data: previous?.key === key ? previous.data : undefined, error: errorText(error),
      }))
    })
    return () => controller.abort()
    // The key identifies the complete request, including its workspace and filters.
  }, [key, retry])
  return {
    data: result?.key === key ? result.data : undefined,
    error: result?.key === key && result.retry === retry ? result.error : undefined,
    refresh: () => setRetry(value => value + 1),
    loading: result?.key !== key || result.retry !== retry,
  }
}

export function RequestState({ loading, error, refresh }: { loading?: boolean; error?: string; refresh?: () => void }) {
  return error ? <div className="notice error" role="alert"><AlertCircle size={16} />{error} {refresh && <button onClick={refresh}>Retry</button>}</div>
    : loading ? <p className="notice muted" role="status">Loading…</p> : null
}

const statusLabels = { ACTIVE: 'Active', HISTORICAL: 'Historical', DISPUTED: 'Disputed', QUARANTINED: 'Quarantined' }
export function Status({ state, review, verified }: { state: State; review?: boolean; verified?: boolean }) {
  return <span className="status-group">
    <span className={'status ' + state.toLowerCase()}>{state === 'HISTORICAL' && <History size={12} />}{statusLabels[state]}</span>
    {verified && <span className="status active"><ShieldCheck size={12} /> Verified source</span>}
    {review && <span className="status warning">Needs review</span>}
  </span>
}

export function TimeFields({ value, change }: { value: Times; change: (times: Times) => void }) {
  return <>
    <label>Valid at (UTC)<input value={value.valid_at ?? ''} maxLength={40} placeholder="YYYY-MM-DD" onChange={e => change({ ...value, valid_at: e.target.value })} /></label>
    <label>Known at (UTC)<input value={value.known_at ?? ''} maxLength={40} placeholder="YYYY-MM-DD" onChange={e => change({ ...value, known_at: e.target.value })} /></label>
  </>
}

export function SnapshotForm({ apply, initial = {} }: { apply: (times: Times) => void; initial?: Times }) {
  const [draft, setDraft] = useState(initial)
  return <form className="toolbar fields snapshot" onSubmit={e => { e.preventDefault(); apply(draft) }}>
    <TimeFields value={draft} change={setDraft} />
    <button type="submit">Apply snapshot</button>
    <button type="button" className="quiet" onClick={() => { setDraft({}); apply({}) }}>Current</button>
  </form>
}

export function EvidenceList({ evidence }: { evidence: (Evidence & { input_text?: string })[] }) {
  return evidence.length ? <div className="evidence-list">{evidence.map(item => <article className="evidence" key={item.evidence_id}>
    <blockquote>{item.exact_quote}</blockquote>
    <p><strong>{item.source_label}</strong> · Tier {item.authority}{item.simulated ? ' · Simulated' : ''}</p>
    <time>{item.recorded_at}</time>
    {item.input_text && item.input_text !== item.exact_quote && <details><summary>Original input</summary><p>{item.input_text}</p></details>}
    <details><summary>Source identifiers</summary><code>{item.source_id}</code><br /><code>{item.evidence_id}</code><p>{item.source_kind}</p></details>
  </article>)}</div> : <p className="muted">No evidence in this snapshot.</p>
}

export function Trace({ event }: { event: Resolution }) {
  return <div className="trace">
    <span className="status">{event.action}</span>
    <span className="muted">{event.reason_codes.map(code => code.replaceAll('_', ' ')).join(' · ')}</span>
    {event.nli && <p>NLI model score ({event.nli.label}) <strong>{event.nli.score.toFixed(3)}</strong> <span className="muted">· {event.nli.model}</span></p>}
  </div>
}

export function Inspector({ id, version, close, select, children }: {
  id: string; version: number; close: () => void; select: (id: string) => void; children?: ReactNode
}) {
  const result = useRead('detail:' + id + ':' + version, signal => api.memory(id, signal))
  const detail: Detail | undefined = result.data
  const current = detail?.revision
  const closeButton = useRef<HTMLButtonElement>(null)
  useEffect(() => { closeButton.current?.focus() }, [])
  return <aside className="inspector" aria-label="Memory inspector" onKeyDown={e => { if (e.key === 'Escape') close() }}>
    <div className="panel-title"><h2>Inspector</h2><button ref={closeButton} className="icon-button" aria-label="Close inspector" onClick={close}><X size={18} /></button></div>
    {children}
    <RequestState {...result} />
    {current && <div className="inspector-content">
      <div><p className="muted">{current.entity} · {current.context.environment}{current.context.scope && ' / ' + current.context.scope}</p><h3>{current.value}</h3><p className="mono">{current.predicate}</p></div>
      <Status state={current.state} review={current.review_required} verified={current.evidence.some(item => item.authority >= 2)} />
      <div className="panel-section"><h3>Provenance</h3><EvidenceList evidence={detail.evidence} /></div>
      <div className="panel-section"><h3>Validity</h3><dl>
        <dt>Valid from</dt><dd>{current.valid_from ?? 'Unknown'}</dd>
        <dt>Valid until</dt><dd>{current.valid_to ?? 'Open'}</dd>
        <dt>Recorded</dt><dd>{current.tx_from}</dd>
        <dt>Recorded until</dt><dd>{current.tx_to ?? 'Open'}</dd>
      </dl></div>
      <div className="panel-section"><h3>Revisions</h3><ul className="plain-list">{[...detail.history].reverse().map(item => <li key={item.id}>
        <button className="row-link" aria-current={item.id === id} onClick={() => select(item.id)}>{item.value}<small>{item.tx_from}</small></button>
      </li>)}</ul></div>
      <div className="panel-section"><h3>Arbitration history</h3>{[...detail.events].reverse().map(event => <div key={event.event_id}><time>{event.recorded_at}</time><Trace event={event} /></div>)}</div>
    </div>}
  </aside>
}
