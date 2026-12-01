export type KnowledgeNode = { id: string; domain: string; prereq: string[] }
export type TopicEdge = { from: string; to: string; kind: '递进' | '并列' | '依赖' }

const KINDS = new Set<string>(['递进', '并列', '依赖'])

/** Kahn topological order; a prerequisite cycle throws because a learning path cannot require itself. */
export function orderKnowledge(nodes: KnowledgeNode[]): KnowledgeNode[] {
  const byId = new Map(nodes.map(node => [node.id, node]))
  const indegree = new Map(nodes.map(node => [node.id, 0]))
  const dependents = new Map(nodes.map(node => [node.id, [] as string[]]))
  for (const node of nodes) {
    for (const prereq of node.prereq) {
      if (!byId.has(prereq)) continue
      indegree.set(node.id, (indegree.get(node.id) ?? 0) + 1)
      dependents.get(prereq)?.push(node.id)
    }
  }
  const queue = nodes.filter(node => (indegree.get(node.id) ?? 0) === 0).map(node => node.id)
  const order: KnowledgeNode[] = []
  while (queue.length > 0) {
    const id = queue.shift() as string
    order.push(byId.get(id) as KnowledgeNode)
    for (const dependent of dependents.get(id) ?? []) {
      indegree.set(dependent, (indegree.get(dependent) ?? 0) - 1)
      if (indegree.get(dependent) === 0) queue.push(dependent)
    }
  }
  if (order.length !== nodes.length) throw new Error('cycle in knowledge prerequisites')
  return order
}

/** Validates a topic-progression graph: edge kind must be known; 递进/依赖 edges must be acyclic. */
export function validateTopicGraph(edges: TopicEdge[]): TopicEdge[] {
  for (const edge of edges) if (!KINDS.has(edge.kind)) throw new Error(`unknown edge kind: ${edge.kind}`)
  const directed = edges.filter(edge => edge.kind !== '并列')
  const nodes = new Set<string>()
  for (const edge of directed) { nodes.add(edge.from); nodes.add(edge.to) }
  const indegree = new Map([...nodes].map(node => [node, 0]))
  const adjacency = new Map([...nodes].map(node => [node, [] as string[]]))
  for (const edge of directed) {
    indegree.set(edge.to, (indegree.get(edge.to) ?? 0) + 1)
    adjacency.get(edge.from)?.push(edge.to)
  }
  const queue = [...nodes].filter(node => indegree.get(node) === 0)
  let seen = 0
  while (queue.length > 0) {
    const node = queue.shift() as string
    seen += 1
    for (const next of adjacency.get(node) ?? []) {
      indegree.set(next, (indegree.get(next) ?? 0) - 1)
      if (indegree.get(next) === 0) queue.push(next)
    }
  }
  if (seen !== nodes.size) throw new Error('cycle in topic progression')
  return edges
}