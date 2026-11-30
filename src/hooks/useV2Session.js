import { useCallback, useEffect, useState } from 'react';
import { currentUser, endSession, SESSION_EVENT, signIn } from '../services/v2Api.js';

export function useV2Session(context) {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setChecking(true);
    currentUser(context, controller.signal).then((next) => { if (!controller.signal.aborted) setUser(next); })
      .catch((err) => { if (!controller.signal.aborted) { setUser(null); setError(err.message); } })
      .finally(() => { if (!controller.signal.aborted) setChecking(false); });
    return () => controller.abort();
  }, [context, version]);
  useEffect(() => {
    const changed = (event) => {
      if (event.type === 'storage' || event.detail === context) { setUser(null); setVersion((value) => value + 1); }
    };
    window.addEventListener(SESSION_EVENT, changed);
    window.addEventListener('storage', changed);
    return () => { window.removeEventListener(SESSION_EVENT, changed); window.removeEventListener('storage', changed); };
  }, [context]);
  const login = useCallback(async (email, password, signal) => {
    const next = await signIn(context, email, password, signal);
    if (!signal?.aborted) { setUser(next); setError(''); }
    return next;
  }, [context]);
  return { user, checking, error, login, logout: () => endSession(context), reload: () => setVersion((value) => value + 1) };
}
