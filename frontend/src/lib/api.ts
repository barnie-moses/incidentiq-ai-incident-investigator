import type { ArchitectureResponse } from '@/types/architecture'
import axios from 'axios'
import type { HistoryQuery, InvestigationHistoryResponse, InvestigationRequest, InvestigationResponse } from '@/types/investigation'

// Accept either the server root or a base ending in /api/v1.
export function normalizeApiBaseUrl(value: string): string {
  return value.trim().replace(/\/+$/, '').replace(/(?:\/api\/v1)+$/, '')
}

export const apiBaseUrl = normalizeApiBaseUrl(
  import.meta.env.VITE_API_BASE_URL || '',
)

export const api = axios.create({
  baseURL: `${apiBaseUrl}/api/v1`,
  timeout: 30_000,
})

export async function getDatasets(signal?: AbortSignal): Promise<string[]> {
  const { data } = await api.get<unknown>('/datasets', { signal })
  if (
    !data || typeof data !== 'object' || !('datasets' in data) ||
    !Array.isArray(data.datasets) ||
    !data.datasets.every((name: unknown) => typeof name === 'string' && name.trim().length > 0)
  ) {
    throw new Error('Unexpected datasets response')
  }
  return [...new Set(data.datasets as string[])]
}

export async function getHealth(signal?: AbortSignal) {
  const { data } = await axios.get<{ status: string }>(`${apiBaseUrl}/health`, {
    signal,
    timeout: 5_000,
  })
  if (data.status !== 'ok') throw new Error('Unexpected health response')
  return data
}

// LLM investigations are synchronous and may take longer than ordinary reads.
export async function createInvestigation(request: InvestigationRequest) {
  const { data } = await api.post<InvestigationResponse>('/investigations', {
    question: request.question,
    dataset: request.dataset,
  }, { timeout: 180_000 })
  return data
}

export async function getInvestigation(id: string, signal?: AbortSignal) {
  const { data } = await api.get<InvestigationResponse>(`/investigations/${id}`, { signal })
  return data
}

export function apiErrorMessage(error: unknown, submitting = false): string {
  if (!axios.isAxiosError(error)) return 'An unexpected error occurred. Please try again.'
  if (!error.response) return submitting
    ? 'The connection was interrupted or timed out. The backend may still be processing this investigation. Wait before trying again to avoid duplicate work.'
    : 'Unable to connect to the backend. Check your connection and try again.'
  if (error.response.status === 404) return 'Investigation not found. Check the investigation ID.'
  if (error.response.status === 503) return 'The investigation service is temporarily busy or unavailable. Please wait before trying again.'
  if (error.response.status === 422) return 'Check your dataset and enter a question with at least five characters.'
  const message = error.response.data?.error?.message
  return typeof message === 'string' ? message : 'The request failed. Please try again.'
}


export async function getInvestigationHistory(params: HistoryQuery, signal?: AbortSignal) {
  const { data } = await api.get<InvestigationHistoryResponse>('/investigations', { params, signal })
  return data
}

export async function getArchitecture(signal?: AbortSignal) {
  const { data } = await api.get<ArchitectureResponse>('/architecture/decisions', { signal })
  if (data.schema_version !== '1.0' || data.kind !== 'reviewed_documentation') {
    throw new Error('Unsupported architecture response')
  }
  return data
}

export interface InvestigationConfiguration {
  model: string
  retrieval_method: string
  top_k: number
  candidate_k: number
  context_window: number
}
export interface EvidenceLog {
  log_id: number
  dataset: string | null
  timestamp: string | null
  level: string | null
  component: string | null
  message: string
  source_file: string | null
  line_number: number | null
  raw_log: string | null
}
export interface InvestigationEvidence {
  investigation_id: number
  status: 'available' | 'not_recorded'
  relevant_logs: EvidenceLog[]
  context_logs: EvidenceLog[]
}
export async function getConfiguration(signal?: AbortSignal) {
  const { data } = await api.get<InvestigationConfiguration>('/configuration', { signal })
  return data
}
export async function getEvidence(id: number, signal?: AbortSignal) {
  const { data } = await api.get<InvestigationEvidence>(`/investigations/${id}/evidence`, { signal })
  return data
}
