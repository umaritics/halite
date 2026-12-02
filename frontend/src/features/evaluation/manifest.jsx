import { BeakerIcon } from '@heroicons/react/24/outline';
import EvaluationLabPage from './EvaluationLabPage';

export const routes = [
  { path: '/app/evaluation', element: <EvaluationLabPage /> },
];

export const nav = [
  { to: '/app/evaluation', label: 'Evaluation Lab', icon: BeakerIcon, order: 32 },
];
