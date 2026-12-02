import { useQuery } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { getHealth } from '@/lib/api'

export function ApiHealth() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => getHealth(signal),
    retry: false,
    refetchOnWindowFocus: false,
  })

  return (
    <Card className="border shadow-panel ring-0">
      <CardHeader><CardTitle>Backend connection</CardTitle></CardHeader>
      <CardContent className="space-y-4">
        <p role="status" aria-live="polite" className="text-muted-foreground">
          {health.isFetching ? 'Checking API health…' : health.isError
            ? 'API unavailable. Start the backend and check the API URL and CORS configuration.'
            : 'API is healthy.'}
        </p>
        <Button onClick={() => void health.refetch()} disabled={health.isFetching}>Check again</Button>
      </CardContent>
    </Card>
  )
}
