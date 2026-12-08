import { useCallback, useEffect, useRef, useState } from 'react';
import { describeLoadError } from '../../lib/errors';
import { integrityAPI } from './api';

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
  const generation = useRef(0);
  cursorRef.current = nextCursor;

  const reload = useCallback(() => {
    const gen = ++generation.current;
    setLoading(true);
    setError(null);
    setMoreError(null);
    return integrityAPI.queuePage(null)
      .then((res) => {
        if (generation.current !== gen) return;
        const data = res.data || {};
        const rows = Array.isArray(data.items) ? data.items : [];
        setItems(rows);
        setTotal(typeof data.total === 'number' ? data.total : rows.length);
        setNextCursor(data.next_cursor || null);
        setSelectedId(rows[0]?.record_id ?? null);
      })
      .catch((err) => {
        if (generation.current !== gen) return;
        console.error(err);
        setItems([]);
        setError(describeLoadError(err));
      })
      .finally(() => {
        if (generation.current === gen) setLoading(false);
      });
  }, []);

  useEffect(() => {
    reload();
    return () => {
      generation.current += 1;
    };
  }, [reload]);

  const loadMore = useCallback(() => {
    const cursor = cursorRef.current;
    const gen = generation.current;
    if (!cursor || loadingMore) return Promise.resolve();
    setLoadingMore(true);
    setMoreError(null);
    return integrityAPI.queuePage(cursor)
      .then((res) => {
        if (generation.current !== gen) return;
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
        if (generation.current !== gen) return;
        console.error(err);
        setMoreError(describeLoadError(err));
      })
      .finally(() => {
        if (generation.current === gen) setLoadingMore(false);
      });
  }, [loadingMore]);

  const selectedIndex = Math.max(0, items.findIndex((row) => row.record_id === selectedId));
  const selected = items[selectedIndex] || null;

  const move = useCallback((step) => {
    setSelectedId((current) => {
      const at = Math.max(0, items.findIndex((row) => row.record_id === current));
      const target = items[Math.min(items.length - 1, Math.max(0, at + step))];
      return target ? target.record_id : current;
    });
  }, [items]);

  const remove = useCallback((recordId) => {
    const at = items.findIndex((row) => row.record_id === recordId);
    const rest = items.filter((row) => row.record_id !== recordId);
    const nextTarget = rest[Math.min(at, rest.length - 1)]?.record_id ?? null;
    setItems(rest);
    setSelectedId((sel) => (sel === recordId ? nextTarget : sel));
    setTotal((count) => Math.max(0, count - 1));
  }, [items]);

  return {
    items, total, hasMore: Boolean(nextCursor), loading, loadingMore, error, moreError,
    selected, selectedId: selected?.record_id ?? null, select: setSelectedId, move, remove, loadMore, reload,
  };
}
