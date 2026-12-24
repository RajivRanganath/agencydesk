import { useCallback, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';

/** The open task lives in the address (?task=...), so refresh, back and shared links work. */
export default function useOpenTask() {
  const [params, setParams] = useSearchParams();
  const change = useCallback((changes, options) => setParams((old) => {
    const next = new URLSearchParams(old);
    Object.entries(changes).forEach(([key, value]) => (value ? next.set(key, value) : next.delete(key)));
    return next;
  }, options), [setParams]);

  const id = params.get('task');
  const close = useCallback(() => change({ task: null, ask: null }), [change]);

  useEffect(() => {
    if (!id) return undefined;
    const onKeyDown = (e) => { if (e.key === 'Escape' && !e.defaultPrevented) close(); };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [id, close]);

  return {
    id,
    params,
    change,
    close,
    asking: params.get('ask'),
    open: (task) => change({ task, ask: null }, { replace: !!id }),
    ask: (file, task = id) => change({ task, ask: file }, { replace: true }),
  };
}
