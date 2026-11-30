import React, { useState } from 'react';
import { CheckCircle2, MailCheck, UserPlus } from 'lucide-react';
import { api, endSession } from '../../../../services/v2Api';
import { useV2Session } from '../../../../hooks/useV2Session';
import AuthPanel from '../../../compartilhados/produto/AuthPanel';
import { Field, Notice } from '../../../compartilhados/produto/ui';

const titles = { cadastro: 'Crie sua conta', verificar: 'Confirme seu e-mail', recuperar: 'Recuperar acesso', redefinir: 'Defina uma nova senha' };
export default function AccountFlow({ mode, navigate }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  if (mode === 'convite') return <Invitation navigate={navigate} />;
  const token = new URLSearchParams(window.location.search).get('token') || '';
  const submit = async (event) => {
    event.preventDefault(); if (busy) return;
    const form = Object.fromEntries(new FormData(event.currentTarget));
    const paths = { cadastro: '/auth/register', verificar: '/auth/verify', recuperar: '/auth/forgot', redefinir: '/auth/reset' };
    const body = mode === 'verificar' ? { token } : mode === 'redefinir' ? { token, password: form.password } : form;
    setBusy(true); setError('');
    try { const result = await api(paths[mode], { method: 'POST', body }); setMessage(result.message || 'Instruções enviadas por e-mail.'); if (mode === 'redefinir') ['client', 'operator', 'platform'].forEach(endSession); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <section className="tf-auth-card"><div className="tf-icon-circle">{message ? <CheckCircle2 size={26} /> : mode === 'cadastro' ? <UserPlus size={26} /> : <MailCheck size={26} />}</div><h2>{titles[mode]}</h2>
    <p className="tf-muted">{mode === 'cadastro' ? 'Nome completo, e-mail e senha. Você receberá um link para confirmar o endereço.' : mode === 'verificar' ? 'Confirme o endereço para começar a acompanhar seus atendimentos.' : 'Use o e-mail da sua conta para recuperar o acesso.'}</p>
    <Notice error>{error}</Notice><Notice>{message}</Notice>{!message && <form className="tf-form" onSubmit={submit}>
      {mode === 'cadastro' && <Field label="Nome completo" name="name" autoComplete="name" minLength={2} maxLength={150} required disabled={busy} />}
      {['cadastro', 'recuperar'].includes(mode) && <Field label="E-mail" name="email" type="email" autoComplete="email" required disabled={busy} />}
      {['cadastro', 'redefinir'].includes(mode) && <Field label="Senha" name="password" type="password" autoComplete="new-password" minLength={10} maxLength={1024} hint="Use pelo menos 10 caracteres." required disabled={busy} />}
      {['verificar', 'redefinir'].includes(mode) && !token ? <Notice error>O link está incompleto. Abra o endereço recebido por e-mail.</Notice> : <button className="tf-button tf-primary" disabled={busy}>{busy ? 'Enviando…' : ({ cadastro: 'Criar conta', verificar: 'Confirmar e-mail', recuperar: 'Enviar instruções', redefinir: 'Salvar nova senha' })[mode]}</button>}
    </form>}<button className="tf-text-button" onClick={() => navigate('/app')}>Voltar para entrar</button>
  </section>;
}

function Invitation({ navigate }) {
  const [existing, setExisting] = useState(false);
  const [context, setContext] = useState('client');
  const session = useV2Session(context);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const token = new URLSearchParams(window.location.search).get('token') || '';
  const accept = async (event) => {
    event.preventDefault(); if (busy) return;
    const password = new FormData(event.currentTarget).get('password');
    setBusy(true); setError('');
    try { const result = await api('/auth/invitations/accept', { method: 'POST', ...(existing ? { context } : {}), body: { token, ...(!existing ? { password } : {}) } }); setMessage(result.message); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <><section className="tf-auth-card"><div className="tf-icon-circle"><MailCheck size={26} /></div><h2>Aceitar convite</h2><p className="tf-muted">Este convite é pessoal e só pode ser usado uma vez. Use a conta do endereço que recebeu o e-mail.</p><Notice error>{error}</Notice><Notice>{message}</Notice>
    {!message && <><div className="tf-segmented" role="group" aria-label="Tipo de conta"><button className={!existing ? 'active' : ''} onClick={() => setExisting(false)} aria-pressed={!existing}>Primeiro acesso</button><button className={existing ? 'active' : ''} onClick={() => setExisting(true)} aria-pressed={existing}>Já tenho conta</button></div>
      {existing && <Field label="Entrar com meu acesso de"><select value={context} onChange={(event) => setContext(event.target.value)}><option value="client">Cliente</option><option value="operator">Operador</option><option value="platform">Plataforma</option></select></Field>}
      {!token ? <Notice error>Abra o convite completo recebido por e-mail.</Notice> : (!existing || session.user) && <form className="tf-form" onSubmit={accept}>{existing ? <p>Conectado como <strong>{session.user.email}</strong>. Sua senha será preservada.</p> : <Field label="Crie sua senha" name="password" type="password" minLength={10} autoComplete="new-password" hint="Use pelo menos 10 caracteres." required disabled={busy} />}<button className="tf-button tf-primary" disabled={busy}>{busy ? 'Aceitando…' : 'Aceitar convite'}</button></form>}
    </>}{message && <button className="tf-button tf-primary" onClick={() => navigate('/empresa/gestao')}>Acessar empresa</button>}</section>
    {existing && !message && !session.user && (session.checking ? <p role="status">Verificando sessão…</p> : <AuthPanel context={context} session={session} navigate={navigate} />)}
  </>;
}
