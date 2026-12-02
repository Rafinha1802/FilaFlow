import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../services/v2Api';
import { subscribeV2Events } from '../services/v2Events';

export function useV2Data(context, path) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [connected, setConnected] = useState(false);
  const request = useRef(0);
  const reload = useCallback(async () => {
    const version = ++request.current;
    try {
      const next = await api(path, { context });
      if (request.current === version) { setData(next); setError(''); }
      return next;
    } catch (err) { if (request.current === version && err.name !== 'AbortError') setError(err.message); }
  }, [context, path]);
  useEffect(() => {
    setData(null); reload();
    const poll = setInterval(reload, 4000);
    const unsubscribe = subscribeV2Events(context, (available) => { setConnected(available); reload(); });
    return () => { request.current++; clearInterval(poll); unsubscribe(); };
  }, [context, reload]);
  return { data, error, reload, connected };
}
