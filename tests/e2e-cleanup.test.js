import assert from 'node:assert/strict';
import { test } from 'node:test';
import { resolve } from 'node:path';
import { resetLab } from './e2e/reset-lab.js';

test('E2E cleanup fails closed if its Python runner is unavailable', () => {
  const previous = process.env.E2E_PYTHON;
  process.env.E2E_PYTHON = resolve('missing-e2e-python.exe');
  try {
    assert.throws(resetLab, /Falha ao limpar o laboratório E2E/);
  } finally {
    if (previous === undefined) delete process.env.E2E_PYTHON;
    else process.env.E2E_PYTHON = previous;
  }
});
