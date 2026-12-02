import { test, expect } from '@playwright/test';
import { fixture, uniqueEmail, password, api, login } from './helpers';

test('client registers, verifies delivered email, signs in and restores a real profile', async ({ page }) => {
  const email = uniqueEmail('signup');
  await page.goto('/');
  await page.getByRole('button', { name: 'Área do cliente', exact: true }).first().click();
  await page.getByRole('button', { name: 'Criar minha conta' }).click();
  await page.getByLabel('Nome completo', { exact: true }).fill('Ana Cliente E2E');
  await page.getByLabel('E-mail', { exact: true }).fill(email);
  await page.getByLabel('Senha', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Criar conta', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('e-mail');
  const verification = fixture('mail', email).token;
  await page.goto(`/app/verificar?token=${encodeURIComponent(verification)}`);
  await page.getByRole('button', { name: 'Confirmar e-mail', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('confirmado');
  await login(page, email, '/app');
  await expect(page.getByRole('heading', { name: 'Olá, Ana' })).toBeVisible();
  await page.getByRole('link', { name: 'Perfil', exact: true }).click();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Sair', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Entrar', exact: true })).toBeVisible();
});

test('new operator accepts one-use invitation without a public company signup', async ({ page, request }) => {
  const platform = uniqueEmail('invite-platform'); fixture('platform', platform);
  const owner = uniqueEmail('invite-owner');
  const platformToken = await api(request, '/auth/login', { email: platform, password, context: 'platform' });
  await api(request, '/platform/companies', { name: 'Empresa Convite E2E', owner_name: 'Nova Responsável', owner_email: owner }, platformToken.access_token);
  const invitation = fixture('mail', owner).token;
  await page.goto(`/app/convite?token=${encodeURIComponent(invitation)}`);
  await page.getByLabel('Crie sua senha').fill(password);
  await page.getByRole('button', { name: 'Aceitar convite', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Convite aceito');
  await page.getByRole('button', { name: 'Acessar empresa', exact: true }).click();
  await page.getByLabel('E-mail', { exact: true }).fill(owner);
  await page.getByLabel('Senha', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Unidades', exact: true })).toBeVisible();
  await page.goto(`/app/convite?token=${encodeURIComponent(invitation)}`);
  await page.getByLabel('Crie sua senha').fill(password);
  await page.getByRole('button', { name: 'Aceitar convite', exact: true }).click();
  await expect(page.getByRole('alert')).toBeVisible();
});
