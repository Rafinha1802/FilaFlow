import { test, expect } from '@playwright/test';
import { api } from './helpers';
import { scenario } from './scenario';

test('Windows mutation reaches a Linux WebSocket worker through the durable outbox', async ({ page, request }) => {
  test.skip(process.env.E2E_LINUX !== '1', 'Start the Linux profile and set E2E_LINUX=1.');
  const g = await scenario(request);
  const ticket = await api(request, '/operations/tickets', { service_id: g.service.id, customer_email: g.customer, request_id: crypto.randomUUID() }, g.ownerToken);
  await page.goto('/app');
  await page.evaluate(async (token) => {
    window.runtimeEvents = [];
    window.runtimeSocket = new WebSocket('ws://127.0.0.1:8002/api/v2/ws');
    await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => reject(new Error('Linux READY timed out')), 10000);
      window.runtimeSocket.onopen = () => window.runtimeSocket.send(JSON.stringify({ token, after: 0 }));
      window.runtimeSocket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        window.runtimeEvents.push(data);
        if (data.type === 'READY') { clearTimeout(timeout); resolve(); }
      };
      window.runtimeSocket.onerror = () => reject(new Error('Linux WebSocket failed'));
    });
  }, g.customerToken);
  const start = Date.now();
  await api(request, `/client/tickets/${ticket.id}/cancel`, undefined, g.customerToken);
  await expect.poll(() => page.evaluate((id) => window.runtimeEvents.some((e) => e.type === 'TICKET_CANCELLED' && e.ticket_id === id), ticket.id)).toBe(true);
  const elapsed = Date.now() - start;
  await test.info().attach('cross-process-latency.json', { body: JSON.stringify({ milliseconds: elapsed, source: 'Windows HTTP', destination: 'Linux WebSocket', laboratory: true }), contentType: 'application/json' });
  await page.evaluate(() => window.runtimeSocket.close());
});
