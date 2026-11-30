import { useCallback, useEffect, useRef, useState } from 'react';
import { api, tokenFor, endSession } from '../services/v2Api';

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
    let active = true, socket, retry, heartbeat;
    const token = tokenFor(context);
    const connect = () => {
      if (!active || !token || tokenFor(context) !== token) return;
      clearInterval(heartbeat);
      socket = new WebSocket(`${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/api/v2/ws`);
      socket.onopen = () => socket.send(JSON.stringify({ token, after: 0 }));
      socket.onmessage = (event) => {
        try { const message = JSON.parse(event.data); if (message.type !== 'pong') { setConnected(true); reload(); } } catch { /* Recover through polling. */ }
      };
      socket.onclose = (event) => {
        clearInterval(heartbeat);
        if (!active) return;
        setConnected(false);
        if (event.code === 1008 && tokenFor(context) === token) { endSession(context); return; }
        retry = setTimeout(connect, 2500);
      };
      socket.onerror = () => socket.close();
      heartbeat = setInterval(() => { if (socket?.readyState === 1) socket.send(JSON.stringify({ type: 'ping' })); }, 15000);
    };
    connect();
    return () => { active = false; request.current++; clearInterval(poll); clearInterval(heartbeat); clearTimeout(retry); socket?.close(); };
  }, [context, reload]);
  return { data, error, reload, connected };
}
