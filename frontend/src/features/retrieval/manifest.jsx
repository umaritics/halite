import { Navigate } from 'react-router-dom';
import { MagnifyingGlassCircleIcon } from '@heroicons/react/24/outline';
import EvidenceSearchPage from './EvidenceSearchPage';

export const routes = [
  { path: '/app/search', element: <EvidenceSearchPage /> },
  { path: '/app/retrieval', element: <Navigate to="/app/search" replace /> },
];

export const nav = [
  { to: '/app/search', label: 'Evidence Search', icon: MagnifyingGlassCircleIcon, order: 25 },
];
