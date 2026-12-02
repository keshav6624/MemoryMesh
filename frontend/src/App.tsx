import { lazy, Suspense, useEffect, useRef, useState, type MouseEvent } from 'react'
import { Activity, ArrowUpRight, ChartNoAxesColumn, Clock3, Database, FlaskConical, GitFork, Network, Plus, ShieldAlert } from 'lucide-react'
import { localFallbackEnabled, openWorkspace, readHealth, type Health, type Workspace } from './services/foundation'
import { api, errorText, type DemoEvent, type Graph, type Impact, type Resolution, type Times } from './services/workspace'
import { Inspector, RequestState, Trace } from './shared'
import { Memories, MemoryDialog } from './Memories'
import { Conflicts, Evaluation, QueryLab } from './Pages'
import { ProjectJourney } from './ProjectJourney'
import './graphNodes.css'

const Explorer = lazy(() => import('./Explorer').then(module => ({ default: module.Explorer })))

const routes = [
  { path: '/', label: 'Explorer', icon: Network },
  { path: '/memories', label: 'Memories', icon: Database },
  { path: '/conflicts', label: 'Conflicts', icon: ShieldAlert },
  { path: '/timeline', label: 'Timeline', icon: Clock3 },
  { path: '/query', label: 'Query Lab', icon: FlaskConical },
  { path: '/evaluation', label: 'Evaluation', icon: ChartNoAxesColumn },
]
const descriptions: Record<string, string> = {
  '/': 'Trace memory relationships, evidence and downstream changes.',
  '/memories': 'Review recorded claims and add evidence to the workspace.',
  '/conflicts': 'Compare competing claims and their arbitration history.',
  '/timeline': 'Reconstruct what applied at a date and what was known then.',
  '/query': 'Retrieve claims with context and auditable citations.',
  '/evaluation': 'Inspect measured baselines and replay synthetic cases.',
}
const demoEvents: { key: DemoEvent; label: string }[] = [
  { key: 'verified_migration', label: 'Try trusted migration' },
  { key: 'untrusted_conflict', label: 'Try untrusted contradiction' },
  { key: 'staging_runtime', label: 'Add staging runtime' },
  { key: 'equal_authority_dispute', label: 'Open equal-authority dispute' },
]

function normalizedRoute() {
  const value = window.location.pathname.replace(/\/$/, '') || '/'
  return routes.some(route => route.path === value) ? value : '/'
}

function formatTime(time: string) {
  return time.replace('T', ' ').replace(/(\.\d+)?(?:Z|\+00:00)$/, ' UTC')
}

export default function App() {
  const [route, setRoute] = useState(normalizedRoute)
  const [workspace, setWorkspace] = useState<Workspace>()
  const [health, setHealth] = useState<Health>()
  const [healthError, setHealthError] = useState(false)
  const [workspaceError, setWorkspaceError] = useState('')
  const [opening, setOpening] = useState(true)
  const [clock, setClock] = useState('')
  const [version, setVersion] = useState(0)
  const [times, setTimes] = useState<Times>({})
  const [selected, setSelected] = useState<string>()
  const [adding, setAdding] = useState(false)
  const [demoBusy, setDemoBusy] = useState(false)
  const [demoResult, setDemoResult] = useState<Resolution>()
  const [demoError, setDemoError] = useState('')
  const [eventImpact, setEventImpact] = useState<Impact>()
  const heading = useRef<HTMLHeadingElement>(null)
  const inspectorOpener = useRef<HTMLElement>(null)
  const active = routes.find(item => item.path === route) ?? routes[0]

  function refreshHealth() {
    void readHealth().then(data => { setHealth(data); setHealthError(false) }).catch(() => setHealthError(true))
  }

  function connect() {
    setOpening(true)
    setWorkspaceError('')
    refreshHealth()
    void openWorkspace().then(data => { setWorkspace(data); setClock(data.logical_now) })
      .catch(error => setWorkspaceError(errorText(error))).finally(() => setOpening(false))
  }

  async function switchWorkspace(fixture: 'project-journey' | 'infrastructure') {
    setOpening(true)
    setWorkspaceError('')
    try {
      const session = await openWorkspace(fixture)
      setWorkspace(session)
      setClock(session.logical_now)
      setVersion(value => value + 1)
      setSelected(undefined)
      setTimes({})
      setDemoResult(undefined)
      setEventImpact(undefined)
    } catch (error) { setWorkspaceError(errorText(error)) }
    finally { setOpening(false) }
  }

  useEffect(() => {
    let current = true
    const controller = new AbortController()
    // Wait for health before bootstrapping, so the StrictMode probe cannot create a second workspace.
    void readHealth(controller.signal).then(async data => {
      if (!current) return
      setHealth(data)
      if (data.db !== 'ready') {
        setWorkspaceError('The workspace database is unavailable.')
        return
      }
      try {
        const session = await openWorkspace()
        if (current) { setWorkspace(session); setClock(session.logical_now) }
      } catch (error) {
        if (current) setWorkspaceError(errorText(error))
      }
    }).catch(error => {
      if (current) { setWorkspaceError(errorText(error)); setHealthError(true) }
    }).finally(() => { if (current) setOpening(false) })
    const onPop = () => { setRoute(normalizedRoute()); setSelected(undefined) }
    window.addEventListener('popstate', onPop)
    const timer = window.setInterval(refreshHealth, 15000)
    return () => { current = false; controller.abort(); window.removeEventListener('popstate', onPop); window.clearInterval(timer) }
  }, [])

  function navigate(path: string, event?: MouseEvent<HTMLAnchorElement>) {
    if (event && (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0)) return
    event?.preventDefault()
    if (path === route) return
    window.history.pushState(null, '', path)
    setRoute(path)
    setSelected(undefined)
    requestAnimationFrame(() => heading.current?.focus())
  }

  function inspect(id: string, opener?: HTMLElement) {
    const focused = opener ?? document.activeElement
    if (focused instanceof HTMLElement && !focused.closest('.inspector')) inspectorOpener.current = focused
    setSelected(id)
  }

  function closeInspector() {
    const opener = inspectorOpener.current
    setSelected(undefined)
    // The canvas remeasures its nodes when the inspector column collapses.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const target = opener?.isConnected ? opener : opener?.id ? document.getElementById(opener.id) : null
      target?.focus({ preventScroll: true })
      if (!target || document.activeElement !== target) heading.current?.focus({ preventScroll: true })
    }))
  }

  function changed(event: Resolution) {
    setVersion(value => value + 1)
    const root = event.impact_paths[0]?.path[0]
    setEventImpact(root ? { root_id: root, items: event.impact_paths, total: event.affected.length, truncated: false } : undefined)
    refreshHealth()
    void api.graph({}, false).then(reportGraph).catch(() => {})
  }

  function reportGraph(graph: Graph) { setClock(graph.logical_now) }

  async function runDemo(key: DemoEvent) {
    setDemoBusy(true)
    setDemoError('')
    try {
      const event = await api.demo(key, 'workspace-demo:' + key)
      setDemoResult(event)
      changed(event)
      if (key === 'verified_migration') {
        setTimes({})
        navigate('/')
        const revision = event.new_revision_ids.at(-1)
        if (revision) inspect(revision)
      } else if (key === 'untrusted_conflict' || key === 'equal_authority_dispute') navigate('/conflicts')
    } catch (error) { setDemoError(errorText(error)) }
    finally { setDemoBusy(false) }
  }

  const demo = <details className="demo-panel" open={route === '/evaluation'}>
    <summary><GitFork size={16} /> Demo scenarios <span>Simulated</span></summary>
    <div className="demo-actions">{demoEvents.map(item => <button key={item.key} className="quiet" disabled={demoBusy || workspace?.fixture_id !== 'infrastructure-v1'} onClick={() => void runDemo(item.key)}>{item.label}<ArrowUpRight size={14} /></button>)}
      {workspace?.fixture_id !== 'infrastructure-v1' && <p className="muted">These events require the infrastructure fixture.</p>}
      {demoBusy && <p role="status" className="muted">Applying demo event…</p>}
      <RequestState error={demoError} />
      {demoResult && <details className="demo-result">
        <summary>Arbitration result <span role="status">{demoResult.action}</span></summary>
        <Trace event={demoResult} />
      </details>}
    </div>
  </details>

  return <>
    <a className="skip" href="#main">Skip to content</a>
    <header className="topbar">
      <a className="brand" href="/" onClick={event => navigate('/', event)}><span className="brand-logo"><Network size={19} /></span> MemoryMesh</a>
      <details className="system">
        <summary><Activity size={15} /> {healthError ? 'API unavailable' : health ? health.status === 'ready' ? 'Ready' : health.status === 'degraded' ? 'Degraded' : 'Unavailable' : 'Checking health'}</summary>
        <div className="system-menu">
          {health && <dl><dt>Database</dt><dd>{health.db}</dd><dt>Embedding</dt><dd>{health.embedding.replaceAll('_', ' ')}</dd><dt>NLI</dt><dd>{health.nli.replaceAll('_', ' ')}</dd><dt>LLM · {health.mode}</dt><dd>{health.llm.replaceAll('_', ' ')}</dd></dl>}
          {health?.llm === 'not_initialized' && <p className="muted">Awaiting a successful model request. The server checks readiness on demand.</p>}
          {health?.providers && <dl>{health.providers.map((route, index) => (
            <div key={route.provider} style={{ display: 'contents' }}>
              <dt>{index === 0 ? 'Primary' : 'Fallback'} · {route.provider}</dt>
              <dd>{route.status.replaceAll('_', ' ')}{route.model && <><br />{route.model}</>}</dd>
            </div>
          ))}{health.last_successful_provider && <><dt>Last successful</dt><dd>{health.last_successful_provider}</dd></>}</dl>}
          {workspace && <dl><dt>Fixture</dt><dd>{workspace.fixture_id ?? 'None'}</dd><dt>Session expires</dt><dd>{formatTime(workspace.expires_at)}</dd></dl>}
          <button className="quiet" onClick={refreshHealth}>Refresh health</button>
          <button className="quiet" disabled={opening || adding || demoBusy} onClick={() => void switchWorkspace('project-journey')}>Open Project Journey</button>
          <button className="quiet" disabled={opening || adding || demoBusy} onClick={() => void switchWorkspace('infrastructure')}>Open infrastructure demo</button>
        </div>
      </details>
      <button onClick={() => setAdding(true)} disabled={!workspace}><Plus size={16} /> Add memory</button>
    </header>
    <div className={'workspace-shell' + (selected ? ' with-inspector' : '')}>
      <aside className="sidebar">
        <div>
        <label className="workspace-picker"><span>Workspace</span><select aria-label="Choose workspace" value={workspace?.fixture_id === 'project-journey-v1' ? 'project-journey' : 'infrastructure'} disabled={opening || adding || demoBusy} onChange={event => void switchWorkspace(event.target.value as 'project-journey' | 'infrastructure')}>
          <option value="infrastructure">Infrastructure demo</option><option value="project-journey">Project Journey</option>
        </select></label>
        <nav aria-label="Workspace">
          {routes.map(({ path, label, icon: Icon }) => <a key={path} href={path} title={label} aria-current={path === route ? 'page' : undefined} onClick={event => navigate(path, event)}><Icon size={18} /><span>{label}</span></a>)}
        </nav>
        </div>
        <div className="sidebar-foot"><Database size={15} /><span>{workspace?.fixture_id ? 'Demo workspace' : 'Workspace'}</span></div>
      </aside>
      <main id="main" className={route === '/' ? 'main explorer' : 'main'}>
        <div className="page-header"><h1 ref={heading} tabIndex={-1}>{route === '/' ? 'Knowledge graph' : active.label}</h1><p>{route === '/' ? workspace?.fixture_id === 'project-journey-v1' ? 'MemoryMesh — Project Journey' : 'Infrastructure demo' : descriptions[route]}</p></div>
        {opening && <RequestState loading />}
        {workspaceError && <RequestState error={workspaceError} refresh={connect} />}
        {workspace && <div key={workspace.workspace_id} style={{ display: 'contents' }}>
          {workspace.fixture_id === 'project-journey-v1' && <ProjectJourney />}
          {route === '/' && <>{workspace.fixture_id === 'infrastructure-v1' && demo}<Suspense fallback={<RequestState loading />}>
            <Explorer version={version} eventImpact={eventImpact} times={times} setTimes={value => { setTimes(value); setSelected(undefined) }} inspect={inspect} reportGraph={reportGraph} />
          </Suspense></>}
          {(route === '/memories' || route === '/timeline') && <Memories key={route} timeline={route === '/timeline'} version={version} inspect={inspect} add={() => setAdding(true)} />}
          {route === '/conflicts' && <Conflicts version={version} inspect={inspect} />}
          {route === '/query' && <QueryLab version={version} health={health} offline={healthError} demo={workspace.fixture_id === 'infrastructure-v1'} inspect={inspect} refreshed={refreshHealth} />}
          {route === '/evaluation' && <Evaluation version={version} demo={demo} />}
        </div>}
      </main>
      {selected && <Inspector id={selected} version={version} close={closeInspector} select={setSelected} />}
    </div>
    <footer className="statusbar"><span><span className={'status-dot ' + (healthError || health?.db !== 'ready' ? 'unavailable' : '')} /> {healthError ? 'API unavailable' : health?.db === 'ready' ? 'Database ready' : 'Database unavailable'}</span>
      {workspace && <span>{workspace.clock_mode === 'SIMULATED' ? 'Simulated clock' : 'Workspace clock'} · {formatTime(clock)}</span>}
    </footer>
    {adding && <MemoryDialog cloud={health?.mode === 'groq'} localFallback={localFallbackEnabled(health)} close={() => { setAdding(false); refreshHealth() }} change={changed} />}
  </>
}
