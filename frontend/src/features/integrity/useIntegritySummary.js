import { integrityAPI } from './api';
import useLoad from './useLoad';

const fetchSummary = () => integrityAPI.summary();

// GET /integrity/summary: { title, link, stats: [{ label, value, hint? }] }
export default function useIntegritySummary() {
  return useLoad(fetchSummary);
}
