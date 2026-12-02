import { ChartBarIcon, ChartPieIcon, InboxStackIcon } from '@heroicons/react/24/outline';
import FleetInsights from './FleetInsights';
import IntegrityDashboard from './IntegrityDashboard';
import ReviewQueue from './ReviewQueue';
import ReviewWorkbench from './ReviewWorkbench';
import useReviewBadge from './useReviewBadge';

export const routes = [
  { path: '/app/integrity', element: <IntegrityDashboard /> },
  { path: '/app/integrity/insights', element: <FleetInsights /> },
  { path: '/app/integrity/review', element: <ReviewWorkbench /> },
  { path: '/app/review-queue', element: <ReviewQueue /> },
];

export const nav = [
  { to: '/app/integrity', label: 'Integrity', icon: ChartBarIcon, order: 35 },
  { to: '/app/integrity/insights', label: 'Fleet insights', icon: ChartPieIcon, order: 36 },
  {
    to: '/app/review-queue',
    label: 'Review Queue',
    icon: InboxStackIcon,
    order: 40,
    useBadge: useReviewBadge,
    badgeLabel: (count) => `${count} records awaiting review`,
  },
];
