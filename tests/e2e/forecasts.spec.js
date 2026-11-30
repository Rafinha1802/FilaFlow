import { test, expect } from '@playwright/test';
import { api, fixture, login, password, uniqueEmail } from './helpers';
import { scenario } from './scenario';

test('real forecasts and persistent conflict warnings cover tickets in two units', async ({ page, request }) => {
  const g = await scenario(request);
  const unit = await api(request, `/companies/${g.company.id}/units`, { name: 'Segunda unidade', timezone: 'America/Sao_Paulo' }, g.ownerToken);
  const service = await api(request, `/units/${unit.id}/services`, { name: 'Outro atendimento', default_duration_minutes: 20 }, g.ownerToken);
  const professional = uniqueEmail('conflict-professional');
  await api(request, `/units/${unit.id}/members`, { name: 'Profissional de outra unidade', email: professional, role: 'professional', service_ids: [service.id] }, g.ownerToken);
  await api(request, '/auth/invitations/accept', { token: fixture('mail', professional).token, password });
  const first = await api(request, '/operations/tickets', { service_id: g.service.id, customer_email: g.customer, request_id: crypto.randomUUID() }, g.ownerToken);
  const second = await api(request, '/operations/tickets', { service_id: service.id, customer_email: g.customer, request_id: crypto.randomUUID() }, g.ownerToken);
  await login(page, g.customer, '/app/senhas');
  await expect(page.getByRole('heading', { name: 'Possível conflito de horários', exact: true })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Previsão de chamada', exact: true })).toContainText('Duração configurada pela unidade');
  await page.getByRole('button', { name: new RegExp(`${first.ticket_number}.*Unidade de teste`) }).click();
  await expect(page.getByTestId(`ticket-${first.id}`)).toBeVisible();
  await page.getByText('Avisos', { exact: true }).click();
  await expect(page.getByRole('heading', { name: `Possível conflito de previsões · ${second.ticket_number}`, exact: true })).toBeVisible();
  await page.reload();
  await page.getByText('Avisos', { exact: true }).click();
  await expect(page.getByRole('heading', { name: `Possível conflito de previsões · ${first.ticket_number}`, exact: true })).toBeVisible();
});
