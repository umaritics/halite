import api from '../../api/http';

export const retrievalAPI = {
  summary: (signal) => api.get('/retrieval/summary', { signal }),
  assets: (signal) =>
    api.get('/maintenance/assets', { signal, params: { limit: 200, sort: 'tail' } }),
  search: (payload, signal) => api.post('/retrieval/search', payload, { signal }),
  rank: (payload, signal) => api.post('/retrieval/rank', payload, { signal }),
};
