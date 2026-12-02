import api from '../../api/http';

// getRecord re-runs the conflict engine, so it can reach a language model and gets a long
// timeout. The review screen no longer uses it; it stays only because the shared client
// still exposes it.
const MODEL_TIMEOUT_MS = 300000;
const PAGE_SIZE = 25;

export const integrityAPI = {
  getRecord: (id) => api.get(`/maintenance/records/${id}`, { timeout: MODEL_TIMEOUT_MS }),
  // The stored proposal for one queued record. Reads the graph only; no model is called.
  proposal: (id) => api.get(`/maintenance/review-queue/${id}/proposal`),
  // Read-only dashboard endpoints (no model call).
  summary: () => api.get('/integrity/summary'),
  // Descriptive fault counts over every record. Reads the graph only; no model is called.
  insights: () => api.get('/integrity/insights'),
  // Fault cases (citation chains), computed on read. No model call.
  cases: (params) => api.get('/integrity/cases', { params }),
  calibration: () => api.get('/integrity/calibration'),
  queue: (params) => api.get('/integrity/queue', { params }),
  // One page of the workbench queue: { items, next_cursor, total }. No model call.
  queuePage: (cursor, limit = PAGE_SIZE) =>
    api.get('/integrity/queue', { params: cursor ? { cursor, limit } : { limit } }),
  reviewQueue: () => api.get('/maintenance/review-queue'),
  reviewQueueCount: () => api.get('/maintenance/review-queue/count'),
  analysisStatus: () => api.get('/maintenance/analysis/status'),
  corrections: (params) => api.get('/maintenance/corrections', { params }),
  accept: (recordId, note) => api.post(`/maintenance/review-queue/${recordId}/accept`, { note }),
  reject: (recordId, note) => api.post(`/maintenance/review-queue/${recordId}/reject`, { note }),
};
