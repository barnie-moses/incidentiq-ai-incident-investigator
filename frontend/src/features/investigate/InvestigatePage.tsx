import { useRef, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { LoaderCircle, Play } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { apiErrorMessage, createInvestigation, getDatasets, getConfiguration } from '@/lib/api'
import { InvestigationReport } from '@/features/investigations/InvestigationReport'
import type { InvestigationResponse } from '@/types/investigation'

const prompts = ['What caused the timeout?', 'Which errors are most common?', 'Why did the session close?']
const steps = [
  ['Retrieve', 'Find relevant logs from the selected dataset.'],
  ['Analyze', 'Use Gemini to reason over the evidence.'],
  ['Verify', 'Check findings against retrieved logs.'],
  ['Report', 'Return an investigation report.'],
]

export function InvestigatePage() {
  const [params] = useSearchParams()
  // Remount when the URL changes so a new Overview handoff replaces the draft.
  return <InvestigationForm key={params.toString()} initialDataset={params.get('dataset') ?? ''} initialQuestion={params.get('question') ?? ''} />
}

function InvestigationForm({ initialDataset, initialQuestion }: { initialDataset: string; initialQuestion: string }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [dataset, setDataset] = useState(initialDataset)
  const [question, setQuestion] = useState(initialQuestion)
  const [validation, setValidation] = useState('')
  const [inlineResult, setInlineResult] = useState<InvestigationResponse | null>(null)
  const submitting = useRef(false)
  const questionInput = useRef<HTMLTextAreaElement>(null)
  const datasets = useQuery({ queryKey: ['datasets'], queryFn: ({ signal }) => getDatasets(signal), retry: false, refetchOnWindowFocus: false })
  const configuration = useQuery({ queryKey: ['configuration'], queryFn: ({ signal }) => getConfiguration(signal), retry: false })
  const choices = datasets.data ?? []
  const validDataset = choices.includes(dataset)
  const mutation = useMutation({ mutationFn: createInvestigation, retry: false, onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['investigation-history'] }) }, onSettled: () => { submitting.current = false } })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting.current) return
    if (!validDataset || question.trim().length < 5) {
      setValidation('Select an available dataset and enter a question with at least five characters.')
      return
    }
    setValidation('')
    setInlineResult(null)
    submitting.current = true
    mutation.mutate({ dataset, question: question.trim() }, {
      // Per-call callbacks are not run after unmount, preventing stale navigation.
      onSuccess: (result) => {
        if (result.investigation_id != null) navigate(`/investigations/${result.investigation_id}`)
        else setInlineResult(result)
      },
    })
  }

  return <>
    <PageHeader title="New investigation" description="Ask a question about a system or application incident and get an evidence-grounded analysis." />
    <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <div className="min-w-0 space-y-5">
        <Card className="border shadow-panel ring-0">
          <CardHeader><CardTitle><h2>Investigation request</h2></CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={submit} className="space-y-5" aria-busy={mutation.isPending}>
              <fieldset disabled={mutation.isPending} className="min-w-0 space-y-5 disabled:opacity-70">
                <div className="space-y-2">
                  <label htmlFor="investigate-dataset" className="block font-medium">Select dataset <span aria-hidden="true">*</span></label>
                  <select id="investigate-dataset" required value={validDataset ? dataset : ''} onChange={(event) => setDataset(event.target.value)} disabled={datasets.isPending || datasets.isError || choices.length === 0}
                    aria-describedby="investigate-dataset-status" className="focus-ring h-12 w-full min-w-0 rounded-lg border bg-background px-3">
                    <option value="" disabled>{datasets.isPending ? 'Loading datasets…' : 'Choose a dataset'}</option>
                    {choices.map((name) => <option key={name} value={name}>{name}</option>)}
                  </select>
                  <div id="investigate-dataset-status" role="status" className="text-sm text-muted-foreground">
                    {datasets.isPending ? 'Loading available datasets…' : datasets.isError ? 'Unable to load datasets. Check the backend connection.' : choices.length === 0 ? 'No datasets have been ingested yet. Ingest logs in the backend, then refresh.' : dataset && !validDataset ? 'The selected dataset is no longer available. Choose another dataset.' : 'Choose the logs you want to investigate.'}
                  </div>
                  {(datasets.isError || (!datasets.isPending && choices.length === 0)) && <Button type="button" variant="outline" disabled={datasets.isFetching} onClick={() => void datasets.refetch()}>{datasets.isFetching ? 'Loading…' : 'Refresh datasets'}</Button>}
                </div>
                <div className="space-y-2">
                  <label htmlFor="investigate-question" className="block font-medium">Describe the incident or ask a question <span aria-hidden="true">*</span></label>
                  <textarea ref={questionInput} id="investigate-question" required minLength={5} rows={6} value={question} onChange={(event) => setQuestion(event.target.value)} aria-describedby="question-help" placeholder="What happened, and what would you like to understand?" className="focus-ring w-full resize-y rounded-lg border bg-background p-3 text-base placeholder:text-muted-foreground" />
                  <p id="question-help" className="text-sm text-muted-foreground">At least 5 characters. Include relevant symptoms or error messages.</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm">Example questions:</span>
                  {prompts.map((prompt) => <Button key={prompt} type="button" variant="secondary" className="h-auto min-h-8 whitespace-normal rounded-full px-3 py-2 text-left" onClick={() => { setQuestion(prompt); questionInput.current?.focus() }}>{prompt}</Button>)}
                </div>
              </fieldset>
              {validation && <p role="alert" className="text-warning">{validation}</p>}
              {mutation.isError && <p role="alert" className="text-warning">{apiErrorMessage(mutation.error, true)}</p>}
              <Button type="submit" className="h-12 w-full" disabled={mutation.isPending || datasets.isError || !validDataset || question.trim().length < 5}>
                {mutation.isPending ? <LoaderCircle aria-hidden="true" className="animate-spin" /> : <Play aria-hidden="true" />}
                {mutation.isPending ? 'Investigation in progress…' : 'Run investigation'}
              </Button>
              {mutation.isPending && <p role="status" className="text-sm text-muted-foreground">Investigation in progress. This may take a few minutes. Keep this page open to receive the result.</p>}
            </form>
          </CardContent>
        </Card>
        <Card className="border shadow-panel ring-0">
          <CardHeader><CardTitle><h2>How it works</h2></CardTitle></CardHeader>
          <CardContent><ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{steps.map(([title, description], index) => <li key={title} className="rounded-lg border bg-background p-3"><h3 className="font-medium"><span className="mr-2 text-link">{index + 1}.</span>{title}</h3><p className="mt-2 text-sm text-muted-foreground">{description}</p></li>)}</ol></CardContent>
        </Card>
      </div>
      <aside className="min-w-0 space-y-5">
        <Card className="border shadow-panel ring-0">
          <CardHeader><CardTitle><h2>Default investigation configuration</h2></CardTitle></CardHeader>
          <CardContent className="space-y-5">
            {configuration.isPending && <p role="status">Loading configuration…</p>}
            {configuration.isError && <div role="status"><p>Unable to load backend configuration.</p><Button variant="outline" disabled={configuration.isFetching} onClick={() => void configuration.refetch()}>Retry configuration</Button></div>}
            <dl className="space-y-4">{[['Retrieval method', configuration.data?.retrieval_method ?? 'Unavailable'], ['Model', configuration.data?.model ?? 'Unavailable'], ['Top-K retrieved logs', configuration.data?.top_k ?? 'Unavailable']].map(([label, value]) => <div key={label}><dt className="mb-2 text-muted-foreground">{label}</dt><dd className="rounded-lg border bg-background p-3">{value}</dd></div>)}</dl>
            <p className="rounded-lg border border-primary/40 bg-primary/5 p-3 text-sm text-muted-foreground">Defaults are managed by the backend and cannot be changed here. Cache use is also backend-managed.</p>
          </CardContent>
        </Card>
        <Card className="border shadow-panel ring-0">
          <CardHeader><CardTitle><h2>Dataset information</h2></CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <p className="break-words font-medium">{validDataset ? dataset : 'Select a dataset to get started'}</p>
            <a href="https://github.com/logpai/loghub" className="focus-ring inline-block rounded-sm text-link underline">Source: Loghub (LogPAI)</a>
            <p className="text-sm text-muted-foreground">These public log datasets come from the Loghub project by the LogPAI research community. We acknowledge the original dataset contributors and researchers.</p>
          </CardContent>
        </Card>
      </aside>
    </div>
    {inlineResult && <section className="mt-6 space-y-4" aria-label="Investigation result"><h2 className="text-xl font-semibold">Investigation result</h2><p className="text-muted-foreground">The backend returned no investigation ID. This result is available here but cannot be reopened by URL.</p><InvestigationReport result={inlineResult} /></section>}
  </>
}
