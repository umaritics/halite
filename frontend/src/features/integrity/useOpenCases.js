import { useCallback, useEffect, useRef, useState } from 'react';
import { describeLoadError } from '../../lib/errors';
import { integrityAPI } from './api';

const PAGE_SIZE = 25;
const EMPTY = { items: [], total: 0, next: null, counts: null, date_range: null, rule: '' };

// Fault cases for one status filter, plus "load more". Changing the filter starts over; a failed
// load more keeps the rows already shown and reports its own error.
export default function useOpenCases() {
  const [status, setStatus] = useState('open');
  const [data, setData] = useState(EMPTY);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const generation = useRef(0);

  useEffect(() => {
    generation.current += 1;
    let cancelled = false;
    setLoading(true);
    setError(null);
    setMoreError(null);
    setLoadingMore(false);
    integrityAPI.cases({ status, limit: PAGE_SIZE, offset: 0 })
      .then(({ data: response }) => { if (!cancelled) setData(response); })
      .catch((err) => {
        console.error(err);
        if (!cancelled) { setData(EMPTY); setError(describeLoadError(err)); }
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [status, attempt]);

  const loadMore = useCallback(async () => {
    const started = generation.current;
    setLoadingMore(true);
    setMoreError(null);
    try {
      const { data: response } = await integrityAPI.cases({ status, limit: PAGE_SIZE, offset: data.next });
      if (started !== generation.current) return;
      setData((current) => ({ ...response, items: [...current.items, ...response.items] }));
    } catch (err) {
      if (started !== generation.current) return;
      setMoreError(describeLoadError(err));
    } finally {
      if (started === generation.current) setLoadingMore(false);
    }
  }, [status, data.next]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);

  return { status, setStatus, data, loading, error, reload, loadMore, loadingMore, moreError };
}
