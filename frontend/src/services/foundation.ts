export interface Health {
  status: 'ready' | 'degraded' | 'unavailable'
  db: 'ready' | 'unavailable'
  embedding: 'ready' | 'unavailable' | 'not_initialized'
  nli: 'ready' | 'unavailable' | 'not_initialized'
  llm: 'ready' | 'unavailable' | 'not_initialized' | 'disabled' | 'unconfigured'
  mode: 'ollama' | 'groq' | 'disabled'
}

export interface Workspace {
  workspace_id: string
  fixture_id: string | null
  expires_at: string
  clock_mode: 'REAL' | 'SIMULATED'
  logical_now: string
}

function isObject(input: unknown): input is Record<string, unknown> {
  return typeof input === 'object' && input !== null && !Array.isArray(input)
}

function isHealth(input: unknown): input is Health {
  return isObject(input)
    && (((input.status === 'degraded' || input.status === 'ready') && input.db === 'ready')
      || (input.status === 'unavailable' && input.db === 'unavailable'))
    && typeof input.embedding === 'string' && ['not_initialized', 'ready', 'unavailable'].includes(input.embedding)
    && typeof input.nli === 'string' && ['not_initialized', 'ready', 'unavailable'].includes(input.nli)
    && typeof input.llm === 'string' && ['not_initialized', 'ready', 'unavailable', 'disabled', 'unconfigured'].includes(input.llm)
    && (input.mode === 'ollama' || input.mode === 'groq' || input.mode === 'disabled')
}

function isWorkspace(input: unknown): input is Workspace {
  return isObject(input)
    && typeof input.workspace_id === 'string'
    && (typeof input.fixture_id === 'string' || input.fixture_id === null)
    && (input.clock_mode === 'REAL' || input.clock_mode === 'SIMULATED')
    && typeof input.expires_at === 'string'
    && typeof input.logical_now === 'string'
}

export async function readHealth(signal?: AbortSignal): Promise<Health> {
  const response = await fetch('/api/health', { signal, cache: 'no-store' })
  if (response.status !== 200 && response.status !== 503) {
    throw new Error('Health check failed.')
  }
  const payload: unknown = await response.json()
  if (!isHealth(payload) || (response.status === 200) !== (payload.db === 'ready')) {
    throw new Error('Invalid health response.')
  }
  return payload
}

export async function openWorkspace(): Promise<Workspace> {
  const response = await fetch('/api/session', { method: 'POST', credentials: 'same-origin' })
  if (response.status === 401) {
    throw new Error('Your session is no longer valid. Open a workspace to start a new session.')
  }
  if (response.status === 429) {
    throw new Error('This instance has reached its workspace limit.')
  }
  if (!response.ok) {
    throw new Error('The demo workspace could not be opened. Try again.')
  }
  const payload: unknown = await response.json()
  if (!isWorkspace(payload)) {
    throw new Error('The server returned an invalid workspace response.')
  }
  return payload
}
