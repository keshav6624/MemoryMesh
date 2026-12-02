import { describe, expect, it } from 'vitest'
import { forceLayout, neighborhood } from './graphLayout'

describe('bounded knowledge layout', () => {
  it('keeps deterministic positions regardless of API order', () => {
    const edges = [{ source: 'b', target: 'a' }, { source: 'c', target: 'b' }]
    expect(forceLayout(['a', 'b', 'c'], edges)).toEqual(forceLayout(['c', 'b', 'a'], [...edges].reverse()))
  })
  it('handles empty, disconnected and cyclic graphs with finite separated positions', () => {
    expect(forceLayout([], []).size).toBe(0)
    const ids = Array.from({ length: 200 }, (_, i) => String(i))
    const points = [...forceLayout(ids, [{source:'1', target:'2'}, {source:'2', target:'1'}]).values()]
    for (const p of points) expect(Number.isFinite(p.x) && Number.isFinite(p.y)).toBe(true)
    let minimum = Infinity
    for (let i=0; i<points.length; i++) for (let j=i+1; j<points.length; j++) {
      minimum = Math.min(minimum, Math.hypot(points[i].x-points[j].x, points[i].y-points[j].y))
    }
    expect(minimum).toBeGreaterThan(40)
  })
  it('local exploration includes only real one-hop neighbors', () => {
    const links = [{ source:'a', target:'b' }, {source:'b',target:'c'}]
    expect([...neighborhood('a', links)].sort()).toEqual(['a', 'b'])
    expect([...neighborhood(undefined, links)]).toEqual([])
  })
})
