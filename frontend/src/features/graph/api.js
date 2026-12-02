import api from '../../api/http';

export const graphAPI = {
  /**
   * Lean graph overview.
   * @param {object} [opts]
   * @param {number} [opts.limit]
   * @param {string} [opts.include] parts,systems,models
   * @param {string} [opts.assetId] scope to one Asset UUID
   * @param {'cluster'|'fleet'} [opts.view]
   */
  overview: (opts = {}) => {
    const params = {};
    if (opts.limit != null) params.limit = opts.limit;
    if (opts.include) params.include = opts.include;
    if (opts.assetId) params.asset_id = opts.assetId;
    if (opts.view) params.view = opts.view;
    return api.get('/graph/overview', {
      timeout: 60000,
      ...(Object.keys(params).length ? { params } : {}),
    });
  },
};
