import { useMemo, useState, type MouseEvent } from 'react'
import dagre from '@dagrejs/dagre'
import { Background, Controls, Handle, MarkerType, Position, ReactFlow, type Edge, type Node, type NodeProps } from '@xyflow/react'
import { Box, GitBranch, Network, Search, Zap } from 'lucide-react'
import { api, type Graph, type GraphNode, type Impact, type ImpactItem, type Times } from './services/workspace'
import { RequestState, SnapshotForm, Status, useRead } from './shared'

type MemoryFlowNode = Node<{ memory: GraphNode; impacted: boolean; inspect?: (event: MouseEvent<HTMLButtonElement>) => void }, 'memory'>
type EntityFlowNode = Node<{ label: string }, 'entity'>
type FlowNode = MemoryFlowNode | EntityFlowNode

function MemoryNode({ data }: NodeProps<MemoryFlowNode>) {
  const item = data.memory
  return <div className={'graph-node ' + item.state.toLowerCase() + (data.impacted ? ' impacted' : '')}>
    <Handle type="target" position={Position.Left} isConnectable={false} />
    <button id={`inspect-${item.revision_id}`} className="node-inspect nopan" type="button" aria-label={`Inspect ${item.label}`} onClick={data.inspect}>
      <strong title={item.label}>{item.label}</strong>
      <span className="node-meta">{item.context.environment}{item.context.scope && ' / ' + item.context.scope}</span>
      <Status state={item.state} review={item.review_required} verified={item.evidence.some(source => source.authority >= 2)} />
    </button>
    <Handle type="source" position={Position.Right} isConnectable={false} />
  </div>
}

function EntityNode({ data }: NodeProps<EntityFlowNode>) {
  return <div className="entity-node"><Box size={16} /><span title={data.label}>{data.label}</span></div>
}

const nodeTypes = { memory: MemoryNode, entity: EntityNode }

function layout(data: Graph, relation: string, search: string) {
  const matching = new Set(data.nodes.filter(node => node.label.toLowerCase().includes(search.trim().toLowerCase())).map(node => node.id))
  const edges = data.edges.filter(edge => !relation || edge.kind === relation)
  if (search.trim()) {
    const neighbors = edges.filter(edge => matching.has(edge.source) || matching.has(edge.target))
    neighbors.forEach(edge => { matching.add(edge.source); matching.add(edge.target) })
  }
  const memories = data.nodes.filter(node => matching.has(node.id))
  const entities = new Set(memories.map(node => node.entity_id))
  const visibleEdges = edges.filter(edge => matching.has(edge.source) && matching.has(edge.target))
  const graph = new dagre.graphlib.Graph().setGraph({ rankdir: 'LR', nodesep: 22, ranksep: 94 }).setDefaultEdgeLabel(() => ({}))
  for (const memory of memories) graph.setNode(memory.id, { width: 220, height: 138 })
  for (const edge of visibleEdges) graph.setEdge(edge.source, edge.target)
  dagre.layout(graph)
  const nodes: FlowNode[] = memories.map(memory => {
    const position = graph.node(memory.id)
    return { id: memory.id, type: 'memory', position: { x: position.x - 110, y: position.y - 44 }, data: { memory, impacted: false }, ariaLabel: memory.label }
  })
  const entityLabels = data.entities.filter(entity => entities.has(entity.id))
  for (const entity of entityLabels) {
    const anchor = nodes.find(node => node.type === 'memory' && node.data.memory.entity_id === entity.id)
    if (!anchor) continue
    nodes.push({
      id: entity.id, type: 'entity', position: { x: anchor.position.x, y: anchor.position.y - 44 },
      data: { label: entity.label }, selectable: false, focusable: false,
    })
  }
  return { nodes, edges: visibleEdges, memories }
}

function GraphCanvas({ data, relation, search, selected, items, select, clear }: {
  data: Graph; relation: string; search: string; selected?: string; items: ImpactItem[]
  select: (node: GraphNode, opener: HTMLElement) => void; clear: () => void
}) {
  const { nodes, edges, memories } = useMemo(() => layout(data, relation, search), [data, relation, search])
  const affected = new Set(items.map(item => item.fact_id))
  const paths = new Set(items.flatMap(item => item.path.slice(1).map((id, index) => id + '/' + item.path[index])))
  const relationEdges: Edge[] = edges.map(edge => {
    const highlighted = ['DEPENDS_ON', 'DERIVED_FROM'].includes(edge.kind) && paths.has(edge.source + '/' + edge.target)
    const color = highlighted ? 'var(--mm-warning-text)' : 'var(--mm-secondary)'
    return {
      ...edge, type: 'smoothstep', label: edge.kind.replaceAll('_', ' '),
      markerEnd: { type: MarkerType.ArrowClosed, color },
      style: { stroke: color, strokeWidth: highlighted ? 3 : 1.4, strokeDasharray: ['SUPERSEDES', 'CONTRADICTS'].includes(edge.kind) ? '5 4' : undefined },
      labelStyle: { fill: color, fontSize: 11, fontWeight: 600 },
      labelBgStyle: { fill: 'var(--mm-canvas)' },
    }
  })
  if (!memories.length) return <div className="empty"><Network size={28} /><h3>{search ? 'No matching memories' : 'No memories at this snapshot'}</h3>
    <p>{search ? 'Clear the search to see all available memories.' : 'Choose another snapshot, or add a memory from the top bar.'}</p>
    {search && <button className="quiet" onClick={clear}>Clear search</button>}
  </div>
  return <>
    <div className="graph-canvas" aria-label="Memory dependency graph">
      <ReactFlow key={JSON.stringify([search, relation, nodes.map(node => node.id)])}
        forceColorMode="light"
        nodes={nodes.map(node => node.type === 'memory' ? {
          ...node, selected: selected === node.id,
          data: { ...node.data, impacted: affected.has(node.id), inspect: (event: MouseEvent<HTMLButtonElement>) => select(node.data.memory, event.currentTarget) },
        } : node)}
        edges={relationEdges} nodeTypes={nodeTypes} nodesDraggable={false} nodesConnectable={false}
        nodesFocusable={false} edgesFocusable={false}
        deleteKeyCode={null} fitView fitViewOptions={{ padding: 0.09, maxZoom: 1, minZoom: 0.12 }}
        minZoom={0.12} maxZoom={2}>
        <Background gap={20} size={1} color="#cfd8cf" bgColor="var(--mm-canvas)" />
        <Controls showInteractive={false} position="bottom-left" aria-label="Graph controls" />
      </ReactFlow>
    </div>
    <details className="graph-list"><summary>Nodes and relationships</summary>
      <ul className="plain-list">{memories.map(node => <li key={node.id}><button className="row-link" onClick={event => select(node, event.currentTarget)}>{node.label} <small>{node.context.environment}</small></button></li>)}</ul>
      <ul>{edges.map(edge => <li key={edge.id}>{memories.find(node => node.id === edge.source)?.label} → {edge.kind.replaceAll('_', ' ').toLowerCase()} → {memories.find(node => node.id === edge.target)?.label}</li>)}</ul>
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
      {graph.data && <GraphCanvas data={graph.data} relation={relation} search={search} selected={picked?.id} items={items} select={selectNode} clear={() => setSearch('')} />}
      <div className="legend"><GitBranch size={16} /><span>Select a memory to inspect its evidence and history.</span><span>Dependency arrows point to the prerequisite.</span>{items.length > 0 && <span className="legend-impact">Highlighted path · needs review</span>}</div>
      {graph.data?.truncated && <p className="notice">The graph has been truncated. Use the timeline and memory filters to inspect more records.</p>}
    </div>
  </>
}
