import { useRef, useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { Activity, ArrowRight, ChartNoAxesColumnIncreasing, Database, ExternalLink, History, Search, ShieldCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { getDatasets, getInvestigationHistory } from '@/lib/api'

const prompts = ['Why did the sessions expire?', 'What caused the timeout?', 'Which errors occurred?']
const metricDefinitions = [
  { label: 'Total investigations', icon: Activity },
  { label: 'Verified (grounded)', icon: ShieldCheck },
  { label: 'Grounding rate', icon: ChartNoAxesColumnIncreasing },
]

export function OverviewPage() {
  const navigate = useNavigate()
  const questionInput = useRef<HTMLInputElement>(null)
  const [dataset, setDataset] = useState('')
  const [question, setQuestion] = useState('')
  const datasets = useQuery({
    queryKey: ['datasets'],
    queryFn: ({ signal }) => getDatasets(signal),
    retry: false,
    refetchOnWindowFocus: false,
  })
  const historyQuery = { page: 1, page_size: 5, sort_by: 'created_at', order: 'desc' } as const
  const recent = useQuery({
    queryKey: ['investigation-history', historyQuery],
    queryFn: ({ signal }) => getInvestigationHistory(historyQuery, signal),
    retry: false,
  })
  const groundedQuery = { ...historyQuery, page_size: 1, status: 'grounded' } as const
  const grounded = useQuery({
    queryKey: ['investigation-history', groundedQuery],
    queryFn: ({ signal }) => getInvestigationHistory(groundedQuery, signal),
    retry: false,
  })
  // Use server totals across all records, never counts from the displayed page.
  const total = recent.data?.total
  const groundedTotal = grounded.data?.total
  const metricValues = [
    recent.isError ? 'Unavailable' : total ?? 'Loading…',
    grounded.isError ? 'Unavailable' : groundedTotal ?? 'Loading…',
    recent.isError || grounded.isError ? 'Unavailable'
      : total === undefined || groundedTotal === undefined ? 'Loading…'
      : total === 0 ? '—' : `${((groundedTotal / total) * 100).toFixed(1)}%`,
  ]
  const choices = datasets.data ?? []
  const selectedDataset = choices.includes(dataset) ? dataset : ''
  const canSubmit = !datasets.isError && !datasets.isPending && !!selectedDataset && !!question.trim()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSubmit) return
    const params = new URLSearchParams({ dataset: selectedDataset, question: question.trim() })
    navigate(`/investigate?${params.toString()}`)
  }

  return (
    <div className="space-y-6">
      <header className="relative overflow-hidden py-3 md:py-5">
        <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-20 size-72 rounded-full bg-primary/10 blur-3xl" />
        <h1 className="page-title relative max-w-4xl">Investigate incidents with <span className="text-link">confidence.</span></h1>
        <p className="relative mt-3 text-base text-muted-foreground md:text-lg">AI-powered production log investigation, grounded in evidence.</p>
      </header>

      <Card className="border shadow-panel ring-0">
        <CardContent>
          <form onSubmit={submit} className="space-y-4">
            <div className="grid items-end gap-4 lg:grid-cols-[minmax(180px,1fr)_minmax(0,2.5fr)_auto]">
              <div className="min-w-0 space-y-2">
                <label htmlFor="overview-dataset" className="block font-medium">Select dataset</label>
                <select id="overview-dataset" required value={selectedDataset}
                  onChange={(event) => setDataset(event.target.value)}
                  disabled={datasets.isPending || datasets.isError || choices.length === 0}
                  aria-describedby="dataset-status"
                  className="focus-ring h-12 w-full min-w-0 rounded-lg border bg-background px-3 text-base disabled:opacity-60">
                  <option value="" disabled>{datasets.isPending ? 'Loading datasets…' : datasets.isError ? 'Datasets unavailable' : choices.length === 0 ? 'No datasets available' : 'Choose a dataset'}</option>
                  {choices.map((name) => <option key={name} value={name}>{name}</option>)}
                </select>
              </div>
              <div className="min-w-0 space-y-2">
                <label htmlFor="overview-question" className="block font-medium">Describe the incident or ask a question</label>
                <input ref={questionInput} id="overview-question" required value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  placeholder="e.g., Why did the sessions expire?"
                  className="focus-ring h-12 w-full rounded-lg border bg-background px-3 text-base placeholder:text-muted-foreground" />
              </div>
              <Button type="submit" disabled={!canSubmit} className="h-12 px-5"><Search aria-hidden="true" />Investigate<ArrowRight aria-hidden="true" /></Button>
            </div>
            <div id="dataset-status" role="status" aria-live="polite" className="text-sm text-muted-foreground">
              {datasets.isPending ? 'Loading available datasets from the backend…' : datasets.isError ? (
                <div className="flex flex-wrap items-center gap-3">
                  <span>Unable to load datasets. Check the backend connection and try again.</span>
                  <Button type="button" variant="outline" disabled={datasets.isFetching} onClick={() => void datasets.refetch()}>{datasets.isFetching ? 'Retrying…' : 'Retry'}</Button>
                </div>
              ) : choices.length === 0 ? 'No datasets have been ingested yet. Ingest log data in the backend, then refresh.' : 'Select a dataset and enter a question to continue.'}
              {!datasets.isPending && !datasets.isError && choices.length === 0 && (
                <Button type="button" variant="outline" className="ml-3" disabled={datasets.isFetching} onClick={() => void datasets.refetch()}>{datasets.isFetching ? 'Refreshing…' : 'Refresh datasets'}</Button>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="mr-1 text-sm font-medium">Example questions:</span>
              {prompts.map((prompt) => (
                <Button key={prompt} type="button" variant="secondary" className="h-auto min-h-8 whitespace-normal rounded-full px-3 py-1.5 text-left"
                  onClick={() => { setQuestion(prompt); questionInput.current?.focus() }}>{prompt}</Button>
              ))}
            </div>
          </form>
        </CardContent>
      </Card>


      <section aria-label="Summary metrics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="border shadow-panel ring-0">
          <CardContent className="flex items-center gap-3">
            <span className="rounded-lg bg-primary/15 p-3 text-link"><Database aria-hidden="true" className="size-6" /></span>
            <div><p className="text-xl font-semibold">{datasets.isPending ? 'Loading…' : datasets.isError ? 'Unavailable' : choices.length}</p><h2 className="mt-1 text-sm text-muted-foreground">Available datasets</h2></div>
          </CardContent>
        </Card>
        {metricDefinitions.map(({ label, icon: Icon }, index) => (
          <Card key={label} className="border shadow-panel ring-0">
            <CardContent className="flex items-center gap-3">
              <span className="rounded-lg bg-secondary p-3 text-muted-foreground"><Icon aria-hidden="true" className="size-6" /></span>
              <div><p className="font-medium">{metricValues[index]}</p><h2 className="mt-1 text-sm text-muted-foreground">{label}</h2></div>
            </CardContent>
          </Card>
        ))}
      </section>
      <section aria-labelledby="recent-investigations" className="rounded-xl border bg-card p-5 shadow-panel">
        <div className="flex items-center justify-between gap-3">
          <h2 id="recent-investigations" className="text-lg font-semibold">Recent investigations</h2>
          <Link to="/history" className="focus-ring rounded-sm text-link underline">View all</Link>
        </div>
        {recent.isPending || recent.isError || recent.data.records.length === 0 ? (
          <div role="status" className="flex flex-col items-center gap-3 py-7 text-center">
            <History aria-hidden="true" className="size-7 text-muted-foreground" />
            <p className="font-medium">{recent.isPending ? 'Loading investigations…' : recent.isError ? 'Unable to load recent investigations' : 'No investigations yet'}</p>
            <p className="max-w-lg text-sm text-muted-foreground">{recent.isError ? 'Check the backend connection and try again.' : !recent.isPending ? 'Start with a dataset and question above. Saved reports will appear here.' : 'Fetching saved reports from the backend.'}</p>
            {recent.isError && <Button variant="outline" disabled={recent.isFetching} onClick={() => void recent.refetch()}>Retry recent investigations</Button>}
          </div>
        ) : (
          <ul className="mt-4 divide-y">
            {recent.data.records.map(record => <li key={record.investigation_id} className="flex flex-wrap items-center justify-between gap-3 py-4">
              <div className="min-w-0 flex-1 basis-64">
                <Link to={`/investigations/${record.investigation_id}`} className="focus-ring break-words rounded-sm font-medium text-link underline">{record.question}</Link>
                <p className="mt-1 break-words text-sm text-muted-foreground">{record.dataset} · {record.grounding_verdict?.replaceAll('_', ' ') ?? 'Unknown'}</p>
              </div>
              <time dateTime={record.created_at} className="text-sm text-muted-foreground">{new Date(record.created_at).toLocaleString()}</time>
            </li>)}
          </ul>
        )}
        <p className="mt-3 text-sm text-muted-foreground">Grounding rate is the percentage of saved investigations with a grounded verdict.</p>
        {grounded.isError && <Button className="mt-3" variant="outline" disabled={grounded.isFetching} onClick={() => void grounded.refetch()}>Retry grounding metrics</Button>}
      </section>
      <aside aria-label="Dataset acknowledgment" className="flex flex-wrap items-center gap-3 rounded-xl border bg-sidebar px-4 py-3 text-sm">
        <Database aria-hidden="true" className="size-5 shrink-0 text-link" />
        <p className="min-w-0 flex-1 basis-64 text-muted-foreground"><span className="font-medium text-foreground">Dataset acknowledgment.</span> IncidentIQ uses public logs from LogPAI’s Loghub project. Credit belongs to the original contributors and researchers.</p>
        <a href="https://github.com/logpai/loghub" className="focus-ring inline-flex items-center gap-2 rounded-sm text-link hover:underline">View Loghub repository<ExternalLink aria-hidden="true" className="size-4" /></a>
      </aside>
    </div>
  )
}
