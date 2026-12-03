import { Suspense, lazy } from 'react';
import { Navigate } from 'react-router-dom';
import { MagnifyingGlassIcon } from '@heroicons/react/24/outline';

const InvestigationsPage = lazy(() => import('./InvestigationsPage'));
const InvestigationWorkspace = lazy(() => import('./InvestigationWorkspace'));
const QuickDiagnose = lazy(() => import('./QuickDiagnose'));
const ResearchPage = lazy(() => import('./ResearchPage'));

function withSuspense(node) {
  return (
    <Suspense fallback={<p role="status" className="p-6 text-sm text-secondary">Loading investigation view…</p>}>
      {node}
    </Suspense>
  );
}

export const routes = [
  { path: '/app/investigations/experiments', element: withSuspense(<ResearchPage />) },
  { path: '/app/investigations/quick', element: withSuspense(<QuickDiagnose />) },
  { path: '/app/investigations', element: withSuspense(<InvestigationsPage />) },
  { path: '/app/investigations/:id', element: withSuspense(<InvestigationWorkspace />) },
  { path: '/app/diagnostics', element: <Navigate to="/app/investigations" replace /> },
];
export const nav = [{ to: '/app/investigations', label: 'Investigations', icon: MagnifyingGlassIcon, order: 30 }];
