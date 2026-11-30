import React, { useState } from 'react';
import { useAppRouter } from './router/useAppRouter';
import { useV2Session } from './hooks/useV2Session';
import { useLandingDemo } from './hooks/useLandingDemo';
import LandingPage from './pages/publico/landing/LandingPage';
import ClientAppPage from './pages/cliente/app/ClientAppPage';
import OperationsPage from './pages/empresa/painel/OperationsPage';
import NotificationBanner from './components/compartilhados/NotificationBanner';
import CompanyManagementPage from './pages/empresa/gestao/CompanyManagementPage';
import PlatformPage from './pages/plataforma/PlatformPage';

export default function App() {
  const { currentPath, navigate, isAppRoute, isCompanyRoute, isCheckoutRoute,
    isProfessionalRoute, isSiteRoute } = useAppRouter();
  const operator = useV2Session('operator');
  const session = { isAuthenticated: !!operator.user, currentUser: operator.user, logout: operator.logout };
  const [callAlertMessage, setCallAlertMessage] = useState(null);
  const showToast = (message) => {
    setCallAlertMessage(message);
    setTimeout(() => setCallAlertMessage(null), 6000);
  };
  // Sound chime helper
  const playChime = () => {
    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.type = 'sine';
      osc.frequency.setValueAtTime(523.25, audioCtx.currentTime); // C5
      osc.frequency.exponentialRampToValueAtTime(783.99, audioCtx.currentTime + 0.2); // G5
      gain.gain.setValueAtTime(0.3, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.7);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.7);
    } catch (e) {
      console.log('AudioContext not allowed without gesture');
    }
  };

  const demo = useLandingDemo({ navigate, playChime, showToast });
  const handleOpenCompanySignup = () => navigate('/empresa/gestao');
  const handleOpenDashboard = () => navigate(session.isAuthenticated ? '/empresa/dashboard' : '/empresa/login');
  const handleOpenProfessional = () => navigate('/profissional');
  const handleLogout = () => {
    session.logout();
    navigate('/');
    showToast('Sessão encerrada.');
  };

  return (
    <div className="ff-app-root">
      {currentPath.startsWith('/plataforma') ? <PlatformPage navigate={navigate} /> : currentPath === '/empresa/gestao' ? <CompanyManagementPage navigate={navigate} /> : <>
      <NotificationBanner message={callAlertMessage} onDismiss={() => setCallAlertMessage(null)} compact={isAppRoute} />
      {isSiteRoute && !['/ativar', '/recuperar', '/verify', '/reset', '/invite'].includes(currentPath) && <LandingPage demo={demo} session={session} navigate={navigate} playChime={playChime}
        onOpenPricing={() => navigate('/app')} handleOpenCompanySignup={handleOpenCompanySignup}
        handleOpenDashboard={handleOpenDashboard} handleOpenProfessional={handleOpenProfessional} handleLogout={handleLogout} />}
      {(isAppRoute || ['/ativar', '/recuperar', '/verify', '/reset', '/invite'].includes(currentPath)) && <ClientAppPage currentPath={({ '/ativar': '/app/convite', '/recuperar': '/app/redefinir', '/verify': '/app/verificar', '/reset': '/app/redefinir', '/invite': '/app/convite' })[currentPath] || currentPath} navigate={navigate} onGoToLanding={() => navigate('/')} />}
      {isCompanyRoute && <OperationsPage navigate={navigate} displayOnly={currentPath === '/empresa/totem'} />}
      {isProfessionalRoute && <OperationsPage navigate={navigate} professional />}
      {isCheckoutRoute && <main className="client-checkin-page"><div className="client-checkin-container"><h1>TemFyla</h1><p>O acesso à empresa é enviado por convite. A contratação não faz parte deste protótipo.</p><button className="btn-primary" onClick={() => navigate('/')}>Voltar ao site</button></div></main>}
      </>}
    </div>
  );
}
