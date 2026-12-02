import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, type Claim } from './workspace'

const claim: Claim = {
  entity: 'Sample service', value: 'Python 3.12', predicate: 'uses_runtime', context: { environment: 'prod' },
  intent: 'ASSERT', valid_from: null, valid_to: null, evidence_quote: 'Sample service uses Python 3.12.',
}

afterEach(() => vi.unstubAllGlobals())

describe('workspace API', () => {
  it('keeps extraction and explicit submission as separate requests', async () => {
    const fetch = vi.fn()
      .mockResolvedValueOnce(Response.json({ claims: [claim], warnings: [], provider: 'ollama' }))
      .mockResolvedValueOnce(Response.json({ action: 'ACCEPT', event_id: 'event' }))
    vi.stubGlobal('fetch', fetch)

    const proposal = await api.extract(claim.evidence_quote, false)
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(fetch).toHaveBeenLastCalledWith('/api/memories/extract', expect.objectContaining({
      body: JSON.stringify({ text: claim.evidence_quote }), credentials: 'same-origin',
    }))
    const reviewed = { ...proposal.claims[0], context: { environment: 'staging' } }
    await api.ingest(reviewed, claim.evidence_quote, 'retry-safe-key')
    expect(fetch).toHaveBeenLastCalledWith('/api/memories/ingest', expect.objectContaining({
      body: JSON.stringify({ claim: reviewed, input_text: claim.evidence_quote, idempotency_key: 'retry-safe-key' }),
    }))
  })

  it('preserves both graph cutoffs and encodes the root ID', async () => {
    const fetch = vi.fn().mockImplementation(() => Promise.resolve(Response.json({ items: [] })))
    vi.stubGlobal('fetch', fetch)
    const times = { valid_at: '2026-11-26', known_at: '2026-11-28T00:00:00+00:00' }

    await api.graph(times, true)
    await api.impact('fact/id', times)
    const [graph, impact] = fetch.mock.calls.map(([path]) => new URL(path, 'http://test.local'))
    expect(graph.searchParams.get('include_history')).toBe('true')
    expect(impact.pathname).toBe('/api/impact/fact%2Fid')
    for (const url of [graph, impact]) {
      expect(url.searchParams.get('valid_at')).toBe(times.valid_at)
      expect(url.searchParams.get('known_at')).toBe(times.known_at)
    }
  })

  it('sends cloud consent only when explicitly requested', async () => {
    const fetch = vi.fn().mockImplementation(() => Promise.resolve(Response.json({ status: 'REVIEW' })))
    vi.stubGlobal('fetch', fetch)
    await api.query({}, 'Question')
    await api.query({}, 'Question', false, true)

    expect(fetch.mock.calls[0][1].headers).not.toHaveProperty('X-MM-Cloud-Consent')
    expect(fetch.mock.calls[1][1].headers['X-MM-Cloud-Consent']).toBe('true')
  })
})
