import React, { useState } from 'react';
import { Bell } from 'lucide-react';
import { useV2Data } from '../../../hooks/useV2Data';
import { api } from '../../../services/v2Api';
import { Notice } from './ui';

export default function Inbox({ context }) {
  const [offset, setOffset] = useState(0), [error, setError] = useState(''), [busy, setBusy] = useState(null);
  const remote = useV2Data(context, `/${context === 'client' ? 'client' : 'operations'}/notifications?limit=10&offset=${offset}`);
  const items = remote.data?.items || [];
  const markRead = async (item) => {
    setBusy(item.id); setError('');
    try { await api(`/notifications/${item.id}/read`, { context, method: 'POST' }); await remote.reload(); }
    catch (err) { setError(err.message); } finally { setBusy(null); }
  };
  return <details className="tf-card tf-inbox"><summary><Bell size={20} /><span>Avisos</span><span className="tf-badge">{remote.data?.total ?? '…'}</span></summary><Notice error>{remote.error || error}</Notice>{!remote.data ? <p role="status">Carregando avisos…</p> : !items.length ? <p className="tf-muted">Você está em dia. Os avisos aparecerão aqui e serão recuperados ao reabrir o app.</p> : <>{items.map((n) => <article key={n.id} className={`tf-inbox-item ${n.read_at ? '' : 'unread'}`}><h3>{n.title} · #{n.ticket_id}</h3><p>{n.message}</p><small className="tf-muted">{new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' }).format(new Date(n.created_at))}</small>{!n.read_at && <button className="tf-text-button" disabled={busy === n.id} onClick={() => markRead(n)}>Marcar como lido</button>}</article>)}<div className="tf-actions tf-pagination"><button className="tf-button tf-secondary" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - 10))}>Anteriores</button><button className="tf-button tf-secondary" disabled={offset + 10 >= remote.data.total} onClick={() => setOffset(offset + 10)}>Próximos avisos</button></div></>}</details>;
}
