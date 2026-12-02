import { Link, Route, Routes } from 'react-router-dom'
import { AppLayout } from '@/app/AppLayout'
import { InvestigatePage } from '@/features/investigate/InvestigatePage'
import { InvestigationDetailPage } from '@/features/investigations/InvestigationDetailPage'
import { OverviewPage } from '@/features/overview/OverviewPage'
import { HistoryPage } from '@/features/history/HistoryPage'
import { DatasetsPage } from '@/features/datasets/DatasetsPage'
import { PageHeader } from '@/components/layout/PageHeader'
import { ArchitecturePage } from '@/features/architecture/ArchitecturePage'

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<OverviewPage />} />
        <Route path="investigate" element={<InvestigatePage />} />
        <Route path="investigations/:id" element={<InvestigationDetailPage />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="datasets" element={<DatasetsPage />} />
        <Route path="architecture" element={<ArchitecturePage />} />
        <Route path="*" element={<>
          <PageHeader title="Page not found" description="The requested page does not exist." />
          <Link to="/" className="focus-ring rounded-sm text-link underline">Return to overview</Link>
        </>} />
      </Route>
    </Routes>
  )
}
