import api from '../../api/http';

export const assetsAPI = {
  records: (params) => api.get('/maintenance/records', { params }),
  assets: (params) => api.get('/maintenance/assets', { params }),
  // Supervisors and admins only; 201 with the new asset, 409 when the tail number exists.
  register: (body) => api.post('/maintenance/assets', body),
  assetHistory: (assetId) => api.get(`/maintenance/assets/${assetId}/history`),
};
