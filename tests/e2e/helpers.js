import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';

export const password = 'E2E-test-password-123';
export const uniqueEmail = (prefix) => `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2, 8)}@example.test`;
export function fixture(action, email) {
  const python = process.env.E2E_PYTHON || resolve('backend/.venv/Scripts/python.exe');
  const args = [resolve('tests/e2e/fixture.py'), action, email];
  if (action === 'platform') args.push('--password', password);
  return JSON.parse(execFileSync(python, args, { encoding: 'utf8', env: process.env }));
}
export async function login(page, email, area = '/plataforma') {
  await page.goto(area);
  await page.getByLabel('E-mail', { exact: true }).fill(email);
  await page.getByLabel('Senha', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
}
export async function token(request, email, context = 'client') {
  const response = await request.post('/api/v2/auth/login', { data: { email, password, context } });
  if (!response.ok()) throw new Error(`Login failed (${response.status()})`);
  return (await response.json()).access_token;
}
export async function api(request, path, data, accessToken, method = 'POST') {
  const response = await request.fetch(`/api/v2${path}`, { method, data, headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {} });
  if (!response.ok()) throw new Error(`${path} failed (${response.status()}): ${await response.text()}`);
  return response.status() === 204 ? null : response.json();
}
