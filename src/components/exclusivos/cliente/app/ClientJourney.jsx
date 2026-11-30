import React, { useState } from 'react';
import { Ticket, History, ArrowLeft, ArrowRight } from 'lucide-react';
import { useV2Data } from '../../../../hooks/useV2Data';
import { api } from '../../../../services/v2Api';
import UnitEntry from './UnitEntry';
import TicketCard from './TicketCard';
import ForecastCard from '../../../compartilhados/produto/ForecastCard';
import Inbox from '../../../compartilhados/produto/Inbox';
import { Empty, Notice } from '../../../compartilhados/produto/ui';

export default function ClientJourney({ user, mode }) {
  const history = mode === 'historico';
  const [offset, setOffset] = useState(0), [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [message, setMessage] = useState('');
  const remote = useV2Data('client', `/client/tickets?status=${history ? 'history' : 'active'}&limit=10&offset=${offset}`);
  const forecasts = useV2Data('client', '/client/forecasts');
  const items = remote.data?.items || [];
  const current = items.find((t) => t.id === selected) || items[0];
  const action = async (ticket, kind, stars) => {
    if (busy) return;
    setBusy(true); setError(''); setMessage('');
    try {
      await api(`/client/tickets/${ticket.id}/${kind}`, { context: 'client', method: kind === 'rating' ? 'PUT' : 'POST', ...(stars ? { body: { stars } } : {}) });
      await remote.reload();
      setMessage(kind === 'postpone' ? 'Solicitação enviada. Sua posição só muda após aprovação da recepção.' : kind === 'rating' ? 'Avaliação registrada. Obrigado por compartilhar sua experiência.' : 'Senha cancelada. Você pode consultá-la no histórico.');
    } catch (err) { setError(err.message); await remote.reload(); } finally { setBusy(false); }
  };
  return <>
    <Notice error>{remote.error || error}</Notice><Notice>{message}</Notice>
    {!history && <Inbox context="client" />}
    {!history && !!forecasts.data?.conflicts.length && <div className="tf-conflict" role="status"><h3>Possível conflito de horários</h3><p>As previsões de suas senhas podem se sobrepor. Você pode cancelar uma senha ou pedir à recepção para ceder uma posição, preservando sua prioridade.</p>{forecasts.data.conflicts.map((c) => <p key={c.ticket_ids.join('-')}>Senhas {c.ticket_ids.map((id) => `#${id}`).join(' e ')}</p>)}</div>}
    {!mode && <UnitEntry user={user} onCreated={remote.reload} />}
    <section className="tf-stack" aria-label={history ? 'Histórico de atendimentos' : 'Minhas senhas'}>
      <div className="tf-page-heading"><h2 className="tf-card-title">{history ? <History size={22} /> : <Ticket size={22} />}{history ? 'Histórico de atendimentos' : 'Minhas senhas'}</h2><span className="tf-badge">{remote.data?.total ?? '…'} {history ? 'registros' : 'em andamento'}</span></div>
      <small className="tf-muted" role="status">{remote.connected ? 'Conectado · atualizações ao vivo' : 'Atualização automática · recuperando conexão quando necessário'}</small>
      {!remote.data ? <p role="status">Carregando suas senhas…</p> : !items.length ? <Empty title={history ? 'Seu histórico começa por aqui' : 'Nenhuma senha por aqui'}>{history ? 'Os atendimentos concluídos e cancelados aparecerão nesta área.' : 'Entre em uma unidade para começar.'}</Empty> : <>
        {!history && <div className="tf-ticket-tabs" aria-label="Selecionar senha">{items.map((t) => <button key={t.id} className={current.id === t.id ? 'active' : ''} aria-pressed={current.id === t.id} onClick={() => setSelected(t.id)}>{t.ticket_number}<span>{t.unit_name}</span></button>)}</div>}
        {(history ? items : [current]).map((ticket) => <TicketCard key={ticket.id} ticket={ticket} busy={busy} onAction={action}>{['waiting', 'active'].includes(ticket.status) && <ForecastCard forecast={forecasts.data?.forecasts.find((f) => f.ticket_id === ticket.id) || ticket.forecast} />}</TicketCard>)}
        <div className="tf-actions tf-pagination"><button className="tf-button tf-secondary" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - 10))}><ArrowLeft size={16} />Anterior</button><span>{offset + 1}–{offset + items.length} de {remote.data.total}</span><button className="tf-button tf-secondary" disabled={offset + 10 >= remote.data.total} onClick={() => setOffset(offset + 10)}>Próxima<ArrowRight size={16} /></button></div>
      </>}
    </section>
  </>;
}
