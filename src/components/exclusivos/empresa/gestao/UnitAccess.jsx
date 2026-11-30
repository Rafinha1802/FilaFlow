import React, { useState } from 'react';
import QRCode from 'qrcode';
import { api } from '../../../../services/v2Api';
import { Notice } from '../../../compartilhados/produto/ui';

export default function UnitAccess({ unitId }) {
  const [entry, setEntry] = useState(null), [image, setImage] = useState(''), [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const load = async () => {
    if (busy) return; setBusy(true); setError('');
    try { const next = await api(`/units/${unitId}/access-code`, { context: 'operator', method: 'POST' }); setEntry(next); setImage(await QRCode.toDataURL(next.qr_url, { margin: 2, width: 220 })); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <section className="tf-card"><h2>Acesso da unidade</h2><p className="tf-muted">Código e QR usam a mesma credencial por 24 horas. Consultar novamente preserva a validade.</p><Notice error>{error}</Notice><button className="tf-button tf-secondary" disabled={busy} onClick={load}>Consultar código e QR</button>{entry && <><strong style={{ letterSpacing: '.12em', overflowWrap: 'anywhere' }} data-testid="unit-code">{entry.code}</strong><img src={image} width="220" height="220" alt="QR Code para entrada nesta unidade" /><small>Válido até {new Date(entry.expires_at).toLocaleString('pt-BR')}</small></>}</section>;
}
