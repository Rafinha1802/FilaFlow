import { resetLab } from './reset-lab.js';

export default async function globalSetup() {
  resetLab();
  console.log('E2E: laboratório limpo; 12 contas fictícias restauradas.');
}
