import { test, expect } from '@playwright/test';
import { api, login } from './helpers';
import { scenario } from './scenario';

test('real unit code creates the same pending ticket and reception confirms it', async ({ page, request }) => {
  const graph = await scenario(request);
  await login(page, graph.customer, '/app');
  await page.getByLabel('Código da unidade', { exact: true }).fill(graph.entry.code);
  await page.getByRole('button', { name: 'Consultar unidade', exact: true }).click();
  await expect(page.getByLabel('Atendimento', { exact: true })).toContainText(graph.service.name);
  await page.getByRole('button', { name: 'Gerar minha senha', exact: true }).click();
  await expect(page.getByText(/Aguardando recepção/)).toBeVisible();
  const tickets = await api(request, '/client/tickets', undefined, graph.customerToken, 'GET');
  expect(tickets.items).toHaveLength(1);
  const ticket = tickets.items[0];
  await api(request, `/operations/tickets/${ticket.id}/confirm`, { is_priority: true }, graph.ownerToken);
  await expect(page.getByText(/Na fila de espera/)).toBeVisible();
  const second = await api(request, `/units/${graph.unit.id}/access-code`, undefined, graph.ownerToken);
  expect(second.code).toBe(graph.entry.code);
  expect(second.expires_at).toBe(graph.entry.expires_at);
});
