import React, { useState } from 'react';
import { MapPin, Check, Clock3, UserRound, Star, CircleX, ArrowDown } from 'lucide-react';

export const ticketLabels = { pending: 'Aguardando recepção', waiting: 'Na fila de espera', active: 'Sua senha foi chamada', finished: 'Atendimento concluído', cancelled: 'Cancelada' };
export function localTime(value) { return value ? new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' }).format(new Date(value)) : ''; }

export default function TicketCard({ ticket: t, busy, onAction, children }) {
  const [confirmCancel, setConfirmCancel] = useState(false);
  const canCancel = ['pending', 'waiting'].includes(t.status);
  const step = ['pending', 'waiting', 'active', 'finished'].indexOf(t.status);
  return <article className={`tf-ticket-wrap ${t.status === 'cancelled' ? 'tf-ticket-cancelled' : ''}`} data-testid={`ticket-${t.id}`}>
    <div className="tf-ticket-card">
      <div className="tf-ticket-location"><span><MapPin size={15} />{t.company_name} · {t.unit_name}</span><span className="tf-ticket-status">{t.is_priority ? 'Prioritário' : 'Chegada'}</span></div>
      <div className="tf-ticket-center"><p className="tf-ticket-overline">{ticketLabels[t.status]}</p><h3>{t.ticket_number}</h3><p>{t.service_name}</p>{t.resource_name && <span className="tf-ticket-resource"><UserRound size={14} />{t.resource_name}</span>}</div>
      {step >= 0 && <ol className="tf-ticket-steps" aria-label="Etapas do atendimento">{['Check-in', 'Na fila', 'Atendimento', 'Concluído'].map((label, index) => <li key={label} className={index <= step ? 'complete' : ''} aria-current={index === step ? 'step' : undefined}><span>{index < step ? <Check size={12} /> : <i />}</span>{label}</li>)}</ol>}
      {t.status === 'waiting' && <div className="tf-ticket-stats"><div><small>POSIÇÃO NA FILA</small><strong>{t.position}º lugar</strong></div><div><small>À SUA FRENTE</small><strong>{t.people_ahead} {t.people_ahead === 1 ? 'pessoa' : 'pessoas'}</strong></div></div>}
      {t.status === 'pending' && <p className="tf-ticket-guidance">Apresente-se à recepção para confirmar sua chegada. Seu pedido ainda não entrou na ordem de chamada.</p>}
      {t.status === 'active' && <p className="tf-ticket-guidance">Dirija-se à equipe indicada para iniciar seu atendimento.</p>}
      <p className="tf-ticket-time"><Clock3 size={14} />{localTime(t.finished_at || t.cancelled_at || t.called_at || t.issued_at)}</p>
    </div>
    {children}
    {canCancel && <div className="tf-ticket-controls"><div className="tf-actions">
      {t.status === 'waiting' && <button className="tf-button tf-secondary" disabled={busy || t.postpone_request?.status === 'pending'} onClick={() => onAction(t, 'postpone')}><ArrowDown size={16} />{t.postpone_request?.status === 'pending' ? 'Adiamento aguardando recepção' : 'Pedir para ceder uma posição'}</button>}
      <button className="tf-text-button tf-danger-text" disabled={busy} onClick={() => setConfirmCancel(!confirmCancel)}><CircleX size={15} />Cancelar senha</button>
    </div>{confirmCancel && <div className="tf-inline-confirm"><p>Cancelar {t.ticket_number}? Para voltar à fila, será preciso gerar um novo pedido.</p><div className="tf-actions"><button className="tf-button tf-secondary" disabled={busy} onClick={() => setConfirmCancel(false)}>Manter senha</button><button className="tf-button tf-primary" disabled={busy} onClick={() => onAction(t, 'cancel')}>Confirmar cancelamento de {t.ticket_number}</button></div></div>}</div>}
    {t.status === 'finished' && <div className="tf-rating"><h4>Como foi seu atendimento?</h4><p className="tf-muted">{t.rating ? `Sua avaliação: ${t.rating} de 5 estrelas.` : 'Avalie de 1 a 5 estrelas.'}</p><div className="tf-stars" role="group" aria-label={`Avaliar atendimento ${t.ticket_number}`}>{[1, 2, 3, 4, 5].map((stars) => <button key={stars} aria-label={`${stars} estrelas para ${t.ticket_number}`} aria-pressed={t.rating === stars} disabled={busy} onClick={() => onAction(t, 'rating', stars)}><Star size={25} fill={stars <= t.rating ? 'currentColor' : 'none'} /></button>)}</div><small className="tf-muted">Uma avaliação por atendimento. Você pode editá-la por 24 horas após avaliar.</small></div>}
  </article>;
}
