import React, { useEffect } from 'react';
import ClientJourney from '../../../components/exclusivos/cliente/app/ClientJourney';
import { Home, Ticket, History, UserRound } from 'lucide-react';
import { useV2Session } from '../../../hooks/useV2Session';
import { PageShell } from '../../../components/compartilhados/produto/ui';
import AuthPanel from '../../../components/compartilhados/produto/AuthPanel';
import AccountFlow from '../../../components/exclusivos/cliente/app/AccountFlow';
import ClientProfile from '../../../components/exclusivos/cliente/app/ClientProfile';
import '../../../components/compartilhados/produto/product.css';

export default function ClientAppPage({ currentPath = '/app', navigate = () => {}, onGoToLanding }) {
  const session = useV2Session('client');
  useEffect(() => { const code = new URLSearchParams(location.search).get('code'); if (code) sessionStorage.setItem('temfyla_pending_code', code); }, []);
  const mode = currentPath.split('/')[2];
  const accountMode = ['cadastro', 'verificar', 'recuperar', 'redefinir', 'convite'].includes(mode);
  const nav = [
    { label: 'Início', path: '/app', icon: Home, active: !mode },
    { label: 'Senhas', path: '/app/senhas', icon: Ticket, active: mode === 'senhas' },
    { label: 'Histórico', path: '/app/historico', icon: History, active: mode === 'historico' },
    { label: 'Perfil', path: '/app/perfil', icon: UserRound, active: mode === 'perfil' },
  ];
  return <PageShell title={accountMode ? 'Sua conta TemFyla' : session.user ? `Olá, ${session.user.name?.split(' ')[0] || 'cliente'}` : 'Área do cliente'} subtitle="Seu tempo, com mais tranquilidade" user={session.user} logout={session.logout} nav={session.user && !accountMode ? nav : []} navigate={(path) => path === '/' && onGoToLanding ? onGoToLanding() : navigate(path)} compact>
    {accountMode ? <AccountFlow key={mode} mode={mode} navigate={navigate} /> : session.checking ? <p role="status">Verificando sessão...</p> : !session.user ? <AuthPanel context="client" session={session} navigate={navigate} /> : mode === 'perfil' ? <ClientProfile user={session.user} /> : <ClientJourney key={session.user.id + ':' + (mode || '')} user={session.user} mode={mode} />}
  </PageShell>;
}
