import { test } from 'node:test';
import assert from 'node:assert/strict';
import { subscribeV2Events } from '../src/services/v2Events.js';

test('views share a context socket and batch a replay burst before reloading', async () => {
  const descriptors = Object.fromEntries(['location', 'localStorage', 'WebSocket'].map((key) => [key, Object.getOwnPropertyDescriptor(globalThis, key)]));
  const sockets = [];
  let first = 0, second = 0;
  try {
    Object.defineProperty(globalThis, 'location', { configurable: true, value: { protocol: 'https:', host: 'example.test' } });
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: { getItem: () => 'test-session-only' } });
    Object.defineProperty(globalThis, 'WebSocket', { configurable: true, value: class { constructor(url) { this.url = url; sockets.push(this); } close() { this.closed = true; } send(value) { this.sent = JSON.parse(value); } } });
    const off1 = subscribeV2Events('client', () => first++);
    const off2 = subscribeV2Events('client', () => second++);
    assert.equal(sockets.length, 1);
    assert.equal(sockets[0].url, 'wss://example.test/api/v2/ws');
    sockets[0].onopen();
    assert.equal(sockets[0].sent.token, 'test-session-only');
    for (let id = 1; id <= 100; id++) sockets[0].onmessage({ data: JSON.stringify({ type: 'TICKET_UPDATED', id }) });
    await new Promise((done) => setTimeout(done, 130));
    assert.equal(first, 2);
    assert.equal(second, 2);
    off1(); assert.equal(sockets[0].closed, undefined);
    off2(); assert.equal(sockets[0].closed, true);
  } finally {
    for (const [key, descriptor] of Object.entries(descriptors)) { if (descriptor) Object.defineProperty(globalThis, key, descriptor); else delete globalThis[key]; }
  }
});
