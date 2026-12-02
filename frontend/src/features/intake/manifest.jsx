import { DocumentArrowUpIcon } from '@heroicons/react/24/outline';
import MaintenanceIngest from './MaintenanceIngest';
import IntakeExtract from './IntakeExtract';

export const routes = [
  { path: '/app/maintenance-ingest', element: <MaintenanceIngest /> },
  { path: '/app/maintenance-ingest/extract', element: <IntakeExtract /> },
];

export const nav = [
  { to: '/app/maintenance-ingest', label: 'Ingest', icon: DocumentArrowUpIcon, order: 50 },
];
