import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';

export function resetLab() {
  const backendDir = resolve(process.env.E2E_BACKEND_DIR || 'backend');
  const fixture = resolve('tests/e2e/fixture.py');
  const candidates = process.platform === 'win32'
    ? [resolve(backendDir, '.venv/Scripts/python.exe'), resolve('backend/.venv/Scripts/python.exe')]
    : [resolve(backendDir, '.venv/bin/python'), resolve('backend/.venv/bin/python')];
  const python = process.env.E2E_PYTHON || candidates.find(existsSync) || 'python';
  let result;
  try {
    result = execFileSync(python, [fixture, 'reset'], {
      encoding: 'utf8',
      env: { ...process.env, E2E_BACKEND_DIR: backendDir },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
  } catch {
    throw new Error('Falha ao limpar o laboratório E2E. Confira o banco isolado, o arquivo .env.update e E2E_BACKEND_DIR.');
  }
  const state = JSON.parse(result);
  if (state.reset !== true || state.persistent_demo_accounts !== 12) {
    throw new Error('O reset do laboratório não confirmou a massa fixa de 12 contas.');
  }
}
