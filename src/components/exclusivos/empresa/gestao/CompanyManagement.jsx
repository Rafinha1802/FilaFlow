import React, { useState } from 'react';
import UnitAccess from './UnitAccess';
import { Building2, MapPin, Plus, Users, BriefcaseMedical } from 'lucide-react';
import { api } from '../../../../services/v2Api';
import { Empty, Field, Notice } from '../../../compartilhados/produto/ui';

export default function CompanyManagement({ data, reload }) {
  const [unitId, setUnitId] = useState('');
  const [companyId, setCompanyId] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const selectedCompany = data.companies.find((item) => item.id === companyId) || data.companies[0];
  const units = data.units.filter((item) => !selectedCompany || item.company_id === selectedCompany.id);
  const unit = units.find((item) => item.id === unitId) || units[0];
  const services = data.services.filter((item) => item.unit_id === unit?.id);
  const members = data.members.filter((item) => item.unit_id === unit?.id);
  const mutate = async (path, method, body, notice) => {
    if (busy) return false; setBusy(true); setError(''); setMessage('');
    try { await api(path, { context: 'operator', method, body }); setMessage(notice || 'Alteração salva.'); await reload(); return true; }
    catch (err) { setError(err.message); return false; } finally { setBusy(false); }
  };
  const submit = (path, transform, notice) => async (event) => {
    event.preventDefault(); const form = event.currentTarget;
    const body = transform(Object.fromEntries(new FormData(form)), new FormData(form));
    if (await mutate(path, 'POST', body, notice)) form.reset();
  };
  return <><Notice error>{error}</Notice><Notice>{message}</Notice>
    <section className="tf-card tf-context-picker">{data.companies.length > 0 && <Field label="Empresa"><select value={selectedCompany?.id || ''} onChange={(event) => { setCompanyId(event.target.value); setUnitId(''); }}>{data.companies.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></Field>}
      <Field label="Unidade"><select value={unit?.id || ''} onChange={(event) => setUnitId(event.target.value)} disabled={!units.length}>{!units.length && <option value="">Nenhuma unidade</option>}{units.map((item) => <option value={item.id} key={item.id}>{item.name}{!item.is_active ? ' · Desativada' : ''}</option>)}</select></Field>
    </section>
    <div className="tf-two-columns"><section className="tf-card"><div className="tf-card-title"><MapPin size={22} /><h2>Unidades</h2></div><div className="tf-stack">{units.map((item) => <EditableRecord key={item.id} item={item} label="Nome da unidade" disabled={busy} onSave={(name) => mutate(`/units/${item.id}`, 'PATCH', { name })} onToggle={() => mutate(`/units/${item.id}`, 'PATCH', { is_active: !item.is_active })} />)}</div>
      {selectedCompany && <form className="tf-form tf-divider" onSubmit={submit(`/companies/${selectedCompany.id}/units`, (body) => body)}><h3>Nova unidade</h3><Field label="Nome da unidade" name="name" required disabled={busy} /><Field label="Fuso horário" name="timezone" defaultValue="America/Sao_Paulo" required disabled={busy} /><button className="tf-button tf-primary" disabled={busy}><Plus size={18} />Criar unidade</button></form>}
      {!units.length && !selectedCompany && <Empty title="Nenhuma unidade delegada">Seu administrador pode convidar você para uma unidade.</Empty>}
    </section>
    <section className="tf-card"><div className="tf-card-title"><BriefcaseMedical size={22} /><h2>Serviços da unidade</h2></div>{!unit ? <Empty title="Selecione uma unidade" /> : <><div className="tf-stack">{services.map((item) => <EditableRecord key={item.id} item={item} label="Nome do serviço" duration disabled={busy} onSave={(name, minutes) => mutate(`/services/${item.id}`, 'PATCH', { name, default_duration_minutes: Number(minutes) })} onToggle={() => mutate(`/services/${item.id}`, 'PATCH', { is_active: !item.is_active })} />)}</div><form className="tf-form tf-divider" onSubmit={submit(`/units/${unit.id}/services`, (body) => ({ ...body, default_duration_minutes: Number(body.default_duration_minutes) }))}><h3>Novo serviço</h3><Field label="Nome do serviço" name="name" required disabled={busy} /><Field label="Duração de referência em minutos" name="default_duration_minutes" type="number" min="1" max="480" defaultValue="20" required disabled={busy} /><button className="tf-button tf-primary" disabled={busy}><Plus size={18} />Criar serviço</button></form></>}</section></div>
    {unit && <UnitAccess key={unit.id} unitId={unit.id} />}
    {unit && <section className="tf-card"><div className="tf-card-title"><Users size={22} /><h2>Equipe e convites · {unit.name}</h2></div><p className="tf-muted">A permissão é concedida nesta unidade. Administradores de unidade não recebem propriedade da empresa.</p><div className="tf-stack">{members.map((member) => <MemberRow key={`${member.account_id}:${member.unit_id}`} member={member} services={services} busy={busy} mutate={mutate} unitId={unit.id} />)}</div>
      <form className="tf-form tf-divider" onSubmit={submit(`/units/${unit.id}/members`, (body, form) => ({ name: body.name, email: body.email, role: body.role, service_ids: form.getAll('service_ids') }), 'Convite enviado por e-mail. O vínculo será ativado após a aceitação.')}><h3>Convidar para a unidade</h3><div className="tf-form-grid"><Field label="Nome completo" name="name" required disabled={busy} /><Field label="E-mail" name="email" type="email" required disabled={busy} /><Field label="Permissão"><select name="role" disabled={busy}><option value="reception">Recepção</option><option value="professional">Profissional</option><option value="admin">Administrador da unidade</option></select></Field></div><ServiceChoices services={services} /><button className="tf-button tf-primary" disabled={busy}>Enviar convite</button></form>
    </section>}
  </>;
}

function ServiceChoices({ services, selected = [] }) {
  return <fieldset className="tf-checkboxes"><legend>Serviços habilitados para atendimento</legend>{services.filter((item) => item.is_active).map((service) => <label key={service.id}><input type="checkbox" name="service_ids" value={service.id} defaultChecked={selected.includes(service.id)} />{service.name}</label>)}{!services.length && <p className="tf-muted">Cadastre um serviço para habilitar profissionais.</p>}</fieldset>;
}
function EditableRecord({ item, label, duration, onSave, onToggle, disabled }) {
  return <form className="tf-edit-row" onSubmit={(event) => { event.preventDefault(); const data = new FormData(event.currentTarget); onSave(data.get('name'), data.get('minutes')); }}><Field label={label} name="name" defaultValue={item.name} required disabled={disabled} />{duration && <Field label="Duração (min)" name="minutes" type="number" min="1" max="480" defaultValue={item.default_duration_minutes} required disabled={disabled} />}<div className="tf-actions"><button className="tf-button tf-secondary" disabled={disabled}>Salvar</button><button className="tf-text-button" type="button" disabled={disabled} onClick={onToggle}>{item.is_active ? 'Desativar' : 'Reativar'}</button></div></form>;
}
function MemberRow({ member, services, busy, mutate, unitId }) {
  const [editing, setEditing] = useState(false);
  return <article className="tf-member"><div className="tf-list-row"><div><h3>{member.name || member.email}</h3><p>{member.email}</p><span className="tf-badge">{({ admin: 'Administrador da unidade', owner: 'Responsável principal', reception: 'Recepção', professional: 'Profissional' })[member.role] || member.role}</span></div><div className="tf-actions"><button className="tf-button tf-secondary" onClick={() => setEditing(!editing)} disabled={busy}>Permissões</button><button className="tf-text-button tf-danger-text" disabled={busy} onClick={() => mutate(`/units/${unitId}/members/${member.account_id}`, 'DELETE', undefined, 'Vínculo revogado.')}>Revogar acesso</button></div></div>{editing && <form className="tf-form tf-divider" onSubmit={async (event) => { event.preventDefault(); const data = new FormData(event.currentTarget); if (await mutate(`/units/${unitId}/members/${member.account_id}`, 'PATCH', { role: data.get('role'), service_ids: data.getAll('service_ids') })) setEditing(false); }}><Field label="Permissão"><select name="role" defaultValue={member.role}><option value="reception">Recepção</option><option value="professional">Profissional</option><option value="admin">Administrador da unidade</option></select></Field><ServiceChoices services={services} selected={member.service_ids || []} /><button className="tf-button tf-primary" disabled={busy}>Salvar permissões</button></form>}</article>;
}
