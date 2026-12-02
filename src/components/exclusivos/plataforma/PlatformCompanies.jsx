import React, { useState } from 'react';
import { Building2, Plus } from 'lucide-react';
import { api } from '../../../services/v2Api';
import { Empty, Field, Notice } from '../../compartilhados/produto/ui';

export default function PlatformCompanies({ companies, reload }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const submit = async (event) => {
    event.preventDefault(); if (busy) return;
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    setBusy(true); setError(''); setMessage('');
    try { await api('/platform/companies', { context: 'platform', method: 'POST', body }); form.reset(); setMessage('Empresa criada. O responsável receberá um convite por e-mail.'); await reload(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  const toggle = async (company) => {
    setBusy(true); setError('');
    try { await api(`/platform/companies/${company.id}`, { context: 'platform', method: 'PATCH', body: { is_active: !company.is_active } }); await reload(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <div className="tf-two-columns"><section className="tf-card"><div className="tf-card-title"><Building2 size={22} /><h2>Empresas da plataforma</h2></div><Notice error>{error}</Notice><Notice>{message}</Notice>
    {!companies.length && <Empty title="Nenhuma empresa provisionada">Cadastre a primeira empresa e seu responsável.</Empty>}
    <div className="tf-stack">{companies.map((company) => <article className="tf-list-row" key={company.id}><div><h3>{company.name}</h3><span className={`tf-badge ${company.is_active ? 'tf-green' : ''}`}>{company.is_active ? 'Ativa' : 'Suspensa'}</span></div><button className="tf-button tf-secondary" onClick={() => toggle(company)} disabled={busy}>{company.is_active ? 'Suspender' : 'Reativar'}</button></article>)}</div>
  </section><section className="tf-card"><h2>Provisionar empresa</h2><p className="tf-muted">O responsável define sua própria senha pelo convite. Documentos ficam restritos à administração.</p><form className="tf-form" onSubmit={submit}>
    <Field label="Nome da empresa" name="name" required maxLength={160} disabled={busy} />
    <Field label="Tipo de identificação"><select name="document_type" disabled={busy}><option value="cnpj">Pessoa jurídica · CNPJ</option><option value="cpf">Pessoa física · CPF</option></select></Field>
    <Field label="Documento da empresa" name="document" maxLength={20} required disabled={busy} />
    <Field label="Nome do responsável" name="owner_name" required disabled={busy} />
    <Field label="E-mail do responsável" name="owner_email" type="email" required disabled={busy} />
    <Field label="CPF do responsável" name="owner_document" maxLength={14} disabled={busy} />
    <button className="tf-button tf-primary" disabled={busy}><Plus size={18} aria-hidden="true" />{busy ? 'Salvando…' : 'Criar empresa e enviar convite'}</button>
  </form></section></div>;
}
