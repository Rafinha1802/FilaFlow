import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, LockKeyhole, Mail } from 'lucide-react';
import { Field, Notice } from './ui';

const labels = { client: 'Área do cliente', operator: 'Empresa e atendimento', platform: 'Administração da plataforma' };
export default function AuthPanel({ context, session, navigate }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const request = useRef(null);
  useEffect(() => () => request.current?.abort(), []);
  const submit = async (event) => {
    event.preventDefault(); if (request.current) return;
    const controller = new AbortController(); request.current = controller;
    setBusy(true); setError('');
    try { await session.login(email, password, controller.signal); }
    catch (err) { if (!controller.signal.aborted) setError(err.message); }
    finally { if (!controller.signal.aborted) setBusy(false); request.current = null; }
  };
  return <section className="tf-auth-card"><div className="tf-icon-circle"><LockKeyhole size={26} /></div><h2>Boas-vindas</h2><p>Entre na sua conta para acessar {labels[context].toLowerCase()}.</p>
    <Notice error>{error || session.error}</Notice><form onSubmit={submit} className="tf-form">
      <Field label="E-mail" type="email" autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} required disabled={busy} />
      <Field label="Senha" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required disabled={busy} />
      <button className="tf-button tf-primary" disabled={busy}>{busy ? 'Entrando…' : 'Entrar'}<ArrowRight size={18} aria-hidden="true" /></button>
    </form><button className="tf-text-button" onClick={() => navigate('/app/recuperar')}>Esqueci minha senha</button>
    {context === 'client' && <button className="tf-button tf-secondary" onClick={() => navigate('/app/cadastro')}><Mail size={18} aria-hidden="true" />Criar minha conta</button>}
    {context === 'operator' && <p className="tf-muted">O acesso da equipe é enviado por convite do administrador da empresa.</p>}
    {context === 'platform' && <p className="tf-muted">Acesso reservado aos responsáveis pela plataforma.</p>}
  </section>;
}
