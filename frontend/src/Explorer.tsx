import { useMemo, useState, type MouseEvent } from 'react'
import { Background, Controls, Handle, MarkerType, Position, ReactFlow, type Edge, type Node, type NodeProps, type ReactFlowInstance } from '@xyflow/react'
import { GitBranch, Network, Search, Zap } from 'lucide-react'
import { api, type Graph, type GraphNode, type Impact, type ImpactItem, type Times } from './services/workspace'
import { RequestState, SnapshotForm, useRead } from './shared'
import { forceLayout, neighborhood, type Point } from './graphLayout'

type MemoryFlowNode = Node<{
  memory: GraphNode; depth?: number; root: boolean; dimmed: boolean; size: number; labels: boolean
  inspect: (event: MouseEvent<HTMLButtonElement>) => void
}, 'memory'>

function MemoryNode({ data, selected }: NodeProps<MemoryFlowNode>) {
  const item = data.memory
  const state = item.state.toLowerCase() + (item.review_required ? ', needs review' : '')
  const impact = data.root ? 'impact source' : data.depth === 1 ? 'direct dependency' : data.depth ? `transitive dependency, depth ${data.depth}` : ''
  return <div className={'knowledge-node ' + item.state.toLowerCase() + (item.review_required ? ' review' : '') + (data.depth ? ' impacted' : '') + (data.root ? ' impact-root' : '') + (data.dimmed ? ' dimmed' : '') + (data.labels ? ' labels-visible' : '')}>
    <Handle type="target" position={Position.Left} isConnectable={false} />
    <button id={`inspect-${item.revision_id}`} className="knowledge-dot nopan" type="button"
      style={{ width: data.size, height: data.size }}
      title={`${item.label} · ${state}${impact ? ' · ' + impact : ''}`}
      aria-label={`Inspect ${item.label} · ${state}${impact ? ' · ' + impact : ''}`}
      aria-pressed={selected} onClick={data.inspect}>
      <span aria-hidden="true">{item.state === 'DISPUTED' || item.state === 'QUARANTINED' ? '!' : item.review_required || data.depth ? '·' : item.state === 'HISTORICAL' ? '−' : ''}</span>
    </button>
    <span className="knowledge-label" aria-hidden="true"><strong>{item.entity}</strong><small>{item.predicate.replaceAll('_', ' ')}</small></span>
    <Handle type="source" position={Position.Right} isConnectable={false} />
  </div>
}

const nodeTypes = { memory: MemoryNode }

function GraphCanvas({ data, relation, search, selected, root, items, select, clear }: {
  data: Graph; relation: string; search: string; selected?: string; root?: string; items: ImpactItem[]
  select: (node: GraphNode, opener: HTMLElement) => void; clear: () => void
}) {
  const positions = useMemo(() => forceLayout(data.nodes.map(n => n.id), data.edges), [data])
  const [dragged, setDragged] = useState<Record<string, Point>>({})
  const [hovered, setHovered] = useState<string>()
  const [local, setLocal] = useState(false)
  const [zoom, setZoom] = useState(1)
  const [flow, setFlow] = useState<ReactFlowInstance<MemoryFlowNode, Edge>>()
  const edges = data.edges.filter(e => !relation || e.kind === relation)
  const matching = new Set(data.nodes.filter(n => n.label.toLowerCase().includes(search.trim().toLowerCase())).map(n => n.id))
  const matches = new Set(matching)
  if (search.trim()) for (const edge of edges) {
    if (matches.has(edge.source) || matches.has(edge.target)) { matching.add(edge.source); matching.add(edge.target) }
  }
  const nearby = neighborhood(selected, edges)
  const memories = data.nodes.filter(n => matching.has(n.id) && (!local || !selected || nearby.has(n.id)))
  const visible = new Set(memories.map(n => n.id))
  const shownEdges = edges.filter(e => visible.has(e.source) && visible.has(e.target))
  const depths = new Map(items.map(item => [item.fact_id, item.depth]))
  const paths = new Set(items.flatMap(item => item.path.slice(1).map((id, index) => id + '/' + item.path[index])))
  const focus = items.length ? new Set([root, ...items.flatMap(item => item.path)]) : neighborhood(hovered ?? selected, edges)
  const degree = new Map<string, Set<string>>()
  for (const edge of data.edges) {
    for (const [a, b] of [[edge.source, edge.target], [edge.target, edge.source]]) {
      if (!degree.has(a)) degree.set(a, new Set())
      degree.get(a)!.add(b)
    }
  }
  const nodes: MemoryFlowNode[] = memories.map(memory => ({
    id: memory.id, type: 'memory', position: dragged[memory.id] ?? positions.get(memory.id)!,
    selected: selected === memory.id, ariaLabel: memory.label,
    data: { memory, depth: depths.get(memory.id), root: root === memory.id,
      dimmed: focus.size > 0 && !focus.has(memory.id), size: 22 + Math.min(12, (degree.get(memory.id)?.size ?? 0) * 3),
      labels: zoom >= .58 || focus.has(memory.id),
      inspect: event => select(memory, event.currentTarget) },
  }))
  const relationEdges: Edge[] = shownEdges.map(edge => {
    const highlighted = ['DEPENDS_ON', 'DERIVED_FROM'].includes(edge.kind) && paths.has(edge.source + '/' + edge.target)
    const neighboring = edge.source === (hovered ?? selected) || edge.target === (hovered ?? selected)
    const active = highlighted || neighboring
    const color = highlighted ? 'var(--mm-warning-text)' : active ? 'var(--mm-brand)' : '#8c9a91'
    return { ...edge, type: 'straight', label: active ? edge.kind.replaceAll('_', ' ') : undefined,
      markerEnd: active ? { type: MarkerType.ArrowClosed, color, width: 12, height: 12 } : undefined,
      style: { stroke: color, strokeWidth: highlighted ? 2 : active ? 1.4 : 1,
        opacity: focus.size && !active ? .18 : active ? .95 : .5,
        strokeDasharray: ['SUPERSEDES', 'CONTRADICTS'].includes(edge.kind) ? '4 4' : undefined },
      labelStyle: { fill: color, fontSize: 10 }, labelBgStyle: { fill: 'var(--mm-canvas)' },
    }
  })
  return <>
    <div className="graph-view-controls toolbar">
      <label className="check"><input type="checkbox" checked={local} disabled={!selected} onChange={e => setLocal(e.target.checked)} /> Selected neighborhood</label>
      <button className="text-button" onClick={() => void flow?.fitView({ padding: "48px", maxZoom: 1.25, duration: 0 })}>Fit graph</button>
      <button className="text-button" onClick={() => { setDragged({}); setLocal(false); requestAnimationFrame(() => void flow?.fitView({ padding: "48px", maxZoom: 1.25, duration: 0 })) }}>Reset layout</button>
      <span className="muted">{memories.length} memories · {shownEdges.length} relationships</span>
    </div>
    {!memories.length ? <div className="empty"><Network size={28} /><h3>{search ? 'No matching memories' : 'No memories at this snapshot'}</h3>
      <p>Clear the search or choose another snapshot.</p><button className="quiet" onClick={clear}>Clear search</button></div> :
    <div className="graph-canvas" aria-label="Memory dependency graph">
      <ReactFlow forceColorMode="light" nodes={nodes} edges={relationEdges} nodeTypes={nodeTypes}
        onInit={setFlow} onMove={(_, viewport) => setZoom(viewport.zoom)}
        onNodeMouseEnter={(_, node) => setHovered(node.id)} onNodeMouseLeave={() => setHovered(undefined)}
        onNodesChange={changes => {
          const positions: Record<string, Point> = {}
          for (const change of changes) if (change.type === 'position' && change.position) positions[change.id] = change.position
          if (Object.keys(positions).length) setDragged(previous => ({ ...previous, ...positions }))
        }}
        nodesDraggable nodesConnectable={false} nodesFocusable={false} edgesFocusable={false}
        deleteKeyCode={null} fitView fitViewOptions={{ padding: "48px", maxZoom: 1.25, minZoom: .12 }} minZoom={.12} maxZoom={2.5}>
        <Background gap={24} size={.7} color="#d7ded6" bgColor="var(--mm-canvas)" />
        <Controls showInteractive={false} position="bottom-left" aria-label="Graph controls" />
      </ReactFlow>
    </div>}
    <details className="graph-list"><summary>Accessible memory and relationship list</summary>
      <ul className="plain-list">{memories.map(node => <li key={node.id}><button className="row-link" onClick={event => select(node, event.currentTarget)}>{node.label} <small>{node.context.environment} · {node.state}{node.review_required ? ' · needs review' : ''}</small></button></li>)}</ul>
      <ul>{shownEdges.map(edge => <li key={edge.id}>{memories.find(n => n.id === edge.source)?.entity} → {edge.kind.replaceAll('_', ' ').toLowerCase()} → {memories.find(n => n.id === edge.target)?.entity}</li>)}</ul>
    </details>
  </>
}

export function Explorer({ version, eventImpact, inspect, reportGraph, times, setTimes }: {
  version: number; eventImpact?: Impact; inspect: (id: string, opener?: HTMLElement) => void
  reportGraph: (value: Graph) => void; times: Times; setTimes: (value: Times) => void
}) {
  const historical = Boolean(times.valid_at || times.known_at)
  const [overlay, setOverlay] = useState(true)
  const [relation, setRelation] = useState('')
  const [search, setSearch] = useState('')
  const [selection, setSelection] = useState<{ node: GraphNode; version: number }>()
  const picked = selection?.version === version ? selection.node : undefined
  const graph = useRead(JSON.stringify([version, times, overlay]), async signal => {
    const result = await api.graph(times, overlay, signal)
    if (!signal.aborted) reportGraph(result)
    return result
  })
  const impactKey = picked ? JSON.stringify([picked.id, version, times]) : ''
  const impact = useRead(impactKey, signal => picked ? api.impact(picked.id, times, signal) : Promise.resolve(undefined))
  const source = picked ? impact.data : historical ? undefined : eventImpact
  const items = source?.items ?? []
  const direct = items.filter(item => item.depth === 1).length
  const nodesById = new Map(graph.data?.nodes.map(node => [node.id, node]))
  function selectNode(node: GraphNode, opener: HTMLElement) {
    setSelection({ node, version })
    inspect(node.revision_id, opener)
  }
  return <>
    <div className="graph-toolbar toolbar">
      <label className="search"><Search size={16} /><input aria-label="Find graph nodes" placeholder="Find a memory…" value={search} onChange={e => setSearch(e.target.value)} /></label>
      <label className="inline">Relationship <select value={relation} onChange={e => setRelation(e.target.value)}>
        <option value="">All relationships</option>{['DEPENDS_ON', 'DERIVED_FROM', 'SUPPORTS', 'CONTRADICTS', 'SUPERSEDES'].map(value => <option key={value}>{value}</option>)}
      </select></label>
      <label className="check"><input type="checkbox" checked={overlay} onChange={e => setOverlay(e.target.checked)} /> Show historical lineages</label>
    </div>
    <details className="snapshot-menu"><summary>{historical ? 'Historical snapshot' : 'Current snapshot'} · Change time</summary><SnapshotForm initial={times} apply={value => { setSelection(undefined); setTimes(value) }} /></details>
    {(source || picked) && <section className="impact-panel" aria-label="Memory Blast Radius">
      <div className="impact-summary">
        <h2><Zap size={17} /> Memory Blast Radius</h2>
        {source && <p role="status"><strong>{source.total}</strong> affected · <strong>{source.truncated ? '≥' : ''}{direct}</strong> direct · <strong>{source.truncated ? '≥' : ''}{items.length - direct}</strong> transitive</p>}
        {source && !items.length && <small>No eligible downstream dependencies.</small>}
      </div>
      {picked && <RequestState {...impact} />}
      {items.length > 0 && <details className="impact-paths">
        <summary>Inspect {items.length} {items.length === 1 ? 'path' : 'paths'}</summary>
        {source?.truncated && <p className="muted">Counts by depth reflect the displayed paths.</p>}
        <ul className="plain-list impact-list">{items.map(item => {
          const target = nodesById.get(item.fact_id)
          return <li key={item.fact_id}>
            <span className="status warning">{item.depth === 1 ? 'Direct' : `Depth ${item.depth}`}</span>
            <span>{item.path.map(id => nodesById.get(id)?.entity ?? id).join(' → ')}</span>
            {target && <button className="text-button" aria-label={`Inspect evidence for ${target.entity}`} onClick={event => inspect(target.revision_id, event.currentTarget)}>Inspect evidence</button>}
          </li>
        })}</ul>
      </details>}
    </section>}
    <div className="graph-panel">
      <RequestState {...graph} />
      {graph.data && <GraphCanvas data={graph.data} relation={relation} search={search} selected={picked?.id} root={source?.root_id} items={items} select={selectNode} clear={() => setSearch('')} />}
      <div className="legend"><GitBranch size={16} /><span>Select a memory to inspect its evidence and history.</span><span>Dependency arrows point to the prerequisite.</span>{items.length > 0 && <span className="legend-impact">Highlighted path · needs review</span>}</div>
      {graph.data?.truncated && <p className="notice">The graph has been truncated. Use the timeline and memory filters to inspect more records.</p>}
    </div>
  </>
}
