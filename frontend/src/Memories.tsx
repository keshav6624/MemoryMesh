import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { Plus, X } from 'lucide-react'
import { api, errorText, inferenceLabel, type Claim, type Inference, type Resolution, type Revision, type Times } from './services/workspace'
import { RequestState, SnapshotForm, Status, Trace, useRead } from './shared'

export const predicates = ['uses_runtime', 'requires_runtime', 'has_installed_runtime', 'guidance_mode', 'deployment_status', 'captions_enabled']
export const environments = ['prod', 'staging', 'global', 'home', 'work']
const states = ['ACTIVE', 'HISTORICAL', 'DISPUTED', 'QUARANTINED']

export function MemoryTable({ rows, inspect }: { rows: Revision[]; inspect: (id: string) => void }) {
  const [sort, setSort] = useState<'entity' | 'tx_from'>('entity')
  const sorted = [...rows].sort((a, b) => sort === 'entity' ? a.entity.localeCompare(b.entity) : b.tx_from.localeCompare(a.tx_from))
  return rows.length ? <div className="table-scroll" tabIndex={0} aria-label="Memory records">
    <table><thead><tr>
      <th scope="col" aria-sort={sort === 'entity' ? 'ascending' : 'none'}><button className="text-button" onClick={() => setSort('entity')}>Entity ↕</button></th>
      <th scope="col">Predicate / Value</th><th scope="col">Context</th><th scope="col">State</th><th scope="col">Source</th><th scope="col">Valid interval (UTC)</th>
      <th scope="col" aria-sort={sort === 'tx_from' ? 'descending' : 'none'}><button className="text-button" onClick={() => setSort('tx_from')}>Recorded UTC ↕</button></th>
    </tr></thead><tbody>{sorted.map(item => <tr key={item.id}>
      <th scope="row"><button className="text-button" onClick={() => inspect(item.id)}>{item.entity}</button></th>
      <td><strong>{item.value}</strong><br /><small>{item.predicate}</small></td>
      <td>{item.context.environment}{item.context.scope && ':' + item.context.scope}</td>
      <td><Status state={item.state} review={item.review_required} /></td>
      <td>{item.evidence[0]?.source_label ?? '—'}</td>
      <td className="mono">{item.valid_from ?? 'Unknown'}<br />to {item.valid_to ?? 'Open'}</td>
      <td><time>{item.tx_from}</time></td>
    </tr>)}</tbody></table>
  </div> : <div className="empty"><h3>No memories at this snapshot</h3><p>Adjust the filters or choose a different time.</p></div>
}

export function Memories({ version, inspect, add, timeline = false }: {
  version: number; inspect: (id: string) => void; add: () => void; timeline?: boolean
}) {
  const [times, setTimes] = useState<Times>({})
  const [draft, setDraft] = useState({ entity: '', context: '', state: '' })
  const [filters, setFilters] = useState(draft)
  const [page, setPage] = useState(0)
  const data = useRead(JSON.stringify([version, filters, times, page]), signal => api.memories({ ...filters, ...times, offset: page * 25 }, signal))
  return <div className="page-stack">
    {timeline && <>
      <p className="muted">Valid time selects when a claim applies. Known time limits the records to what the workspace had learned by that date. Empty fields use the workspace clock.</p>
      <SnapshotForm apply={value => { setTimes(value); setPage(0) }} />
      <p className="mono">Valid at {times.valid_at || 'workspace clock'} · Known at {times.known_at || 'workspace clock'}</p>
    </>}
    <form className="toolbar fields" onSubmit={e => { e.preventDefault(); setPage(0); setFilters(draft) }}>
      <label>Entity<input value={draft.entity} onChange={e => setDraft({ ...draft, entity: e.target.value })} placeholder="All entities" maxLength={120} /></label>
      <label>Context<input value={draft.context} onChange={e => setDraft({ ...draft, context: e.target.value })} placeholder="e.g. prod or prod:ops" maxLength={120} /></label>
      <label>State<select value={draft.state} onChange={e => setDraft({ ...draft, state: e.target.value })}><option value="">All states</option>{states.map(state => <option key={state}>{state}</option>)}</select></label>
      <button type="submit" className="quiet">Apply filters</button>
      {!timeline && <button type="button" className="quiet" onClick={add}><Plus size={16} /> Add memory</button>}
    </form>
    <RequestState {...data} />
    {data.data && <>
      <MemoryTable rows={data.data.items} inspect={inspect} />
      <div className="toolbar">
        <button className="quiet" disabled={!page} onClick={() => setPage(page - 1)}>Previous</button>
        <span>{data.data.total} {data.data.total === 1 ? 'record' : 'records'} · Page {page + 1}</span>
        <button className="quiet" disabled={(page + 1) * data.data.limit >= data.data.total} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </>}
  </div>
}

const blank: Claim = {
  entity: '', value: '', predicate: 'uses_runtime', context: { environment: 'prod', scope: null },
  intent: 'ASSERT', valid_from: null, valid_to: null, evidence_quote: '',
}

export function MemoryDialog({ close, change, cloud, localFallback }: {
  close: () => void; change: (event: Resolution) => void; cloud: boolean; localFallback: boolean
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [text, setText] = useState('')
  const [claims, setClaims] = useState<Claim[]>([])
  const [picked, setPicked] = useState(0)
  const [warnings, setWarnings] = useState<string[]>([])
  const [inference, setInference] = useState<Inference>()
  const [consent, setConsent] = useState(false)
  const [intent, setIntent] = useState<'extract' | 'save'>()
  const [error, setError] = useState('')
  const [result, setResult] = useState<Resolution>()
  const submission = useRef<{ body: string; key: string }>(null)
  const claim = claims[picked]
  useEffect(() => {
    const element = dialog.current
    const opener = document.activeElement
    element?.showModal()
    return () => {
      element?.close()
      if (opener instanceof HTMLElement) opener.focus()
    }
  }, [])
  function edit(updates: Partial<Claim>) {
    setClaims(entries => entries.map((item, index) => index === picked ? { ...item, ...updates } : item))
  }
  function structured() {
    setClaims([{ ...blank, evidence_quote: text.length <= 1000 ? text : '' }])
    setPicked(0)
    setWarnings([])
    setInference(undefined)
    setError('')
  }
  async function extract() {
    setIntent('extract')
    setError('')
    setWarnings([])
    try {
      const data = await api.extract(text, cloud && consent)
      setClaims(data.claims)
      setPicked(0)
      setWarnings(data.warnings)
      setInference(data)
      if (!data.claims.length) setError('No proposal was returned. Use structured entry to enter your claim.')
    } catch (error) { setError(errorText(error) + ' Structured entry is available below.') }
    finally { setIntent(undefined) }
  }
  async function save() {
    if (!claim.evidence_quote.trim() || !text.includes(claim.evidence_quote)) {
      setError('The evidence quote must appear verbatim in the original input.')
      return
    }
    const body = JSON.stringify([claim, text])
    if (body !== submission.current?.body) submission.current = { body, key: crypto.randomUUID() }
    setIntent('save')
    setError('')
    try {
      const event = await api.ingest(claim, text, submission.current!.key)
      setResult(event)
      change(event)
    } catch (error) { setError(errorText(error)) }
    finally { setIntent(undefined) }
  }
  function cycleFocus(event: KeyboardEvent<HTMLDialogElement>) {
    if (event.key !== 'Tab') return
    const controls = [...event.currentTarget.querySelectorAll<HTMLElement>('button, input, select, textarea, [tabindex]')]
      .filter(control => control.tabIndex >= 0 && !control.matches(':disabled') && control.getClientRects().length)
    const first = controls[0]
    const last = controls.at(-1)
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault()
      last?.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first.focus()
    }
  }
  return <dialog ref={dialog} className="memory-dialog" aria-labelledby="memory-title" onKeyDown={cycleFocus} onCancel={e => { e.preventDefault(); if (!intent) close() }}>
    <div className="panel-title"><h2 id="memory-title">Add memory</h2><button className="icon-button" aria-label="Close add memory" disabled={!!intent} onClick={close}><X size={18} /></button></div>
    {result ? <div className="page-stack"><div role="status"><Trace event={result} /></div>
      <div className="toolbar"><button onClick={close}>Done</button>
        {claims.length > 1 && <button className="quiet" onClick={() => {
          setClaims(entries => entries.filter((_, index) => index !== picked))
          setPicked(0)
          setResult(undefined)
        }}>Review remaining claims</button>}
      </div></div>
      : <div className="page-stack">
        <label>Original evidence<textarea value={text} maxLength={8000} rows={3} placeholder="Paste the statement you want to record." disabled={!!intent} readOnly={!!claim} onChange={e => setText(e.target.value)} /></label>
        {!claim && <>
          {cloud && <label className="check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> Send this text to Groq for extraction.</label>}
          {cloud && localFallback && !consent && <p className="muted">Extraction uses local Ollama without cloud consent.</p>}
          <div className="toolbar"><button disabled={!!intent || !text.trim() || (cloud && !consent && !localFallback)} onClick={() => void extract()}>{intent === 'extract' ? 'Extracting…' : 'Extract claims'}</button>
            <button className="quiet" disabled={!!intent || !text.trim()} onClick={structured}>Use structured entry</button></div>
        </>}
        {inference && <p className="muted">Extraction · {inferenceLabel(inference)}</p>}
        {warnings.length > 0 && <ul className="notice">{warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul>}
        {error && <p className="notice error" role="alert">{error}</p>}
        {claim && <form className="page-stack" onSubmit={e => { e.preventDefault(); if (!intent) void save() }}>
          <h3>Review claim</h3>
          {claims.length > 1 && <label>Proposal to review<select value={picked} disabled={!!intent} onChange={e => setPicked(Number(e.target.value))}>{claims.map((item, index) => <option key={index} value={index}>{index + 1}. {item.entity} · {item.value}</option>)}</select></label>}
          <fieldset className="form-grid" disabled={!!intent}>
            <label>Entity<input required maxLength={120} value={claim.entity} onChange={e => edit({ entity: e.target.value })} /></label>
            <label>Predicate<select value={claim.predicate} onChange={e => edit({ predicate: e.target.value })}>{predicates.map(option => <option key={option}>{option}</option>)}</select></label>
            <label>Value<input required maxLength={240} value={claim.value} onChange={e => edit({ value: e.target.value })} /></label>
            <label>Environment<select value={claim.context.environment} onChange={e => edit({ context: { ...claim.context, environment: e.target.value } })}>{environments.map(option => <option key={option}>{option}</option>)}</select></label>
            <label>Scope<input maxLength={120} value={claim.context.scope ?? ''} onChange={e => edit({ context: { ...claim.context, scope: e.target.value || null } })} /></label>
            <label>Intent<select value={claim.intent} onChange={e => edit({ intent: e.target.value as Claim['intent'] })}><option>ASSERT</option><option>UPDATE</option><option>CORRECT</option></select></label>
            <label>Valid from (UTC)<input maxLength={40} placeholder="YYYY-MM-DD" value={claim.valid_from ?? ''} onChange={e => edit({ valid_from: e.target.value || null })} /></label>
            <label>Valid until (UTC)<input maxLength={40} placeholder="YYYY-MM-DD" value={claim.valid_to ?? ''} onChange={e => edit({ valid_to: e.target.value || null })} /></label>
            <label className="wide">Exact evidence quote<textarea required maxLength={1000} rows={2} value={claim.evidence_quote} onChange={e => edit({ evidence_quote: e.target.value })} /></label>
          </fieldset>
          <p className="muted">Confirm the fields against the original text before saving. Each save submits one reviewed claim at public source tier 0.</p>
          <div className="toolbar"><button disabled={!!intent} type="submit">{intent === 'save' ? 'Saving…' : 'Confirm and save claim'}</button>
            <button className="quiet" type="button" disabled={!!intent} onClick={close}>Cancel</button></div>
        </form>}
      </div>}
  </dialog>
}
