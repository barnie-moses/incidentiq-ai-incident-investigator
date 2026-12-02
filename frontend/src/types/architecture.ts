export interface SourceReference { label: string; path: string }
export interface ArchitectureDecision {
  id: string
  title: string
  decision: string
  reason: string
  pros: string[]
  cons: string[]
  alternatives: string[]
  status: 'implemented' | 'planned' | 'evaluating'
  references: SourceReference[]
}
export interface ArchitectureResponse {
  schema_version: '1.0'
  content_version: string
  reviewed_on: string
  kind: 'reviewed_documentation'
  title: string
  summary: string
  limitations: string[]
  dataset: { name: string; maintainer: string; url: string; citation_url: string; acknowledgement: string; references: SourceReference[] }
  sections: { id: string; title: string; decisions: ArchitectureDecision[] }[]
  technology_stack: { id: string; title: string; items: { name: string; purpose: string; references: SourceReference[] }[] }[]
  workflow: {
    id: string; title: string; description: string; image_url: string; alt_text: string
    nodes: { id: string; label: string; x: number; y: number }[]
    edges: { source: string; target: string; label: string }[]
    references: SourceReference[]
  }
  references: SourceReference[]
}
