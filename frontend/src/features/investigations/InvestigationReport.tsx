import { useQuery } from '@tanstack/react-query'
import { getEvidence } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Database, FileText, ShieldCheck, ShieldAlert, ListFilter } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { InvestigationResponse } from '@/types/investigation'

export function InvestigationReport({ result }: { result: InvestigationResponse }) {
  const evidence = useQuery({
    queryKey: ['investigation-evidence', result.investigation_id],
    queryFn: ({ signal }) => getEvidence(result.investigation_id!, signal),
    enabled: result.investigation_id != null,
    retry: false,
  })
  return <div className="space-y-5">
    <header className="space-y-4 rounded-xl border bg-card p-5 shadow-panel">
      <h2 className="text-xl font-semibold leading-relaxed [overflow-wrap:anywhere]">{result.question}</h2>
      <div className="flex flex-wrap items-center gap-3 text-sm">
      <span className="inline-flex min-w-0 items-center gap-2 rounded-lg border px-3 py-2 [overflow-wrap:anywhere]"><Database aria-hidden="true" className="size-4 shrink-0 text-link" />Dataset: {result.dataset}</span>
      {result.investigation_id != null && <span className="font-mono text-muted-foreground">ID: {result.investigation_id}</span>}
      <span className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 ${result.is_grounded ? 'bg-success/10 text-success' : 'bg-warning/10 text-warning'}`}>{result.is_grounded ? <ShieldCheck aria-hidden="true" className="size-4" /> : <ShieldAlert aria-hidden="true" className="size-4" />}{result.is_grounded ? 'Grounded' : 'Not grounded'}</span>
    </div>
    <p className="text-sm text-muted-foreground">Grounding indicates support in retrieved evidence; it does not conclusively establish a root cause.</p>
    </header>
    <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <Card className="min-w-0 border shadow-panel ring-0">
        <CardHeader className="border-b"><CardTitle><h2 id="report-title" className="flex items-center gap-2"><FileText aria-hidden="true" className="size-5 text-link" />Investigation report</h2></CardTitle></CardHeader>
        <CardContent role="region" aria-labelledby="report-title" tabIndex={0} className="focus-ring space-y-6 [overflow-wrap:anywhere] lg:max-h-[65vh] lg:overflow-y-auto lg:overscroll-contain">
          <div className="whitespace-pre-wrap break-words leading-7">{result.final_report || 'No report was returned for this investigation.'}</div>
          <section className="space-y-4 border-t pt-5">
            <h3 className="font-semibold">Verification details</h3>
          <dl className="space-y-4">
            <div><dt className="text-muted-foreground">Grounding verdict</dt><dd className="break-words">{result.grounding_verdict || 'Not provided'}</dd></div>
            <div><dt className="text-muted-foreground">Verification reason</dt><dd className="whitespace-pre-wrap break-words">{result.verification_reason || 'Not provided'}</dd></div>
            <div><dt className="text-muted-foreground">Revisions</dt><dd>{result.revision_count}</dd></div>
            <div><dt className="text-muted-foreground">Cache metadata for this response</dt><dd>{result.cache_hit ? 'Cache hit' : 'No cache hit'}{result.cache_type != null && ` · ${result.cache_type}`}<p className="mt-1 text-xs text-muted-foreground">These flags describe this response. Loading a saved report does not indicate whether its original investigation used a cache.</p></dd></div>
          </dl>
          </section>
        </CardContent>
      </Card>
      <Card className="min-w-0 border shadow-panel ring-0">
        <CardHeader className="border-b"><CardTitle><h2 id="evidence-title" className="flex items-center gap-2"><ListFilter aria-hidden="true" className="size-5 text-link" />Supporting evidence</h2></CardTitle></CardHeader>
        <CardContent role="region" aria-labelledby="evidence-title" tabIndex={0} className="focus-ring space-y-6 [overflow-wrap:anywhere] lg:max-h-[65vh] lg:overflow-y-auto lg:overscroll-contain">
          <dl className="grid grid-cols-2 gap-3">
            <div className="rounded-lg bg-background p-3"><dt className="text-muted-foreground">Relevant logs</dt><dd className="mt-2 text-2xl font-semibold">{result.relevant_log_count}</dd></div>
            <div className="rounded-lg bg-background p-3"><dt className="text-muted-foreground">Context logs</dt><dd className="mt-2 text-2xl font-semibold">{result.context_log_count}</dd></div>
          </dl>
          {result.investigation_id == null ? <p>Evidence cannot be reopened without a saved investigation ID.</p>
            : evidence.isPending ? <p role="status">Loading supporting logs…</p>
            : evidence.isError ? <div role="status"><p>Unable to load supporting logs.</p><Button variant="outline" disabled={evidence.isFetching} onClick={() => void evidence.refetch()}>Retry evidence</Button></div>
            : evidence.data.status === 'not_recorded' ? <p>Supporting log details were not saved for this older investigation. Counts remain available.</p>
            : <>{[{ title: 'Relevant log details', logs: evidence.data.relevant_logs }, { title: 'Context log details', logs: evidence.data.context_logs }].map(group => <section key={group.title}>
              <h3 className="mb-3 font-semibold">{group.title}</h3>
              {group.logs.length === 0 ? <p className="text-muted-foreground">No logs in this group.</p> : <ul className="space-y-3">{group.logs.map((log, index) => <li key={`${log.log_id}-${index}`} className="space-y-2 rounded-lg border bg-background p-3">
                <p className="text-sm text-muted-foreground">Log {log.log_id} · {log.level ?? 'Level unavailable'} · {log.component ?? 'Component unavailable'}</p>
                <p className="text-xs text-muted-foreground">{log.timestamp ?? 'Timestamp unavailable'}</p>
                <pre className="whitespace-pre-wrap break-words font-mono text-xs">{log.message}</pre>
                <p className="text-xs text-muted-foreground">{log.source_file ?? 'Source unavailable'}{log.line_number != null && ` : line ${log.line_number}`}</p>
                {log.raw_log && <details><summary className="focus-ring cursor-pointer text-sm text-link">Raw log</summary><pre className="mt-2 whitespace-pre-wrap break-words font-mono text-xs">{log.raw_log}</pre></details>}
              </li>)}</ul>}
            </section>)}</>}

          {([{ title: 'Unsupported claims', items: result.unsupported_claims }, { title: 'Missing evidence', items: result.missing_evidence }]).map(({ title, items }) => <section key={title}>
            <h3 className="mb-2 font-medium">{title}</h3>
            {items.length ? <ul className="list-disc space-y-2 pl-5 text-muted-foreground">{items.map((item, index) => <li key={index} className="whitespace-pre-wrap break-words">{item}</li>)}</ul> : <p className="text-muted-foreground">None reported.</p>}
          </section>)}
        </CardContent>
      </Card>
    </div>
  </div>
}
