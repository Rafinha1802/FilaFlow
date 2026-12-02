import { resetLab } from './reset-lab.js';

export default async function globalTeardown() {
  resetLab();
  console.log('E2E: dados temporários removidos; 12 contas fictícias restauradas.');
}
