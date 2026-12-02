import { useEffect, useState } from 'react';
import { maintenanceAPI } from '../../api/client';
import { integrityAPI } from './api';

const POLL_INTERVAL_MS = 30000;
export const REVIEW_CHANGED_EVENT = 'halite:review-changed';

// Number of records awaiting review. Uses the lightweight /review-queue/count endpoint
// when unmocked (avoiding full-node downloads every 30s) and skips hidden-tab polls.
export default function useReviewBadge() {
  const [count, setCount] = useState(0);

  useEffect(() => {
    let cancelled = false;

    const load = () => {
      const req =
        maintenanceAPI.reviewQueue === integrityAPI.reviewQueue
          ? integrityAPI.reviewQueueCount().then(({ data }) => Number(data?.count ?? 0))
          : maintenanceAPI
              .reviewQueue()
              .then(({ data }) => (Array.isArray(data) ? data.length : 0));

      return req
        .then((next) => {
          if (!cancelled) setCount(Number.isFinite(next) ? next : 0);
        })
        .catch(() => {
          if (!cancelled) setCount(0);
        });
    };

    load();
    const interval = setInterval(() => {
      if (typeof document === 'undefined' || document.visibilityState !== 'hidden') {
        load();
      }
    }, POLL_INTERVAL_MS);
    window.addEventListener(REVIEW_CHANGED_EVENT, load);

    return () => {
      cancelled = true;
      clearInterval(interval);
      window.removeEventListener(REVIEW_CHANGED_EVENT, load);
    };
  }, []);

  return count;
}
