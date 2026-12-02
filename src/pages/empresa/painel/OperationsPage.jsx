import React, { useState } from 'react';
import { Activity, Building2, Stethoscope, Users } from 'lucide-react';
import { useV2Session } from '../../../hooks/useV2Session';
import { useV2Data } from '../../../hooks/useV2Data';
import { api, requestId } from '../../../services/v2Api';
import AuthPanel from '../../../components/compartilhados/produto/AuthPanel';
import { PageShell, Field, Notice, Empty } from '../../../components/compartilhados/produto/ui';
import UnitAccess from '../../../components/exclusivos/empresa/gestao/UnitAccess';
import Inbox from '../../../components/compartilhados/produto/Inbox';
import ForecastCard from '../../../components/compartilhados/produto/ForecastCard';
import '../../../components/compartilhados/produto/product.css';

export default function OperationsPage({ navigate, professional = false, displayOnly = false }) {
  const session = useV2Session('operator');
  return <PageShell title={professional ? 'Consultório' : 'Painel de atendimento'} subtitle="Pessoas, serviços e tempo em sintonia" user={session.user} logout={session.logout} navigate={navigate} nav={session.user ? [
    { label: 'Atendimento', path: '/empresa/dashboard', icon: Activity, active: !professional && !displayOnly },
    { label: 'Gestão', path: '/empresa/gestao', icon: Building2 },
    { label: 'Consultório', path: '/profissional', icon: Stethoscope, active: professional },
    { label: 'Telão', path: '/empresa/totem', icon: Users, active: displayOnly },
  ] : []}>{session.checking ? <p role="status">Verificando sessão…</p> : !session.user ? <AuthPanel context="operator" session={session} navigate={navigate} /> : <OperationalContent key={session.user.id + ':' + displayOnly} user={session.user} professional={professional} displayOnly={displayOnly} />}</PageShell>;
}

function OperationalContent({ user, professional, displayOnly }) {
  const catalog = useV2Data('operator', '/operations/units');
  const [selected, setSelected] = useState('');
  const service = catalog.data?.services.find((s) => s.id === selected) || catalog.data?.services[0];
  const state = useV2Data('operator', `/operations/state?service_id=${encodeURIComponent(service?.id || '')}`);
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [message, setMessage] = useState('');
  const [resource, setResource] = useState(''), [priority, setPriority] = useState({}), [byEmail, setByEmail] = useState(true);
  const resources = catalog.data?.resources.filter((r) => r.service_ids.includes(service?.id)) || [];
  const ownResource = resources.find((r) => r.account_id === user.id);
  const chosen = resources.find((r) => r.id === resource) || ownResource || resources[0];
  const data = state.data;
  const act = async (path, body) => {
    if (busy) return; setBusy(true); setError(''); setMessage('');
    try { await api(path, { context: 'operator', method: 'POST', body }); await state.reload(); setMessage('Operação confirmada pelo servidor.'); return true; }
    catch (err) { setError(err.message); return false; } finally { setBusy(false); }
  };
  const issue = async (event) => {
    event.preventDefault(); const form = event.currentTarget;
    const fields = Object.fromEntries(new FormData(form));
    const id = requestId(`manual:${user.id}:${service.id}`);
    if (await act('/operations/tickets', { service_id: service.id, request_id: id.value,
      [byEmail ? 'customer_email' : 'customer_name']: fields.customer, is_priority: fields.priority === 'on' })) { id.done(); form.reset(); }
  };
  const togglePause = async () => {
    if (!chosen || busy) return;
    setBusy(true); setError('');
    try { await api(`/operations/resources/${chosen.id}`, { context: 'operator', method: 'PATCH', body: { is_paused: !chosen.is_paused } }); await catalog.reload(); await state.reload(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <><Notice error>{catalog.error || error}</Notice><Notice>{message}</Notice>{!catalog.data ? <p role="status">Carregando unidades…</p> : !service ? <Empty title="Nenhum serviço autorizado">Solicite ao administrador a vinculação à unidade e ao serviço.</Empty> : <>
    <section className="tf-card"><Field label="Unidade e serviço"><select value={service.id} disabled={busy} onChange={(event) => { setSelected(event.target.value); setResource(''); setError(''); }}>{catalog.data.services.map((s) => <option key={s.id} value={s.id}>{catalog.data.units.find((u) => u.id === s.unit_id)?.name} · {s.name}</option>)}</select></Field><small>{state.connected ? 'Atualização ao vivo' : 'Recuperação automática das atualizações'}</small></section>
    {!displayOnly && <Inbox context="operator" />}<Notice error>{state.error}</Notice>{data && displayOnly ? <section className="tf-card tf-display"><h2>Chamadas · {service.name}</h2>{!data.active.length ? <p>Aguardando a próxima chamada.</p> : data.active.map((t) => <article key={t.id} className="tf-service-card"><strong>{t.ticket_number}</strong><p>{t.resource_name || 'Equipe de atendimento'}</p></article>)}<p className="tf-muted">Acompanhe o número da sua senha. Este painel não exibe nomes de clientes.</p></section> : data && <>
      {data.permissions.issue && !professional && <div className="tf-two-columns"><section className="tf-card"><h2>Emitir senha no balcão</h2><div className="tf-segmented"><button className={byEmail ? 'active' : ''} onClick={() => setByEmail(true)}>Cliente cadastrado</button><button className={!byEmail ? 'active' : ''} onClick={() => setByEmail(false)}>Sem conta</button></div><form className="tf-form" onSubmit={issue}><Field label={byEmail ? 'E-mail do cliente' : 'Nome do cliente'} name="customer" type={byEmail ? 'email' : 'text'} required disabled={busy} /><label><input type="checkbox" name="priority" /> Atendimento prioritário</label><button className="tf-button tf-primary" disabled={busy}>Emitir senha</button></form></section><UnitAccess key={service.unit_id} unitId={service.unit_id} /></div>}
      {data.permissions.confirm && !professional && <section className="tf-card"><h2>Pré-check-ins</h2>{!data.pending.length && <p>Nenhum pedido aguardando confirmação.</p>}{data.pending.map((t) => <article className="tf-edit-row" key={t.id}><h3>{t.ticket_number} · {t.customer_name}</h3><label><input type="checkbox" checked={!!priority[t.id]} onChange={(e) => setPriority({ ...priority, [t.id]: e.target.checked })} /> Prioritário</label><button className="tf-button tf-primary" disabled={busy} onClick={() => act(`/operations/tickets/${t.id}/confirm`, { is_priority: !!priority[t.id] })}>Confirmar {t.ticket_number}</button></article>)}</section>}
      <section className="tf-card"><h2>Em atendimento · {data.active.length}</h2>{!data.active.length && <p>Nenhum atendimento ativo.</p>}<div className="tf-form-grid">{data.active.map((t) => <article className="tf-service-card" key={t.id}><h3>{t.ticket_number} · {t.customer_name}</h3><p>{t.resource_name || 'Conciliação de recurso necessária'}</p>{data.permissions.finish && (t.resource_id === ownResource?.id || data.permissions.manage) && <button className="tf-button tf-primary" disabled={busy || t.needs_resource_reconciliation} onClick={() => act(`/operations/tickets/${t.id}/finish`)}>Concluir {t.ticket_number}</button>}</article>)}</div></section>
      <section className="tf-card"><h2>Fila de espera · {data.waiting.length}</h2>{data.permissions.call && <div className="tf-form-grid">{(!ownResource || data.permissions.manage) && <Field label="Profissional habilitado"><select value={chosen?.id || ''} onChange={(e) => setResource(e.target.value)}>{resources.map((r) => <option key={r.id} value={r.id}>{r.name}{r.is_paused ? ' · Pausado' : ''}</option>)}</select></Field>}<button className="tf-button tf-primary" disabled={busy || !chosen || chosen.is_paused} onClick={() => act('/operations/next', { service_id: service.id, resource_id: chosen?.id })}>Chamar próximo</button>{chosen && <button className="tf-button tf-secondary" disabled={busy} onClick={togglePause}>{chosen.is_paused ? 'Retomar profissional' : 'Pausar profissional'}</button>}</div>}{!data.waiting.length && <p>Fila vazia.</p>}{data.waiting.map((t) => <article key={t.id} className="tf-edit-row"><h3>{t.ticket_number} · {t.customer_name}</h3><p>{t.is_priority ? 'Prioritário' : 'Ordem de chegada'} · {t.position}º na espera</p><ForecastCard forecast={t.forecast} compact />{data.permissions.confirm && t.postpone_request?.status === 'pending' && <div className="tf-actions"><button className="tf-button tf-secondary" disabled={busy} onClick={() => act(`/operations/postponements/${t.postpone_request.id}/approve`)}>Aprovar cessão de {t.ticket_number}</button><button className="tf-button tf-secondary" disabled={busy} onClick={() => act(`/operations/postponements/${t.postpone_request.id}/deny`)}>Recusar adiamento</button></div>}</article>)}</section>
    </>}
  </>}</>;
}
