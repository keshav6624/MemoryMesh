import { afterEach, describe, expect, it, vi } from 'vitest'
import { localFallbackEnabled, openWorkspace, readHealth } from './foundation'

const degraded = {
  status: 'degraded',
  db: 'ready',
  embedding: 'not_initialized',
  nli: 'not_initialized',
  llm: 'not_initialized',
  mode: 'ollama',
}

function respond(status: number, payload: unknown) {
  const fetch = vi.fn().mockResolvedValue(Response.json(payload, { status }))
  vi.stubGlobal('fetch', fetch)
  return fetch
}

afterEach(() => vi.unstubAllGlobals())

describe('health', () => {
  it('reads the API readiness payload', async () => {
    const fetch = respond(200, degraded)
    await expect(readHealth()).resolves.toEqual(degraded)
    expect(fetch).toHaveBeenCalledWith('/api/health', expect.objectContaining({ cache: 'no-store' }))
  })

  it('renders database failure from a valid 503 response', async () => {
    respond(503, { ...degraded, status: 'unavailable', db: 'unavailable' })
    await expect(readHealth()).resolves.toMatchObject({ db: 'unavailable' })
  })

  it('rejects inconsistent status and payload', async () => {
    respond(503, degraded)
    await expect(readHealth()).rejects.toThrow('Invalid health response')
  })

  it('reads the ready local model components', async () => {
    const ready = { ...degraded, status: 'ready', embedding: 'ready', nli: 'ready', llm: 'ready' }
    respond(200, ready)
    await expect(readHealth()).resolves.toEqual(ready)
  })

  it('preserves primary and fallback health on a degraded hybrid response', async () => {
    const hybrid = { ...degraded, mode: 'groq', llm: 'ready', last_successful_provider: 'ollama',
      providers: [
        { provider: 'groq', status: 'unavailable', model: 'openai/gpt-oss-20b' },
        { provider: 'ollama', status: 'ready', model: 'llama3.2:3b' },
      ],
    }
    respond(200, hybrid)
    const health = await readHealth()
    expect(health).toEqual(hybrid)
    expect(localFallbackEnabled(health)).toBe(true)
  })
})

describe('workspace bootstrap', () => {
  it('selects the fixed project workspace without sending authority or workspace IDs', async () => {
    const fetch = respond(200, { workspace_id: 'project', fixture_id: 'project-journey-v1',
      expires_at: '2026-12-09', clock_mode: 'REAL', logical_now: '2026-12-02' })
    await openWorkspace('project-journey')
    expect(fetch).toHaveBeenCalledWith('/api/session/project-journey', { method: 'POST', credentials: 'same-origin' })
  })
  it('uses the same-origin cookie with an empty request body', async () => {
    const workspace = {
      workspace_id: '0b5686fe-d83d-4dff-940f-7cde2b843245',
      fixture_id: 'infrastructure-v1',
      expires_at: '2026-12-09T00:00:00Z',
      clock_mode: 'SIMULATED',
      logical_now: '2026-11-01T00:00:00.000002Z',
    }
    const fetch = respond(200, workspace)
    await expect(openWorkspace()).resolves.toEqual(workspace)
    expect(fetch).toHaveBeenCalledWith('/api/session', { method: 'POST', credentials: 'same-origin' })
  })

  it('reports an invalid session and permits a new attempt', async () => {
    respond(401, {})
    await expect(openWorkspace()).rejects.toThrow('Your session is no longer valid')
  })
})
