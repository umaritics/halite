import { useCallback, useEffect, useRef, useState } from 'react';
import { graphAPI } from '../../api/client';
import { describeLoadError } from '../../lib/errors';

/** Large unscoped slice used only when staging still ignores asset_id (pre-deploy). */
export const LEGACY_FLEET_FALLBACK_LIMIT = 3000;

/**
 * Prefer aircraft-scoped overview. If the API ignores asset_id (old backend),
 * fall back to a large fleet slice so the UI can client-filter to one plane.
 */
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
  const requestGen = useRef(0);

  const fetchGraph = useCallback(async () => {
    const gen = ++requestGen.current;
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
      if (requestGen.current !== gen) return;

      const scopedOk = !assetId || graphData?.meta?.view === 'asset';
      if (scopedOk) {
        setData({
          nodes: graphData?.nodes ?? [],
          edges: graphData?.edges ?? [],
          meta: graphData?.meta ?? {},
        });
        return;
      }

      // Old staging ignored asset_id and returned a random LIMIT slice — too few
      // records per aircraft after client filtering. Pull a large fleet page instead.
      const { data: fleetData } = await graphAPI.overview({
        limit: LEGACY_FLEET_FALLBACK_LIMIT,
        include,
      });
      if (requestGen.current !== gen) return;
      setData({
        nodes: fleetData?.nodes ?? [],
        edges: fleetData?.edges ?? [],
        meta: {
          ...(fleetData?.meta ?? {}),
          view: 'fleet-fallback',
          asset_id: assetId,
          truncated: (fleetData?.nodes?.length ?? 0) >= LEGACY_FLEET_FALLBACK_LIMIT,
        },
      });
    } catch (err) {
      if (requestGen.current !== gen) return;
      console.error(err);
      setError(describeLoadError(err).message);
    } finally {
      if (requestGen.current === gen) setLoading(false);
    }
  }, [limit, include, assetId, view, enabled]);

  useEffect(() => {
    fetchGraph();
  }, [fetchGraph]);

  return { data, loading, error, refetch: fetchGraph };
}
