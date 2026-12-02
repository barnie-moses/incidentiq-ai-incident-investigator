import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Database, ExternalLink, Info, Layers, Play, Search } from 'lucide-react'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { getDatasets } from '@/lib/api'

const loghubUrl = 'https://github.com/logpai/loghub'
// Directory names verified against the upstream repository on 2026-11-12.
const directories = ['Android', 'Apache', 'BGL', 'Hadoop', 'HDFS', 'HealthApp', 'HPC', 'Linux', 'Mac', 'OpenSSH', 'OpenStack', 'Proxifier', 'Spark', 'Thunderbird', 'Windows', 'Zookeeper']

function sourceUrl(name: string) {
  const directory = directories.find((entry) => entry.toLowerCase() === name.toLowerCase())
  return directory ? `${loghubUrl}/tree/master/${directory}` : loghubUrl
}

export function DatasetsPage() {
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState('asc')
  const datasets = useQuery({ queryKey: ['datasets'], queryFn: ({ signal }) => getDatasets(signal), retry: false, refetchOnWindowFocus: false })
  const names = datasets.data ?? []
  const visible = names.filter((name) => name.toLowerCase().includes(search.trim().toLowerCase()))
    .sort((a, b) => (sort === 'asc' ? 1 : -1) * a.localeCompare(b, 'en', { sensitivity: 'base', numeric: true }))

  return <>
    <div className="flex flex-wrap items-start justify-between gap-x-6">
      <PageHeader title="Datasets" description="Available log datasets for incident investigation. These public datasets come from the Loghub project by LogPAI." />
      <a href={loghubUrl} className="focus-ring mb-6 inline-flex min-h-11 items-center gap-2 rounded-lg border border-primary px-4 text-sm text-link hover:bg-primary/10"><ExternalLink aria-hidden="true" className="size-4" />View Loghub repository</a>
    </div>

    <div className="mb-5 grid gap-4 sm:grid-cols-2">
      <Card className="border shadow-panel ring-0"><CardContent className="flex items-center gap-4">
        <Database aria-hidden="true" className="size-12 rounded-lg bg-primary/10 p-2 text-link" />
        <div><p className="text-2xl font-semibold">{datasets.isPending ? '…' : datasets.isError ? 'Unavailable' : names.length}</p><p className="text-sm text-muted-foreground">Available datasets</p></div>
      </CardContent></Card>
      <Card className="border shadow-panel ring-0"><CardContent className="flex items-center gap-4">
        <Layers aria-hidden="true" className="size-12 rounded-lg bg-primary/10 p-2 text-link" />
        <div><a href={loghubUrl} className="focus-ring rounded-sm text-xl font-semibold hover:underline">Loghub (LogPAI)</a><p className="text-sm text-muted-foreground">Original dataset source</p></div>
      </CardContent></Card>
    </div>

    <div className="mb-5 flex flex-col gap-4 sm:flex-row">
      <div className="flex-1">
        <label htmlFor="dataset-search" className="sr-only">Search datasets</label>
        <div className="relative"><Search aria-hidden="true" className="pointer-events-none absolute top-3.5 left-3 size-5 text-muted-foreground" />
          <input id="dataset-search" type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search datasets (e.g., Apache, Zookeeper)" className="focus-ring h-12 w-full rounded-lg border bg-card pr-3 pl-10 placeholder:text-muted-foreground" />
        </div>
      </div>
      <label className="flex items-center gap-3 text-sm" htmlFor="dataset-sort">Sort by
        <select id="dataset-sort" value={sort} onChange={(event) => setSort(event.target.value)} className="focus-ring h-12 rounded-lg border bg-card px-3">
          <option value="asc">Name (A–Z)</option><option value="desc">Name (Z–A)</option>
        </select>
      </label>
    </div>

    {datasets.isPending ? <p role="status" className="py-12 text-center text-muted-foreground">Loading datasets…</p>
      : datasets.isError ? <Card className="border ring-0"><CardContent className="space-y-4 py-6"><p role="alert">Unable to load datasets. Check the backend connection and try again.</p><Button variant="outline" disabled={datasets.isFetching} onClick={() => void datasets.refetch()}>{datasets.isFetching ? 'Retrying…' : 'Retry'}</Button></CardContent></Card>
      : names.length === 0 ? <Card className="border ring-0"><CardContent className="space-y-4 py-6"><h2 className="font-semibold">No datasets available</h2><p className="text-muted-foreground">No datasets have been ingested yet. Ingest logs in the backend, then refresh.</p><Button variant="outline" disabled={datasets.isFetching} onClick={() => void datasets.refetch()}>{datasets.isFetching ? 'Refreshing…' : 'Refresh datasets'}</Button></CardContent></Card>
      : <>
        <p role="status" className="mb-4 text-sm text-muted-foreground">Showing {visible.length} of {names.length} datasets</p>
        {visible.length === 0 ? <div className="space-y-3 rounded-lg border bg-card p-8 text-center"><h2 className="font-semibold">No matching datasets</h2><p className="text-muted-foreground">Try another dataset name or clear your search.</p><Button variant="outline" onClick={() => setSearch('')}>Clear search</Button></div>
          : <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
            {visible.map((name) => <Card key={name} className="min-w-0 border shadow-panel ring-0">
              <CardHeader><CardTitle className="flex items-start gap-3"><Database aria-hidden="true" className="size-6 shrink-0 text-link" /><h2 className="min-w-0 break-words text-lg">{name}</h2></CardTitle></CardHeader>
              <CardContent className="flex flex-1 flex-col gap-5">
                <a href={sourceUrl(name)} className="focus-ring self-start rounded-sm text-sm text-link hover:underline" aria-label={`Source for ${name}: Loghub (LogPAI)`}>Source: Loghub (LogPAI)</a>
                <div className="mt-auto flex flex-wrap items-center justify-between gap-3 border-t pt-4">
                  <a href={sourceUrl(name)} aria-label={`View original source for ${name}`} className="focus-ring inline-flex min-h-10 items-center gap-2 rounded-sm text-sm text-link underline">View source<ExternalLink aria-hidden="true" className="size-4" /></a>
                  <Link to={`/investigate?${new URLSearchParams({ dataset: name })}`} aria-label={`Investigate ${name}`} className="focus-ring inline-flex min-h-10 items-center gap-2 rounded-lg bg-primary px-3 text-sm font-medium text-primary-foreground hover:bg-primary/80"><Play aria-hidden="true" className="size-4" />Investigate</Link>
                </div>
              </CardContent>
            </Card>)}
          </div>}
      </>}

    <aside aria-label="Dataset acknowledgment" className="mt-6 flex items-start gap-3 rounded-lg border border-primary/40 bg-primary/10 p-4 text-sm">
      <Info aria-hidden="true" className="size-5 shrink-0 text-link" />
      <p><strong>Dataset acknowledgment:</strong> IncidentIQ uses public log datasets from the <a href={loghubUrl} className="focus-ring rounded-sm text-link underline">Loghub project by LogPAI</a>. All dataset credits belong to the original contributors and researchers.</p>
    </aside>
  </>
}
