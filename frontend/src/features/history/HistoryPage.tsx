import { useQuery } from '@tanstack/react-query'
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Eye, History } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { getDatasets, getInvestigationHistory } from '@/lib/api'
import type { HistorySort, HistoryStatus } from '@/types/investigation'

const statuses: Record<HistoryStatus, string> = {
  grounded: 'Grounded', partially_grounded: 'Partially grounded', not_grounded: 'Not grounded', unknown: 'Unknown',
}
const columns: [HistorySort, string][] = [
  ['question', 'Question'], ['dataset', 'Dataset'], ['grounding_verdict', 'Status'],
  ['investigation_id', 'Investigation ID'], ['created_at', 'Created'],
]
const fieldClass = 'focus-ring h-12 w-full rounded-lg border bg-card px-3 text-sm'

export function HistoryPage() {
  const [params, setParams] = useSearchParams()
  const rawPage = Number(params.get('page') || 1)
  const page = Number.isInteger(rawPage) && rawPage > 0 && rawPage <= 1_000_000 ? rawPage : 1
  const rawSize = Number(params.get('page_size') || 20)
  const pageSize = Number.isInteger(rawSize) && rawSize > 0 && rawSize <= 100 ? rawSize : 20
  const search = (params.get('search') || '').slice(0, 500)
  const dataset = (params.get('dataset') || '').slice(0, 50)
  const rawStatus = params.get('status') || ''
  const status = Object.hasOwn(statuses, rawStatus) ? rawStatus as HistoryStatus : undefined
  const sortBy = columns.find(([key]) => key === params.get('sort_by'))?.[0] || 'created_at'
  const order = params.get('order') === 'asc' ? 'asc' : 'desc'
  const query = { page, page_size: pageSize, search: search || undefined, dataset: dataset || undefined, status, sort_by: sortBy, order } as const
  const history = useQuery({ queryKey: ['investigation-history', query], queryFn: ({ signal }) => getInvestigationHistory(query, signal), retry: false })
  const datasets = useQuery({ queryKey: ['datasets'], queryFn: ({ signal }) => getDatasets(signal), retry: false })
  const choices = [...new Set([...(datasets.data || []), ...(dataset ? [dataset] : [])])]
  const data = history.data
  const pages = data ? Math.max(1, Math.ceil(data.total / pageSize)) : 1
  const filtered = !!(search || dataset || status)

  function update(values: Record<string, string>, resetPage = true) {
    setParams(previous => {
      const next = new URLSearchParams(previous)
      if (resetPage) next.delete('page')
      Object.entries(values).forEach(([key, value]) => { if (value) next.set(key, value); else next.delete(key) })
      return next
    })
  }

  return (
    <>
      <PageHeader title="Investigation History" description="Browse and revisit your past investigations." />
      <form key={search} onSubmit={event => {
        event.preventDefault()
        update({ search: String(new FormData(event.currentTarget).get('search') || '').trim() })
      }} className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_200px_200px]">
        <div className="sm:col-span-2 lg:col-span-1">
          <label htmlFor="history-search" className="sr-only">Search investigations</label>
          <div className="flex gap-2">
            <input id="history-search" name="search" type="search" maxLength={500} defaultValue={search} placeholder="Search questions or datasets…" className={fieldClass} />
            <Button type="submit" className="h-12">Search</Button>
          </div>
        </div>
        <div>
          <label htmlFor="history-dataset" className="sr-only">Filter by dataset</label>
          <select id="history-dataset" value={dataset} onChange={event => update({ dataset: event.target.value })} className={fieldClass}>
            <option value="">All datasets</option>
            {choices.map(name => <option key={name} value={name}>{name}</option>)}
          </select>
          {datasets.isError && <Button type="button" variant="link" onClick={() => void datasets.refetch()}>Retry loading datasets</Button>}
        </div>
        <div>
          <label htmlFor="history-status" className="sr-only">Filter by grounding status</label>
          <select id="history-status" value={status || ''} onChange={event => update({ status: event.target.value })} className={fieldClass}>
            <option value="">All statuses</option>
            {Object.entries(statuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </div>
      </form>
      {filtered && <Button className="mb-4" variant="outline" onClick={() => update({ search: '', dataset: '', status: '' })}>Clear filters</Button>}
      <Card className="gap-0 overflow-hidden border py-0 shadow-panel ring-0" aria-busy={history.isFetching}>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[850px] text-left text-sm">
            <caption className="sr-only">Saved investigations. Dates use your local timezone.</caption>
            <thead className="border-b bg-secondary/50 text-muted-foreground">
              <tr>
                {columns.map(([key, label]) => <th key={key} scope="col" className="px-4 py-3" aria-sort={sortBy === key ? order === 'asc' ? 'ascending' : 'descending' : 'none'}>
                  <button className="focus-ring flex items-center gap-2 rounded-sm text-left font-medium" onClick={() => update({ sort_by: key, order: sortBy === key && order === 'desc' ? 'asc' : 'desc' })}>
                    {label}{sortBy === key && (order === 'asc' ? <ArrowUp aria-hidden="true" className="size-4" /> : <ArrowDown aria-hidden="true" className="size-4" />)}
                  </button>
                </th>)}
                <th scope="col" className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {!history.isError && data?.records.map(record => <tr key={record.investigation_id} className="border-b last:border-0 hover:bg-secondary/20">
                <td className="max-w-md whitespace-normal break-words px-4 py-4">{record.question}</td>
                <td className="px-4 py-4"><span className="rounded-full bg-primary/15 px-3 py-1 text-link">{record.dataset}</span></td>
                <td className="px-4 py-4"><span className={`inline-block rounded-full px-3 py-1 ${record.grounding_verdict === 'grounded' ? 'bg-success/10 text-success' : 'bg-secondary text-muted-foreground'}`}>
                  {statuses[record.grounding_verdict as HistoryStatus] || record.grounding_verdict || 'Unknown'}
                </span></td>
                <td className="px-4 py-4 font-mono">{record.investigation_id}</td>
                <td className="px-4 py-4"><time dateTime={record.created_at}>{new Date(record.created_at).toLocaleString()}</time></td>
                <td className="px-4 py-4"><Link to={`/investigations/${record.investigation_id}`} aria-label={`View investigation ${record.investigation_id}`} className="focus-ring inline-flex items-center gap-2 rounded-lg bg-secondary px-3 py-2"><Eye aria-hidden="true" className="size-4" />View</Link></td>
              </tr>)}
            </tbody>
          </table>
        </div>
        {(history.isPending || history.isError || data?.records.length === 0) && <div className="flex flex-col items-center gap-4 px-5 py-16 text-center" role="status">
          <History aria-hidden="true" className="size-8 text-muted-foreground" />
          <h2 className="text-lg font-semibold">{history.isPending ? 'Loading investigations…' : history.isError ? 'Unable to load history' : page > pages ? 'No investigations on this page' : filtered ? 'No matching investigations' : 'No investigations yet'}</h2>
          {history.isError ? <><p className="text-sm text-muted-foreground">Check your connection and confirm the history service is available, then try again.</p><Button onClick={() => void history.refetch()} disabled={history.isFetching}>Retry</Button></> : !history.isPending && <>
            <p className="text-sm text-muted-foreground">{page > pages ? 'Return to the first page to see available results.' : filtered ? 'Try a different search or clear your filters.' : 'Start an investigation to see saved reports here.'}</p>
            {page > pages ? <Button onClick={() => update({ page: '1' }, false)}>First page</Button> : <Link className="focus-ring rounded-sm text-link underline" to="/investigate">Start an investigation</Link>}
          </>}
        </div>}
        <div className="flex flex-wrap items-center justify-between gap-4 border-t px-5 py-4">
          <p className="text-sm text-muted-foreground" aria-live="polite">{history.isError ? 'Count unavailable' : !data ? 'Loading…' : data.records.length ? `Showing ${(page - 1) * pageSize + 1}–${(page - 1) * pageSize + data.records.length} of ${data.total} investigations` : `${data.total} investigations`}</p>
          <div className="flex flex-wrap items-center gap-4">
            <label className="flex items-center gap-2 text-sm">Rows per page<select value={pageSize} onChange={event => update({ page_size: event.target.value })} className="focus-ring rounded-lg border bg-background p-2">{[...new Set([10, 20, 50, 100, pageSize])].sort((a, b) => a - b).map(size => <option key={size}>{size}</option>)}</select></label>
            <nav aria-label="History pagination" className="flex items-center gap-3">
              <Button variant="secondary" size="icon" disabled={page <= 1 || history.isFetching} aria-label="Previous page" onClick={() => update({ page: String(page - 1) }, false)}><ChevronLeft /></Button>
              <span className="text-sm">Page {page}{data && !history.isError ? ` of ${pages}` : ''}</span>
              <Button variant="secondary" size="icon" disabled={!data || history.isError || page >= pages || history.isFetching || page >= 1_000_000} aria-label="Next page" onClick={() => update({ page: String(page + 1) }, false)}><ChevronRight /></Button>
            </nav>
          </div>
        </div>
      </Card>
    </>
  )
}
