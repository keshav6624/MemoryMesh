import { useEffect, useState } from 'react'
import { openWorkspace, readHealth, type Health, type Workspace } from './services/foundation'

const inferenceLabels = {
  ready: 'Ready',
  unavailable: 'Unavailable',
  not_initialized: 'Not initialized',
  disabled: 'Disabled',
  unconfigured: 'Missing configuration',
}

const providerLabels = { ollama: 'Ollama', groq: 'Groq', disabled: 'Disabled' }

export default function App() {
  const [health, setHealth] = useState<Health>()
  const [healthError, setHealthError] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [workspace, setWorkspace] = useState<Workspace>()
  const [workspaceError, setWorkspaceError] = useState('')
  const [opening, setOpening] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    void readHealth(controller.signal).then(setHealth).catch(() => {
      if (!controller.signal.aborted) setHealthError(true)
    })
    return () => controller.abort()
  }, [attempt])

  function retryHealth() {
    setHealth(undefined)
    setHealthError(false)
    setAttempt(attempt + 1)
  }

  async function startSession() {
    setWorkspaceError('')
    setOpening(true)
    try {
      setWorkspace(await openWorkspace())
    } catch (error) {
      setWorkspaceError(error instanceof Error ? error.message : 'Workspace is unavailable.')
    } finally {
      setOpening(false)
    }
  }

  return (
    <>
      <header className="topbar">MemoryMesh</header>
      <main>
        <h1>Local workspace</h1>
        <section aria-labelledby="connection-title">
          <h2 id="connection-title">Service health</h2>
          <div role="status">
            {healthError && <p>The health check could not reach the API.</p>}
            {!healthError && !health && <p>Checking service health…</p>}
            {health && (
              <dl>
                <dt>Database</dt><dd>{health.db === 'ready' ? 'Ready' : 'Unavailable'}</dd>
                <dt>Model services</dt>
                <dd>{health.status === 'degraded' ? 'Degraded' : inferenceLabels[health.status]}</dd>
                <dt>Embedding</dt><dd>{inferenceLabels[health.embedding]}</dd>
                <dt>NLI</dt><dd>{inferenceLabels[health.nli]}</dd>
                <dt>LLM · {providerLabels[health.mode]}</dt>
                <dd>{inferenceLabels[health.llm]}</dd>
              </dl>
            )}
          </div>
          {(healthError || health?.db === 'unavailable') && (
            <button type="button" onClick={retryHealth}>Retry health check</button>
          )}
        </section>
        <section aria-labelledby="session-title">
          <h2 id="session-title">Demo session</h2>
          {workspace ? (
            <dl role="status">
              <dt>Fixture</dt><dd>{workspace.fixture_id ?? 'None'}</dd>
              <dt>Workspace clock</dt>
              <dd>
                {workspace.clock_mode === 'SIMULATED' && 'Simulated · '}
                <time dateTime={workspace.logical_now}>{workspace.logical_now}</time>
              </dd>
              <dt>Session expires</dt>
              <dd><time dateTime={workspace.expires_at}>{workspace.expires_at}</time></dd>
            </dl>
          ) : (
            <button type="button" disabled={opening || health?.db !== 'ready'} onClick={startSession}>
              {opening ? 'Opening workspace…' : 'Open demo workspace'}
            </button>
          )}
          {workspaceError && <p role="alert">{workspaceError}</p>}
        </section>
      </main>
    </>
  )
}
