import { useCallback, useEffect, useState } from 'react';
import { describeLoadError } from '../../lib/errors';

// Loads one GET once and again on reload(). A failure is kept as an error, never turned into empty data.
export default function useLoad(fetcher) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    return fetcher()
      .then((res) => setData(res.data))
      .catch((err) => {
        console.error(err);
        setData(null);
        setError(describeLoadError(err));
      })
      .finally(() => setLoading(false));
  }, [fetcher]);

  useEffect(() => { reload(); }, [reload]);

  return { data, loading, error, reload };
}
