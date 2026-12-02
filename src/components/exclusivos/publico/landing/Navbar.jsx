import React, { useState } from 'react';
import { Building2, Stethoscope, Menu, X, UserRound } from 'lucide-react';
import BrandLogo from '../../../compartilhados/BrandLogo';

export default function Navbar({
  isAuthenticated,
  isProfessionalAuthenticated,
  activeProfessional,
  currentUser,
  onGoToLanding,
  onOpenDashboard,
  onOpenLogin,
  onOpenSignup,
  onOpenClient,
  onOpenPricing,
  onOpenProfessional,
  onLogout
}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const scrollToSection = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <header className="ff-header">
      <div className="ff-header-inner">
        {/* Logo */}
        <div onClick={onGoToLanding} title="Página Inicial TemFyla" style={{ cursor: 'pointer', display: 'flex', alignItems: 'center' }}>
          <BrandLogo size={38} textColor="#0f172a" />
        </div>

        {/* Public Landing Navigation Links */}
        <nav className="ff-nav-links">
          <button
            className="ff-nav-link"
            onClick={() => scrollToSection('como-funciona')}
          >
            Como Funciona
          </button>
          <button
            className="ff-nav-link"
            onClick={() => scrollToSection('segmentos')}
          >
            Segmentos
          </button>
          <button
            className="ff-nav-link"
            onClick={() => scrollToSection('gestao-ia')}
          >
            Gestão & IA
          </button>
          <button
            className="ff-nav-link"
            onClick={onOpenPricing}
          >
            Aplicativo
          </button>
        </nav>

        {/* Header Actions */}
        <div className="ff-header-actions">
          <button className="ff-client-cta" onClick={onOpenClient}><UserRound size={16} aria-hidden="true" />Área do cliente</button>
          <button className="ff-mobile-menu-toggle" aria-label={menuOpen ? 'Fechar menu' : 'Abrir menu'} aria-expanded={menuOpen} aria-controls="public-mobile-menu" onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? <X size={22} /> : <Menu size={22} />}</button>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <button
              className="btn-ghost"
              onClick={onOpenProfessional}
              title={isProfessionalAuthenticated ? `Conectado como ${activeProfessional?.name || 'Profissional'}` : "Acessar Área do Profissional / Consultório"}
              style={{ 
                padding: '8px 14px', 
                fontSize: 13, 
                display: 'flex', 
                alignItems: 'center', 
                gap: 6, 
                fontWeight: 600,
                border: isProfessionalAuthenticated ? '1.5px solid #c4b5fd' : '1px solid transparent',
                background: isProfessionalAuthenticated ? '#faf5ff' : 'transparent',
                color: isProfessionalAuthenticated ? '#6d28d9' : '#475569'
              }}
            >
              <Stethoscope size={16} color={isProfessionalAuthenticated ? '#7c3aed' : 'currentColor'} />
              <span className="hidden-mobile">
                {isProfessionalAuthenticated 
                  ? `Consultório (${activeProfessional?.name?.split(' ')[0] || 'Ativo'})` 
                  : 'Área do Profissional'}
              </span>
              {isProfessionalAuthenticated && (
                <span style={{ 
                  width: 8, 
                  height: 8, 
                  borderRadius: '50%', 
                  background: '#10b981', 
                  display: 'inline-block', 
                  boxShadow: '0 0 8px #10b981' 
                }} />
              )}
            </button>

            <button
              className="btn-ghost"
              onClick={onOpenLogin || onOpenDashboard}
              title="Entrar na conta da Empresa"
              style={{ padding: '8px 14px', fontSize: 13, fontWeight: 700 }}
            >
              <span>Entrar</span>
            </button>

            <button
              className="btn-primary"
              onClick={isAuthenticated ? onOpenDashboard : (onOpenSignup || onOpenDashboard)}
              title={isAuthenticated ? `Painel Ativo: ${currentUser?.companyName || 'Empresa'}` : "Acessar gestão da empresa"}
              style={{ background: '#7c3aed', padding: '8px 16px', fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}
            >
              <Building2 size={15} />
              <span>{isAuthenticated ? 'Painel da Empresa' : 'Área da Empresa'}</span>
              <span style={{ 
                width: 8, 
                height: 8, 
                borderRadius: '50%', 
                background: '#34d399', 
                display: 'inline-block', 
                boxShadow: '0 0 8px #34d399' 
              }} />
            </button>
          </div>
        </div>
      </div>
      {menuOpen && <nav id="public-mobile-menu" className="ff-public-mobile-menu" aria-label="Menu público"><button onClick={() => { setMenuOpen(false); onOpenClient(); }}>Área do cliente</button><button onClick={() => { setMenuOpen(false); onOpenProfessional(); }}>Área do profissional</button><button onClick={() => { setMenuOpen(false); (onOpenLogin || onOpenDashboard)(); }}>Área da empresa</button><button onClick={() => { setMenuOpen(false); scrollToSection('como-funciona'); }}>Como funciona</button></nav>}
    </header>
  );
}
