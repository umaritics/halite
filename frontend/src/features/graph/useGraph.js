import { useCallback, useEffect, useState } from 'react';
import { graphAPI } from '../../api/client';
import { describeLoadError } from '../../lib/errors';

/** Cluster hubs or one aircraft subgraph. Pass ``enabled: false`` to skip fetching. */
export function useGraph({
  assetId = null,
  include,
  view = 'cluster',
  limit = 200,
  enabled = true,
} = {}) {
  const [data, setData] = useState({ nodes: [], edges: [], meta: {} });
  const [loading, setLoading] = useState(Boolean(enabled));
  const [error, setError] = useState(null);

  const fetchGraph = useCallback(async () => {
    if (!enabled) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const { data: graphData } = await graphAPI.overview({
        limit,
        include,
        assetId: assetId || undefined,
        view: assetId ? undefined : view,
      });
      setData({
        nodes: graphData?.nodes ?? [],
        edges: graphData?.edges ?? [],
        meta: graphData?.meta ?? {},
      });
    } catch (err) {
      console.error(err);
      setError(describeLoadError(err).message);
    } finally {
      setLoading(false);
    }
  }, [limit, include, assetId, view, enabled]);

  useEffect(() => {
    fetchGraph();
  }, [fetchGraph]);

  return { data, loading, error, refetch: fetchGraph };
}
