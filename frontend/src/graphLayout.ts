type Link = { source: string; target: string }
export type Point = { x: number; y: number }

/** Deterministic, bounded static force layout. No animation loop or ongoing CPU work. */
export function forceLayout(ids: string[], links: Link[]): Map<string, Point> {
  const ordered = [...ids].sort()
  const points = ordered.map((id, index) => {
    const angle = index * 2.3999632297
    const radius = 110 * Math.sqrt(index + 1)
    return { id, x: Math.cos(angle) * radius, y: Math.sin(angle) * radius, vx: 0, vy: 0 }
  })
  const indices = new Map(ordered.map((id, i) => [id, i]))
  const uniqueLinks = [...new Set(links.map(e => [e.source, e.target].sort().join('\0')))]
    .sort().map(key => key.split('\0').map(id => indices.get(id)))
    .filter((pair): pair is number[] => pair.every(index => index !== undefined) && pair[0] !== pair[1])
  for (let step = 0; step < 200; step++) {
    const cooling = 1 - step / 210
    for (let i = 0; i < points.length; i++) {
      const a = points[i]
      for (let j = i + 1; j < points.length; j++) {
        const b = points[j]
        const dx = a.x - b.x, dy = a.y - b.y
        const distance = Math.max(Math.hypot(dx, dy), 1)
        const force = Math.min(12, 4200 / (distance * distance) + Math.max(0, 150 - distance) * .08) * cooling
        a.vx += dx / distance * force; a.vy += dy / distance * force
        b.vx -= dx / distance * force; b.vy -= dy / distance * force
      }
      a.vx -= a.x * .0015 * cooling; a.vy -= a.y * .0015 * cooling
    }
    for (const [i, j] of uniqueLinks) {
      const a = points[i], b = points[j]
      const dx = b.x - a.x, dy = b.y - a.y
      const distance = Math.max(Math.hypot(dx, dy), 1)
      const force = (distance - 195) * .018 * cooling
      a.vx += dx / distance * force; a.vy += dy / distance * force
      b.vx -= dx / distance * force; b.vy -= dy / distance * force
    }
    let movement = 0
    for (const point of points) {
      point.vx *= .65; point.vy *= .65
      point.x += point.vx; point.y += point.vy
      movement = Math.max(movement, Math.abs(point.vx), Math.abs(point.vy))
    }
    if (step > 40 && movement < .08) break
  }
  return new Map(points.map(p => [p.id, { x: p.x, y: p.y }]))
}

export function neighborhood(id: string | undefined, links: Link[]): Set<string> {
  const result = new Set<string>(id ? [id] : [])
  if (id) for (const edge of links) {
    if (edge.source === id) result.add(edge.target)
    if (edge.target === id) result.add(edge.source)
  }
  return result
}
