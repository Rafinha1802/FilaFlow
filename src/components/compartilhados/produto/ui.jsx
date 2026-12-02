import React, { useId } from 'react';
import { AlertCircle, ArrowLeft, LogOut } from 'lucide-react';
import BrandLogo from '../BrandLogo';

export function Field({ label, children, hint, ...props }) {
  const id = useId();
  return <div className="tf-field"><label htmlFor={id}>{label}</label>{children ? React.cloneElement(children, { id, ...props }) : <input id={id} {...props} />}{hint && <small>{hint}</small>}</div>;
}
export function Notice({ children, error = false }) {
  return children ? <p className={`tf-notice ${error ? 'tf-error' : ''}`} role={error ? 'alert' : 'status'}><AlertCircle size={18} aria-hidden="true" />{children}</p> : null;
}
export function Empty({ title, children }) { return <div className="tf-empty"><h2>{title}</h2>{children && <p>{children}</p>}</div>; }
export function PageShell({ title, subtitle, user, nav = [], navigate, logout, children, compact = false }) {
  return <div className={`tf-product ${compact ? 'tf-compact' : ''}`}>
    <a className="tf-skip" href="#product-main">Ir para o conteúdo</a>
    <header className="tf-topbar"><a href="/" onClick={(event) => { event.preventDefault(); navigate('/'); }} aria-label="TemFyla, página inicial"><BrandLogo size={32} /></a>
      <div className="tf-topbar-actions"><a href="/" onClick={(event) => { event.preventDefault(); navigate('/'); }}><ArrowLeft size={16} aria-hidden="true" /><span>Site</span></a>{user && <button onClick={logout}><LogOut size={16} aria-hidden="true" /><span>Sair</span></button>}</div>
    </header>
    <div className="tf-layout">{nav.length > 0 && <nav className="tf-navigation" aria-label="Navegação da área">{nav.map(({ label, path, icon: Icon, active }) => <a key={path} href={path} aria-current={active ? 'page' : undefined} onClick={(event) => { event.preventDefault(); navigate(path); }}>{Icon && <Icon size={20} aria-hidden="true" />}<span>{label}</span></a>)}</nav>}
      <main id="product-main" className="tf-main" tabIndex={-1}><div className="tf-page-heading"><div><p className="tf-eyebrow">{subtitle || 'TemFyla'}</p><h1>{title}</h1></div>{user && <span className="tf-user-chip">{user.name || user.email}</span>}</div>{children}</main>
    </div>
  </div>;
}
