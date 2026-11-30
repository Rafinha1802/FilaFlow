import { tokenFor, endSession } from './v2Api.js';

const streams = new Map();

// One authorized transport per context. Views still reconcile with official HTTP state.
export function subscribeV2Events(context, listener) {
  const token = tokenFor(context);
  if (!token) return () => {};
  let stream = streams.get(context);
  if (stream && stream.token !== token) { stream.stop(); streams.delete(context); stream = null; }
  if (!stream) {
    stream = { token, listeners: new Set(), cursor: 0, connected: false, closed: false };
    let socket, retry, heartbeat, batch;
    const notify = () => {
      clearTimeout(batch);
      batch = setTimeout(() => stream.listeners.forEach((fn) => fn(stream.connected)), 100);
    };
    const connect = () => {
      if (stream.closed || tokenFor(context) !== token) return;
      try { socket = new WebSocket(`${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/api/v2/ws`); }
      catch { retry = setTimeout(connect, 2500); return; }
      socket.onopen = () => socket.send(JSON.stringify({ token, after: stream.cursor }));
      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          if (message.type === 'pong') return;
          stream.cursor = Math.max(stream.cursor, Number(message.id) || 0);
          stream.connected = true; notify();
        } catch { /* A periodic HTTP read remains available. */ }
      };
      socket.onclose = (event) => {
        clearInterval(heartbeat); stream.connected = false;
        if (stream.closed) return;
        notify();
        if (event.code === 1008 && tokenFor(context) === token) { endSession(context); return; }
        retry = setTimeout(connect, 2500);
      };
      socket.onerror = () => socket.close();
      clearInterval(heartbeat);
      heartbeat = setInterval(() => { if (socket?.readyState === 1) socket.send(JSON.stringify({ type: 'ping' })); }, 15000);
    };
    stream.stop = () => { stream.closed = true; clearTimeout(retry); clearTimeout(batch); clearInterval(heartbeat); socket?.close(); };
    streams.set(context, stream); connect();
  }
  stream.listeners.add(listener);
  listener(stream.connected);
  return () => {
    stream.listeners.delete(listener);
    if (!stream.listeners.size) { stream.stop(); if (streams.get(context) === stream) streams.delete(context); }
  };
}
