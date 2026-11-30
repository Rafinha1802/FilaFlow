import { test, expect } from '@playwright/test';
import { api, login } from './helpers';
import { scenario } from './scenario';

test('two professionals share a service and conclusion preserves the other active ticket', async ({ page, browser, request }) => {
  const graph = await scenario(request);
  for (const name of ['Cliente um', 'Cliente dois', 'Cliente três']) await api(request, '/operations/tickets', {
    service_id: graph.service.id, customer_name: name, request_id: crypto.randomUUID(), is_priority: false }, graph.ownerToken);
  const otherContext = await browser.newContext();
  const other = await otherContext.newPage();
  await login(page, graph.professionals[0].email, '/profissional');
  await login(other, graph.professionals[1].email, '/profissional');
  await page.getByRole('button', { name: 'Chamar próximo', exact: true }).click();
  await other.getByRole('button', { name: 'Chamar próximo', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Em atendimento · 2', exact: true })).toBeVisible();
  await page.getByRole('button', { name: /^Concluir #/ }).click();
  await expect(other.getByRole('heading', { name: 'Em atendimento · 1', exact: true })).toBeVisible();
  await expect(other.getByRole('button', { name: /^Concluir #/ })).toHaveCount(1);
  const state = await api(request, `/operations/state?service_id=${graph.service.id}`, undefined, graph.ownerToken, 'GET');
  expect(state.active).toHaveLength(1);
  expect(state.waiting).toHaveLength(1);
  await otherContext.close();
});
