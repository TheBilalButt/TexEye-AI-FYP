import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from '@texeye/shared';

/** Loads data with loading / error state and a reload function. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const seq = useRef(0);
  const reload = useCallback(() => {
    const n = ++seq.current;
    setLoading(true); setError(null);
    fn().then((d) => { if (n === seq.current) setData(d); })
      .catch((e) => { if (n === seq.current) setError(e instanceof ApiError ? e.message : 'Could not load data.'); })
      .finally(() => { if (n === seq.current) setLoading(false); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => { reload(); }, [reload]);
  return { data, error, loading, reload, setData };
}
