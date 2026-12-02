import { api, fixture, uniqueEmail, password, token } from './helpers';

export async function scenario(request) {
  const platform = uniqueEmail('graph-platform'); fixture('platform', platform);
  const platformToken = await token(request, platform, 'platform');
  const owner = uniqueEmail('graph-owner');
  const company = await api(request, '/platform/companies', { name: 'Empresa de teste', owner_name: 'Gestor de teste', owner_email: owner }, platformToken);
  await api(request, '/auth/invitations/accept', { token: fixture('mail', owner).token, password });
  const ownerToken = await token(request, owner, 'operator');
  const unit = await api(request, `/companies/${company.id}/units`, { name: 'Unidade de teste', timezone: 'America/Sao_Paulo' }, ownerToken);
  const service = await api(request, `/units/${unit.id}/services`, { name: 'Atendimento especializado', default_duration_minutes: 15 }, ownerToken);
  const professionals = [];
  for (let i = 0; i < 2; i++) {
    const email = uniqueEmail(`professional-${i}`);
    await api(request, `/units/${unit.id}/members`, { name: `Profissional ${i + 1}`, email, role: 'professional', service_ids: [service.id] }, ownerToken);
    await api(request, '/auth/invitations/accept', { token: fixture('mail', email).token, password });
    professionals.push({ email, token: await token(request, email, 'operator') });
  }
  const customer = uniqueEmail('graph-client');
  await api(request, '/auth/register', { name: 'Cliente da jornada', email: customer, password });
  await api(request, '/auth/verify', { token: fixture('mail', customer).token });
  const customerToken = await token(request, customer, 'client');
  const entry = await api(request, `/units/${unit.id}/access-code`, undefined, ownerToken);
  return { platform, owner, ownerToken, company, unit, service, professionals, customer, customerToken, entry };
}
