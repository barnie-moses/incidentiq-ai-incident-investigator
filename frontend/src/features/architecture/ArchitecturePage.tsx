import { useRef, useState } from 'react'
import { Database, Layers, Scale } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useQuery } from '@tanstack/react-query'
import { apiBaseUrl, apiErrorMessage, getArchitecture } from '@/lib/api'
import { Button } from '@/components/ui/button'
import type { ArchitectureDecision } from '@/types/architecture'

const tabs = ['Architecture Overview', 'Design Decisions', 'Technology Stack']
const icons = [Layers, Scale, Database]
function DecisionCard({ item }: { item: ArchitectureDecision & { category: string } }) {
  return <Card className="h-full border shadow-panel ring-0">
    <CardHeader>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs"><span className="text-link">{item.category}</span><span className={`rounded-md border px-2 py-1 capitalize ${item.status === 'implemented' ? 'border-success/30 bg-success/10 text-success' : 'border-warning/30 bg-warning/10 text-warning'}`}>{item.status}</span></div>
      <CardTitle><h3 className="text-lg">{item.title}</h3></CardTitle>
    </CardHeader>
    <CardContent className="space-y-4 leading-relaxed">
      <p>{item.decision} {item.reason}</p>
    </CardContent>
  </Card>
}

export function ArchitecturePage() {
  const [active, setActive] = useState(0)
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([])
  const query = useQuery({ queryKey: ['architecture'], queryFn: ({ signal }) => getArchitecture(signal), retry: false })
  if (query.isPending) return <p role="status">Loading architecture documentation…</p>
  if (query.isError) return <div role="alert"><p>{apiErrorMessage(query.error)}</p><Button className="mt-3" onClick={() => void query.refetch()}>Retry</Button></div>
  const data = query.data
  const decisions = data.sections.flatMap((section) => section.decisions.map((decision) => ({ ...decision, category: section.title })))
  const stack = data.technology_stack
  return <>
    <PageHeader title={data.title} description={data.summary} />
    <p className="mb-5 rounded-lg border bg-card px-4 py-3 text-sm text-muted-foreground">An overview of the system’s design and the reasons behind key decisions.</p>
    <div role="tablist" aria-label="Architecture sections" className="mb-5 flex gap-3 overflow-x-auto pb-2">
      {tabs.map((label, index) => {
        const Icon = icons[index]
        return <button key={label} ref={(element) => { tabRefs.current[index] = element }} type="button" role="tab" id={`architecture-tab-${index}`} aria-controls={`architecture-panel-${index}`} aria-selected={active === index} tabIndex={active === index ? 0 : -1} onClick={() => setActive(index)} onKeyDown={(event) => {
          let next: number
          if (event.key === 'ArrowRight') next = (index + 1) % tabs.length
          else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length
          else if (event.key === 'Home') next = 0
          else if (event.key === 'End') next = tabs.length - 1
          else return
          event.preventDefault()
          setActive(next)
          tabRefs.current[next]?.focus()
        }} className={`focus-ring flex min-h-12 shrink-0 items-center gap-2 rounded-lg border px-5 text-sm font-medium ${active === index ? 'border-primary bg-primary text-primary-foreground' : 'bg-card hover:bg-muted'}`}><Icon aria-hidden="true" className="size-5" />{label}</button>
      })}
    </div>
    {tabs.map((label, index) => <section key={label} role="tabpanel" id={`architecture-panel-${index}`} aria-labelledby={`architecture-tab-${index}`} hidden={active !== index} tabIndex={0} className="focus-ring rounded-lg">
      {index === 0 ? <div className="space-y-6">
        <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(250px,1fr)]">
          <Card className="min-w-0 border shadow-panel ring-0"><CardHeader><CardTitle><h2 className="text-xl">{data.workflow.title}</h2></CardTitle><p className="text-muted-foreground">{data.workflow.description}</p></CardHeader><CardContent>
            <img className="w-full" src={`${apiBaseUrl}${data.workflow.image_url}`} alt={data.workflow.alt_text} />
          </CardContent></Card>
          <Card className="border shadow-panel ring-0"><CardHeader><CardTitle><h2 className="text-xl">About the system</h2></CardTitle></CardHeader><CardContent className="space-y-5 leading-relaxed"><p>{data.summary}</p><p>{data.dataset.acknowledgement}</p><a href={data.dataset.url} className="focus-ring block rounded-sm text-link underline">{data.dataset.name} ({data.dataset.maintainer})</a><a href={data.dataset.citation_url} className="focus-ring block rounded-sm text-link underline">Dataset reference</a></CardContent></Card>

        </div>
        <section aria-labelledby="key-decisions"><h2 id="key-decisions" className="mb-4 text-xl font-semibold">Key architectural decisions</h2><div className="grid gap-4 lg:grid-cols-3">{decisions.slice(0, 3).map((item) => <DecisionCard key={item.id} item={item} />)}</div></section>
      </div> : index === 1 ? <><h2 className="mb-4 text-xl font-semibold">Design decisions</h2><div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">{decisions.map((item) => <DecisionCard key={item.id} item={item} />)}</div></> : <><h2 className="mb-4 text-xl font-semibold">Technology stack</h2><div className="grid gap-4 lg:grid-cols-3">{stack.map((group) => <Card key={group.title} className="border shadow-panel ring-0"><CardHeader><CardTitle><h3 className="text-lg">{group.title}</h3></CardTitle></CardHeader><CardContent><dl className="space-y-5">{group.items.map((item) => <div key={item.name}><dt className="font-semibold">{item.name}</dt><dd className="mt-1 text-muted-foreground">{item.purpose}</dd></div>)}</dl></CardContent></Card>)}</div></>}
    </section>)}
  </>
}
