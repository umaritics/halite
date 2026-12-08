import { useCallback, useEffect, useRef, useState } from 'react';
import { maintenanceAPI } from '../../api/client';
import { describeLoadError } from '../../lib/errors';

const PAGE_SIZE = 50;
const EMPTY = { items: [], total: 0, next: null, summary: {} };

function buildParams(assetId, changed, offset) {
  const params = { limit: PAGE_SIZE, offset };
  if (assetId) params.asset_id = assetId;
  if (changed) params.component_changed = changed === 'yes';
  return params;
}

export default function useCorrections(enabled = true) {
  const [assets, setAssets] = useState([]);
  const [assetId, setAssetId] = useState('');
  const [changed, setChanged] = useState('');
  const [data, setData] = useState(EMPTY);
  const [loading, setLoading] = useState(Boolean(enabled));
  const [error, setError] = useState(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const generation = useRef(0);

  useEffect(() => {
    if (!enabled) return undefined;
    let cancelled = false;
    Promise.resolve(maintenanceAPI.assets?.({ limit: 200, sort: 'tail' }))
      .then((res) => {
        const data = res?.data;
        if (!cancelled && data !== undefined) setAssets(Array.isArray(data) ? data : (data?.items ?? []));
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [enabled]);

  useEffect(() => {
    if (!enabled) return undefined;
    generation.current += 1;
    let cancelled = false;
    setLoading(true);
    setError(null);
    setMoreError(null);
    setLoadingMore(false);
    Promise.resolve(maintenanceAPI.corrections?.(buildParams(assetId, changed, 0)))
      .then((res) => { if (!cancelled && res?.data) setData(res.data); })
      .catch((err) => { if (!cancelled) setError(describeLoadError(err)); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [assetId, changed, attempt, enabled]);

  const loadMore = useCallback(async () => {
    const started = generation.current;
    setLoadingMore(true);
    setMoreError(null);
    try {
      const { data: response } = await maintenanceAPI.corrections(
        buildParams(assetId, changed, data.next)
      );
      if (started !== generation.current) return;
      setData((current) => ({ ...response, items: [...current.items, ...response.items] }));
    } catch (err) {
      if (started !== generation.current) return;
      setMoreError(describeLoadError(err));
    } finally {
      if (started === generation.current) setLoadingMore(false);
    }
  }, [assetId, changed, data.next]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);

  return {
    assets,
    assetId,
    setAssetId,
    changed,
    setChanged,
    data,
    loading,
    error,
    reload,
    loadMore,
    loadingMore,
    moreError,
  };
}
