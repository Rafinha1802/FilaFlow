import React from 'react';
import { ShieldCheck, UserRound } from 'lucide-react';

export default function ClientProfile({ user }) {
  return <section className="tf-card"><div className="tf-card-title"><UserRound size={22} /><h2>Meu perfil</h2></div><dl className="tf-profile-data"><div><dt>Nome completo</dt><dd>{user.name}</dd></div><div><dt>E-mail confirmado</dt><dd>{user.email}</dd></div></dl><p className="tf-muted"><ShieldCheck size={16} aria-hidden="true" /> Seus atendimentos ficam vinculados a esta conta, mesmo após o código da unidade expirar.</p></section>;
}
