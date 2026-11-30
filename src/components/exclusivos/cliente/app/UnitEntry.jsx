import React, { useEffect, useRef, useState } from 'react';
import { Camera, QrCode, Plus } from 'lucide-react';
import { api, requestId } from '../../../../services/v2Api';
import { Field, Notice } from '../../../compartilhados/produto/ui';

export default function UnitEntry({ user, onCreated }) {
  const [code, setCode] = useState(() => new URLSearchParams(location.search).get('code') || sessionStorage.getItem('temfyla_pending_code') || '');
  const [entry, setEntry] = useState(null), [service, setService] = useState('');
  const [error, setError] = useState(''), [busy, setBusy] = useState(false), [scanning, setScanning] = useState(false);
  const video = useRef(null), controls = useRef(null), generation = useRef(0);
  useEffect(() => { if (code) sessionStorage.setItem('temfyla_pending_code', code); }, [code]);
  useEffect(() => {
    if (!scanning) return;
    let active = true;
    (async () => {
      try {
        const { BrowserQRCodeReader } = await import('@zxing/browser');
        const reader = new BrowserQRCodeReader();
        const control = await reader.decodeFromVideoDevice(undefined, video.current, (result) => {
          if (!result || !active) return;
          const value = result.getText();
          try { setCode(new URL(value).searchParams.get('code') || value); } catch { setCode(value); }
          setScanning(false);
        });
        if (active) controls.current = control; else control.stop();
      } catch { if (active) { setError('Não foi possível abrir a câmera. Use um endereço HTTPS e permita a câmera, ou digite o código.'); setScanning(false); } }
    })();
    return () => { active = false; controls.current?.stop(); controls.current = null; };
  }, [scanning]);
  const resolve = async (event) => {
    event.preventDefault(); if (busy) return;
    setBusy(true); setError(''); const version = ++generation.current;
    try { const next = await api('/entry/resolve', { context: 'client', method: 'POST', body: { code } }); if (version === generation.current) { setEntry(next); setService(next.services[0]?.id || ''); sessionStorage.removeItem('temfyla_pending_code'); } }
    catch (err) { setEntry(null); setError(err.message); } finally { setBusy(false); }
  };
  const issue = async (event) => {
    event.preventDefault(); if (busy || !service) return;
    setBusy(true); setError('');
    const id = requestId(`${user.id}:${service}`);
    try { await api('/client/tickets', { context: 'client', method: 'POST', body: { service_id: service, request_id: id.value } }); id.done(); await onCreated(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <section className="tf-card"><div className="tf-card-title"><QrCode /><h2>Entrar em uma unidade</h2></div><p className="tf-muted">Use o código ou QR disponibilizado pela unidade para escolher seu atendimento.</p>
    <Notice error>{error}</Notice><form className="tf-form" onSubmit={resolve}><Field label="Código da unidade"><input value={code} onChange={(event) => setCode(event.target.value)} required autoComplete="off" /></Field><div className="tf-actions"><button className="tf-button tf-primary" disabled={busy}>Consultar unidade</button><button type="button" className="tf-button tf-secondary" onClick={() => setScanning(!scanning)}><Camera size={18} />{scanning ? 'Fechar câmera' : 'Ler QR Code'}</button></div></form>
    {scanning && <video ref={video} style={{ width: '100%', maxHeight: 300, borderRadius: 16 }} muted playsInline aria-label="Leitor de QR Code" />}
    {entry && <form className="tf-form tf-divider" onSubmit={issue}><h3>{entry.unit.company_name} · {entry.unit.name}</h3><Field label="Atendimento"><select value={service} onChange={(event) => setService(event.target.value)}>{entry.services.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></Field><button className="tf-button tf-primary" disabled={busy || !service}><Plus size={18} />Gerar minha senha</button><small>A recepção confirmará sua chegada. O servidor impede pedidos duplicados.</small></form>}
  </section>;
}
