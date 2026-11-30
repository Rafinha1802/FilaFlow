import React from 'react';
import { useV2Data } from '../../../../hooks/useV2Data';
import UnitEntry from './UnitEntry';
import { Empty, Notice } from '../../../compartilhados/produto/ui';

const labels = { pending: 'Aguardando recepção', waiting: 'Na fila de espera', active: 'Sua senha foi chamada', finished: 'Atendimento concluído', cancelled: 'Cancelada' };
export default function ClientJourney({ user, mode }) {
  const remote = useV2Data('client', `/client/tickets?status=${mode === 'historico' ? 'history' : 'active'}`);
  return <><Notice error>{remote.error}</Notice>{!mode && <UnitEntry user={user} onCreated={remote.reload} />}<section className="tf-card"><h2>{mode === 'historico' ? 'Histórico de atendimentos' : 'Minhas senhas'}</h2>{!remote.data ? <p role="status">Carregando suas senhas…</p> : !remote.data.items.length ? <Empty title="Nenhuma senha por aqui">Entre em uma unidade para começar.</Empty> : remote.data.items.map((ticket) => <article className="tf-edit-row" key={ticket.id} data-testid={`ticket-${ticket.id}`}><h3>{ticket.ticket_number} · {labels[ticket.status]}</h3><p>{ticket.company_name} · {ticket.unit_name}</p><p>{ticket.service_name}</p>{ticket.people_ahead !== null && <p>{ticket.people_ahead} pessoas à frente</p>}</article>)}</section></>;
}
