import { test, expect } from '@playwright/test';
import { mkdir } from 'node:fs/promises';
import { api, login } from './helpers';
import { scenario } from './scenario';

test('portals fit mobile, tablet and desktop viewports with keyboard access', async ({ page, request }) => {
  test.setTimeout(90000);
  const g = await scenario(request);
  await api(request, '/operations/tickets', { service_id: g.service.id, customer_email: g.customer, request_id: crypto.randomUUID() }, g.ownerToken);
  const widths = [320, 360, 390, 768, 1024, 1440];
  const check = async (label) => {
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${label} overflows at ${width}`).toBe(true);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await mkdir('docs/evidencias/update', { recursive: true });
    await page.screenshot({ path: `docs/evidencias/update/${label}-mobile.png`, fullPage: true });
  };
  await login(page, g.customer, '/app');
  await expect(page.getByText('Na fila de espera', { exact: true })).toBeVisible();
  await check('cliente');
  await page.keyboard.press('Control+Home');
  await page.keyboard.press('Tab');
  // Focus can be on a form or the skip link, but must remain a visible control.
  await expect(page.locator(':focus')).toBeVisible();
  await page.getByRole('button', { name: 'Ler QR Code', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('câmera');
  await page.getByRole('link', { name: 'Perfil', exact: true }).click();
  await check('perfil');
  await login(page, g.owner, '/empresa/gestao');
  await expect(page.getByRole('heading', { name: 'Unidades', exact: true })).toBeVisible();
  await check('gestao');
  await page.goto('/empresa/dashboard');
  await expect(page.getByRole('heading', { name: /Fila de espera/ })).toBeVisible();
  await check('recepcao');
  await page.goto('/empresa/totem');
  await expect(page.getByRole('heading', { name: /Chamadas/ })).toBeVisible();
  await check('telao');
  await page.getByRole('button', { name: 'Sair', exact: true }).click();
  await login(page, g.professionals[0].email, '/profissional');
  await expect(page.getByRole('button', { name: 'Chamar próximo', exact: true })).toBeVisible();
  await check('profissional');
  await login(page, g.platform, '/plataforma');
  await expect(page.getByRole('heading', { name: 'Provisionar empresa', exact: true })).toBeVisible();
  await check('plataforma');
});
