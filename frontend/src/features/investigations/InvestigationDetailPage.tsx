import axios from 'axios'
import { AlertCircle, LoaderCircle } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { apiErrorMessage, getInvestigation } from '@/lib/api'
import { InvestigationReport } from './InvestigationReport'

export function InvestigationDetailPage() {
  const { id = '' } = useParams()
  const validId = /^[1-9]\d*$/.test(id)
  const investigation = useQuery({
    queryKey: ['investigation', id],
    queryFn: ({ signal }) => getInvestigation(id, signal),
    enabled: validId,
    retry: false,
    refetchOnWindowFocus: false,
  })
  const status = axios.isAxiosError(investigation.error) ? investigation.error.response?.status : undefined
  const errorTitle = status === 404 ? 'Investigation not found' : status === 503 ? 'Investigation service unavailable' : 'Unable to load investigation'

  return <>
    <PageHeader title="Investigation details" description="Review the report and its supporting evidence." />
    {!validId ? <div role="alert" className="rounded-xl border bg-card p-6"><h2 className="font-semibold text-warning">Invalid investigation ID</h2><p className="mt-2 text-muted-foreground">Use a positive integer to open a saved investigation.</p></div> : investigation.isPending ? <div role="status" className="flex items-center gap-3 rounded-xl border bg-card p-8 text-muted-foreground"><LoaderCircle aria-hidden="true" className="size-5 animate-spin motion-reduce:animate-none" />Loading saved investigation…</div> : investigation.isError ? <div role="alert" className="space-y-3 rounded-xl border bg-card p-6">
      <h2 className="flex items-center gap-2 font-semibold text-warning"><AlertCircle aria-hidden="true" className="size-5" />{errorTitle}</h2>
      <p>{apiErrorMessage(investigation.error)}</p>
      {status !== 404 && <Button variant="outline" disabled={investigation.isFetching} onClick={() => void investigation.refetch()}>{investigation.isFetching ? 'Retrying…' : 'Retry'}</Button>}
    </div> : <InvestigationReport result={investigation.data} />}
    <Link to="/investigate" className="focus-ring mt-6 inline-block rounded-sm text-link underline">Start a new investigation</Link>
  </>
}
