import { useCallback, useEffect, useRef, useState } from 'react';
import { describeLoadError } from '../../lib/errors';
import { integrityAPI } from './api';

// The workbench list: pages from GET /integrity/queue in the order the server sends them.
// An item leaves only when remove() is called, which the caller does after the server confirmed.
export default function useWorkbenchQueue() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [nextCursor, setNextCursor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(null);
  const [moreError, setMoreError] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const cursorRef = useRef(null);
  cursorRef.current = nextCursor;

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    setMoreError(null);
    return integrityAPI.queuePage(null)
      .then((res) => {
        const data = res.data || {};
        const rows = Array.isArray(data.items) ? data.items : [];
        setItems(rows);
        setTotal(typeof data.total === 'number' ? data.total : rows.length);
        setNextCursor(data.next_cursor || null);
        setSelectedId(rows[0]?.record_id ?? null);
      })
      .catch((err) => {
        console.error(err);
        setItems([]);
        setError(describeLoadError(err));
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { reload(); }, [reload]);

  const loadMore = useCallback(() => {
    const cursor = cursorRef.current;
    if (!cursor) return Promise.resolve();
    setLoadingMore(true);
    setMoreError(null);
    return integrityAPI.queuePage(cursor)
      .then((res) => {
        const data = res.data || {};
        const rows = Array.isArray(data.items) ? data.items : [];
        setItems((current) => {
          const seen = new Set(current.map((row) => row.record_id));
          return [...current, ...rows.filter((row) => !seen.has(row.record_id))];
        });
        if (typeof data.total === 'number') setTotal(data.total);
        setNextCursor(data.next_cursor || null);
      })
      .catch((err) => {
        console.error(err);
        setMoreError(describeLoadError(err));
      })
      .finally(() => setLoadingMore(false));
  }, []);

  const selectedIndex = Math.max(0, items.findIndex((row) => row.record_id === selectedId));
  const selected = items[selectedIndex] || null;

  const move = useCallback((step) => {
    setSelectedId((current) => {
      const at = Math.max(0, items.findIndex((row) => row.record_id === current));
      const target = items[Math.min(items.length - 1, Math.max(0, at + step))];
      return target ? target.record_id : current;
    });
  }, [items]);

  // The next item takes the place of a removed selected one.
  const remove = useCallback((recordId) => {
    setItems((current) => {
      const at = current.findIndex((row) => row.record_id === recordId);
      const rest = current.filter((row) => row.record_id !== recordId);
      setSelectedId((sel) => (sel === recordId ? (rest[Math.min(at, rest.length - 1)]?.record_id ?? null) : sel));
      return rest;
    });
    setTotal((count) => Math.max(0, count - 1));
  }, []);

  return {
    items, total, hasMore: Boolean(nextCursor), loading, loadingMore, error, moreError,
    selected, selectedId: selected?.record_id ?? null, select: setSelectedId, move, remove, loadMore, reload,
  };
}
