import { beforeEach, afterEach, test, mock } from 'node:test';
import assert from 'node:assert/strict';
import { api, endSession, signIn, tokenFor, requestId } from '../src/services/v2Api.js';

const saved = Object.fromEntries(['window', 'localStorage', 'CustomEvent'].map((key) => [key, Object.getOwnPropertyDescriptor(globalThis, key)]));
beforeEach(() => {
  const values = new Map();
  Object.defineProperty(globalThis, 'window', { configurable: true, value: new EventTarget() });
  Object.defineProperty(globalThis, 'CustomEvent', { configurable: true, value: class extends Event { constructor(type, options) { super(type); this.detail = options?.detail; } } });
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value), removeItem: (key) => values.delete(key) } });
});
afterEach(() => { mock.restoreAll(); for (const [key, descriptor] of Object.entries(saved)) { if (descriptor) Object.defineProperty(globalThis, key, descriptor); else delete globalThis[key]; } });

test('v2 keeps platform, operator and client sessions independent', async () => {
  mock.method(globalThis, 'fetch', async (_path, options) => { const { context } = JSON.parse(options.body); return Response.json({ access_token: context, user: { id: 'account', contexts: [context] } }); });
  for (const context of ['client', 'operator', 'platform']) await signIn(context, 'person@example.test', 'secret');
  endSession('operator');
  assert.equal(tokenFor('operator'), null);
  assert.equal(tokenFor('client'), 'client');
  assert.equal(tokenFor('platform'), 'platform');
});
test('v2 refuses an access token without the requested context', async () => {
  mock.method(globalThis, 'fetch', async () => Response.json({ access_token: 'wrong', user: { contexts: ['client'] } }));
  await assert.rejects(signIn('platform', 'person@example.test', 'secret'), /não tem acesso/);
  assert.equal(tokenFor('platform'), null);
});
test('late v2 login cannot restore a session after logout', async () => {
  let resolve;
  mock.method(globalThis, 'fetch', () => new Promise((done) => { resolve = done; }));
  const pending = signIn('client', 'person@example.test', 'secret');
  endSession('client');
  resolve(Response.json({ access_token: 'stale', user: { contexts: ['client'] } }));
  await assert.rejects(pending, { name: 'AbortError' });
  assert.equal(tokenFor('client'), null);
});
test('v2 authenticated response is discarded after context logout', async () => {
  localStorage.setItem('temfyla_v2_client_token', 'old');
  let resolve;
  mock.method(globalThis, 'fetch', () => new Promise((done) => { resolve = done; }));
  const pending = api('/client/tickets', { context: 'client' });
  endSession('client');
  resolve(Response.json({ items: [{ id: 'private' }] }));
  await assert.rejects(pending, { name: 'AbortError' });
});
test('v2 request identity persists until the server confirms success', () => {
  const first = requestId('ticket:service');
  assert.equal(requestId('ticket:service').value, first.value);
  first.done();
  assert.notEqual(requestId('ticket:service').value, first.value);
});
