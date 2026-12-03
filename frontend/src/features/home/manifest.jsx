import { Suspense, lazy } from 'react';
import { HomeIcon } from '@heroicons/react/24/outline';

const HomePage = lazy(() => import('./HomePage'));

function withSuspense(node) {
  return (
    <Suspense fallback={<p role="status" className="p-6 text-sm text-secondary">Loading dashboard…</p>}>
      {node}
    </Suspense>
  );
}

export const routes = [{ path: '/app/home', element: withSuspense(<HomePage />) }];
export const nav = [{ to: '/app/home', label: 'Home', icon: HomeIcon, order: 0 }];
