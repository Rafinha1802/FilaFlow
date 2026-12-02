import React, { useCallback, useEffect, useState } from 'react';
import { Building2, LayoutDashboard, Stethoscope } from 'lucide-react';
import { useV2Session } from '../../../hooks/useV2Session';
import { api } from '../../../services/v2Api';
import { Notice, PageShell } from './ui';
import AuthPanel from './AuthPanel';
import PlatformCompanies from '../../exclusivos/plataforma/PlatformCompanies';
import CompanyManagement from '../../exclusivos/empresa/gestao/CompanyManagement';
import './product.css';

export default function ManagementPage({ platform = false, navigate }) {
  const context = platform ? 'platform' : 'operator';
  const session = useV2Session(context);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const reload = useCallback(async () => {
    setLoading(true);
    try { const next = await api(platform ? '/platform/companies' : '/management', { context }); setData(next); setError(''); }
    catch (err) { if (err.name !== 'AbortError') setError(err.message); } finally { setLoading(false); }
  }, [context, platform]);
  useEffect(() => { setData(null); if (session.user) reload(); }, [session.user?.id, reload]);
  const nav = platform ? [{ label: 'Empresas', path: '/plataforma', icon: Building2, active: true }] : [
    { label: 'Atendimento', path: '/empresa/dashboard', icon: LayoutDashboard },
    { label: 'Gestão', path: '/empresa/gestao', icon: Building2, active: true },
    { label: 'Consultório', path: '/profissional', icon: Stethoscope },
  ];
  return <PageShell title={platform ? 'Plataforma' : 'Gestão da empresa'} subtitle={platform ? 'Administração restrita' : 'Unidades, serviços e pessoas'} user={session.user} logout={session.logout} navigate={navigate} nav={session.user ? nav : []}>
    {session.checking ? <p role="status">Verificando sessão…</p> : !session.user ? <AuthPanel context={context} session={session} navigate={navigate} /> : <><Notice error>{error}</Notice>{loading && !data && <p role="status">Carregando dados autorizados…</p>}{data && (platform ? <PlatformCompanies companies={data.companies || []} reload={reload} /> : <CompanyManagement data={data} reload={reload} />)}{error && <button className="tf-button tf-secondary" onClick={reload}>Tentar novamente</button>}</>}
  </PageShell>;
}
