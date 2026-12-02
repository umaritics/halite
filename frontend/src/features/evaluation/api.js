import api from '../../api/http';

export const evaluationAPI = {
  summary: (signal) => api.get('/evaluation/summary', { signal }),
  overview: (signal) => api.get('/evaluation/overview', { signal }),
  runs: (params, signal) => api.get('/evaluation/runs', { params, signal }),
  run: (id, signal) => api.get(`/evaluation/runs/${encodeURIComponent(id)}`, { signal }),
  pairs: (params, signal) => api.get('/evaluation/pairs', { params, signal }),
  replay: (pairId, methods = 'b1,b2,b5', signal) =>
    api.get(`/evaluation/replay/${encodeURIComponent(pairId)}`, { params: { methods }, signal }),
};
