import { test, expect } from '@playwright/test';

test('landing separates client access from operational team access', async ({ page }) => {
  await page.goto('/');
  await page.locator('.ff-header').getByRole('button', { name: 'Área do cliente', exact: true }).click();
  await expect(page).toHaveURL(/\/app$/);

  await page.goto('/');
  await page.locator('.ff-header').getByRole('button', { name: 'Acesso da equipe', exact: true }).click();
  await expect(page).toHaveURL(/\/empresa\/login$/);
});
