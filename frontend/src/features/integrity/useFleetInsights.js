import { integrityAPI } from './api';
import useLoad from './useLoad';

const fetchInsights = () => integrityAPI.insights();

// GET /integrity/insights: descriptive counts, see backend/integrity/insights.py for the shape.
export default function useFleetInsights() {
  return useLoad(fetchInsights);
}
