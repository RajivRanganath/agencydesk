import { useCallback, useEffect, useState } from 'react';
import api from './api';

/** Load a path. Returns { data, error, reload }. While loading, data and error are both undefined. */
export default function useApi(path) {
  const [result, setResult] = useState({});
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!path) return undefined;
    let current = true;
    api.get(path)
      .then((res) => current && setResult({ path, data: res.data }))
      .catch((error) => current && setResult({ path, error }));
    return () => { current = false; };
  }, [path, attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);
  // Ignore an answer that belongs to the previous path
  const { data, error } = result.path === path ? result : {};
  return { data, error, reload };
}
