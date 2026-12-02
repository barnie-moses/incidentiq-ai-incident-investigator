export interface InvestigationRequest {
  question: string
  dataset: string
}

export interface InvestigationResponse extends InvestigationRequest {
  final_report: string | null
  grounding_verdict: string | null
  is_grounded: boolean
  verification_reason: string | null
  revision_count: number
  relevant_log_count: number
  context_log_count: number
  unsupported_claims: string[]
  missing_evidence: string[]
  investigation_id: number | null
  cache_hit: boolean
  cache_type: 'exact' | 'semantic' | 'miss' | null
}

export type HistoryStatus = 'grounded' | 'partially_grounded' | 'not_grounded' | 'unknown'
export type HistorySort = 'created_at' | 'question' | 'dataset' | 'grounding_verdict' | 'investigation_id'
export interface HistoryQuery {
  page: number
  page_size: number
  dataset?: string
  status?: HistoryStatus
  search?: string
  sort_by: HistorySort
  order: 'asc' | 'desc'
}
export interface InvestigationHistoryResponse {
  records: {
    investigation_id: number
    question: string
    dataset: string
    grounding_verdict: string | null
    is_grounded: boolean
    created_at: string
  }[]
  total: number
  page: number
  page_size: number
}
