import type { Workspace } from './foundation'

export type State = 'ACTIVE' | 'HISTORICAL' | 'DISPUTED' | 'QUARANTINED'
export type Times = { valid_at?: string; known_at?: string }
export type Context = { environment: string; scope?: string | null }
export type Filters = Times & { entity?: string; predicate?: string; context?: string | Context }
export type Evidence = {
  evidence_id: string; source_id: string; source_label: string; source_kind: string
  authority: number; simulated: boolean; exact_quote: string; recorded_at: string
}
export type Version = {
  id: string; fact_id: string; entity: string; predicate: string; context: Context; value: string
  valid_from: string | null; valid_to: string | null; tx_from: string; tx_to: string | null
  state: State; review_required: boolean
}
export type Revision = Version & { evidence: Evidence[] }
export type ImpactItem = { fact_id: string; depth: number; path: string[]; reason_code: string }
export type Impact = { root_id: string; items: ImpactItem[]; total: number; truncated: boolean }
export type Resolution = {
  action: string; event_id: string; new_revision_ids: string[]; old_revision_ids: string[]
  reason_codes: string[]; affected: string[]; impact_paths: ImpactItem[]
  nli: { label: string; score: number; model: string } | null
}
export type Detail = {
  revision: Revision; history: Version[]; events: (Resolution & { recorded_at: string })[]
  evidence: (Evidence & { input_text: string })[]
}
export type GraphNode = {
  id: string; type: 'memory'; entity: string; entity_id: string; predicate: string; label: string
  revision_id: string; state: State; review_required: boolean; context: Context; evidence: Evidence[]
}
export type GraphEdge = { id: string; source: string; target: string; kind: string; evidence_id: string | null }
export type Graph = Pick<Workspace, 'logical_now' | 'clock_mode'> & {
  nodes: GraphNode[]; edges: GraphEdge[]; entities: { id: string; label: string }[]; truncated: boolean
}
export type Claim = {
  entity: string; predicate: string; value: string; context: Context; intent: 'ASSERT' | 'UPDATE' | 'CORRECT'
  evidence_quote: string; valid_from: string | null; valid_to: string | null
}
export type DemoEvent = 'verified_migration' | 'untrusted_conflict' | 'staging_runtime' | 'equal_authority_dispute'
export type Inference = { provider: string; model: string; fallback_reason?: string | null }
type Conflict = { id: string; state: string; old: Revision; incoming: Revision; event: Resolution }
export type QueryResult = {
  status: 'ANSWER' | 'REVIEW' | 'ABSTAIN'; facts: Revision[]; disputed: Revision[]
  cited_revision_ids: string[]; answer: string | null; trace: string[]
  provider: string; proposed_filters: Filters | null
  inference?: Inference | null
}

export type EvaluationMetrics = {
  n: number; correct: number; failed: number; accuracy: number
  stale_count: number; current_n: number; current_accuracy: number | null
  history_n: number; history_accuracy: number | null
  abstain_count: number; selective_accuracy: number | null; coverage: number
  provenance_accuracy: number | null; overwrite_prevention: number | null
  median_ms: number; p95_ms: number
}
export type EvaluationReport = {
  run_id: string; created_at: string; git_sha: string; working_tree_dirty: boolean
  split: string; seed: number; n_cases: number; n_queries: number; dataset_sha256: string
  systems: Record<string, EvaluationMetrics>
  by_category: Record<string, Record<string, EvaluationMetrics>>
  failures: { case_id: string; check: string; system?: string; index?: number; observed_status?: string; expected_status?: string; observed_values?: string[]; expected_value?: string | null; provenance?: boolean | null }[]
  nli: { n: number; macro_f1: number }
  arbitration: { n: number; correct: number }
  blast_radius: { n: number; nonempty_n: number; exact: number; precision: number | null; recall: number | null }
  extraction?: { n: number; supported_n: number; exact_supported: number; correct_abstention: number; errors: number }
  telemetry: { cold_embedding_ms: number; peak_memory: { bytes: number; kind: string } | null }
}

export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch('/api' + path, { credentials: 'same-origin', cache: 'no-store', ...options })
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(response.status, body?.error?.message ?? 'The API is unavailable. Try again.')
  }
  if (!body || typeof body !== 'object') throw new Error('The API returned an invalid response.')
  return body as T
}

function read<T>(path: string, values: Record<string, string | number | boolean | undefined>, signal?: AbortSignal) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(values)) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  return request<T>(path + (params.size ? '?' + params.toString() : ''), { signal })
}

function send<T>(path: string, body: object, consent = false) {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (consent) headers['X-MM-Cloud-Consent'] = 'true'
  return request<T>(path, { method: 'POST', headers, body: JSON.stringify(body) })
}

export const api = {
  graph: (times: Times, history: boolean, signal?: AbortSignal) => read<Graph>('/graph', { ...times, include_history: history }, signal),
  impact: (id: string, times: Times, signal?: AbortSignal) => read<Impact>('/impact/' + encodeURIComponent(id), times, signal),
  memory: (id: string, signal?: AbortSignal) => read<Detail>('/memories/' + encodeURIComponent(id), {}, signal),
  memories: (params: Times & { entity?: string; predicate?: string; context?: string; state?: string; offset: number }, signal?: AbortSignal) =>
    read<{ items: Revision[]; total: number; limit: number }>('/memories', { ...params, limit: 25 }, signal),
  conflicts: (state: string, offset: number, signal?: AbortSignal) =>
    read<{ items: Conflict[]; limit: number }>('/conflicts', { state, offset, limit: 20 }, signal),
  extract: (text: string, consent: boolean) => send<Inference & { claims: Claim[]; warnings: string[] }>('/memories/extract', { text }, consent),
  ingest: (claim: Claim, input_text: string, idempotency_key: string) =>
    send<Resolution>('/memories/ingest', { claim, input_text, idempotency_key }),
  query: (filters: Filters, question?: string, generate = false, consent = false) =>
    send<QueryResult>('/query', { filters, question: question || undefined, generate }, consent),
  demo: (event_key: DemoEvent, idempotency_key: string) => send<Resolution>('/demo/event', { event_key, idempotency_key }),
  evaluation: (signal?: AbortSignal) => read<{ status: 'not_run' } | { status: 'complete'; report: EvaluationReport }>('/evaluation', {}, signal),
}

export function errorText(error: unknown) {
  return error instanceof Error ? error.message : 'The request failed. Try again.'
}

export function inferenceLabel(inference: Inference) {
  const reason = inference.fallback_reason?.replaceAll('_', ' ').toLowerCase()
  return [inference.provider, inference.model, reason].filter(Boolean).join(' · ')
}
