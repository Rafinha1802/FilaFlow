"""Company ownership, delegated unit administration and service qualifications."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import HTTPException
from pydantic import Field
from typing import Literal
from app.v2.identity import Input, create_email_token
from app.v2.common import database, email, uid, require_company, require_unit


class CompanyInput(Input):
    name: str=Field(min_length=2,max_length=150)
    document: str | None=Field(default=None,max_length=32)
    document_type: Literal['cpf','cnpj'] | None=None
    owner_name: str=Field(min_length=2,max_length=150)
    owner_email: str
    owner_document: str | None=Field(default=None,max_length=32)


class UnitInput(Input):
    name: str=Field(min_length=1,max_length=150)
    timezone: str='America/Sao_Paulo'


class ServiceInput(Input):
    name: str=Field(min_length=1,max_length=150)
    default_duration_minutes: float=Field(default=15,gt=0,le=1440)


class MemberInput(Input):
    name: str=Field(min_length=2,max_length=150)
    email: str
    role: Literal['admin','reception','professional']
    service_ids: list[str]=Field(default_factory=list,max_length=100)


class UnitPatch(Input):
    name: str | None=Field(default=None,min_length=1,max_length=150)
    timezone: str | None=None
    is_active: bool | None=None


class ServicePatch(Input):
    name: str | None=Field(default=None,min_length=1,max_length=150)
    default_duration_minutes: float | None=Field(default=None,gt=0,le=1440)
    is_active: bool | None=None


class MemberPatch(Input):
    role: Literal['admin','reception','professional']
    service_ids: list[str]=Field(default_factory=list,max_length=100)


class CompanyPatch(Input):
    is_active: bool


def timezone(value):
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError:
        raise HTTPException(422,'Fuso horário inválido.') from None
    return value


def companies():
    with database() as conn:
        return {'companies':conn.execute('SELECT * FROM companies ORDER BY created_at,id').fetchall()}


def provision(data):
    address=email(data.owner_email)
    from app.v2.documents import validate_document
    if bool(data.document)!=bool(data.document_type):
        raise HTTPException(422,'Informe tipo e número do documento juntos.')
    document=validate_document(data.document,data.document_type) if data.document else None
    owner_document=validate_document(data.owner_document,'cpf') if data.owner_document else None
    with database() as conn:
        company=conn.execute('INSERT INTO companies(id,name,document,owner_document,document_type) VALUES (%s,%s,%s,%s,%s) RETURNING *',
                             (uid(),data.name,document,owner_document,data.document_type)).fetchone()
        create_email_token(conn,'invitation',address,name=data.owner_name,company_id=company['id'],role='owner')
        return company


def suspend(company_id,data):
    with database() as conn:
        row=conn.execute('UPDATE companies SET is_active=%s WHERE id=%s RETURNING id,name,is_active',
                         (data.is_active,company_id)).fetchone()
        if not row:
            raise HTTPException(404,'Empresa não encontrada.')
        return row


def management(user):
    with database() as conn:
        units=conn.execute('SELECT DISTINCT u.* FROM units u JOIN companies c ON c.id=u.company_id '
            'LEFT JOIN company_memberships cm ON cm.company_id=c.id AND cm.account_id=%s '
            "LEFT JOIN unit_memberships um ON um.unit_id=u.id AND um.account_id=%s AND um.role='admin' "
            'WHERE c.is_active AND (cm.account_id IS NOT NULL OR um.account_id IS NOT NULL) ORDER BY u.name',
            (user['id'],user['id'])).fetchall()
        company_rows=conn.execute('SELECT c.* FROM companies c JOIN company_memberships cm ON cm.company_id=c.id '
                                 'WHERE cm.account_id=%s AND c.is_active',(user['id'],)).fetchall()
        ids=[row['id'] for row in units]
        services=conn.execute('SELECT * FROM unit_services WHERE unit_id=ANY(%s) ORDER BY name',(ids,)).fetchall()
        resources=conn.execute('SELECT * FROM resources WHERE unit_id=ANY(%s)',(ids,)).fetchall()
        members=conn.execute('SELECT a.id AS account_id,m.unit_id,a.name,a.email,m.role,a.is_active,'
            "COALESCE((SELECT jsonb_agg(rs.service_id) FROM resources r JOIN resource_services rs ON rs.resource_id=r.id "
            "WHERE r.account_id=a.id AND r.unit_id=m.unit_id),'[]'::jsonb) AS service_ids "
            'FROM unit_memberships m JOIN accounts a ON a.id=m.account_id WHERE m.unit_id=ANY(%s)',(ids,)).fetchall()
        return {'companies':company_rows,'units':units,'services':services,'members':members,'resources':resources}


def create_unit(company_id,data,user):
    zone=timezone(data.timezone)
    with database() as conn:
        require_company(conn,user,company_id,owner=True)
        company=conn.execute('SELECT name FROM companies WHERE id=%s',(company_id,)).fetchone()
        return conn.execute('INSERT INTO units(id,company_name,name,company_id,timezone) VALUES (%s,%s,%s,%s,%s) RETURNING *',
                            (uid(),company['name'],data.name,company_id,zone)).fetchone()


def create_service(unit_id,data,user):
    with database() as conn:
        unit=require_unit(conn,user,unit_id,('admin',))
        service=conn.execute('INSERT INTO unit_services(id,unit_id,name,default_duration_minutes) VALUES (%s,%s,%s,%s) RETURNING *',
                             (uid(),unit_id,data.name,data.default_duration_minutes)).fetchone()
        queue_id=uid()
        conn.execute('INSERT INTO queues(id,company_name,unit_name,attendant_name,room,service_name,service_id) '
                     "VALUES (%s,%s,%s,'Equipe','',%s,%s)",(queue_id,unit['company_name'],unit['name'],data.name,service['id']))
        conn.execute('INSERT INTO queue_units VALUES (%s,%s)',(queue_id,unit_id))
        return service


def validate_services(conn,unit_id,role,service_ids):
    if role=='professional' and not service_ids:
        raise HTTPException(422,'Informe pelo menos um serviço habilitado.')
    found=conn.execute('SELECT id FROM unit_services WHERE unit_id=%s AND is_active AND id=ANY(%s)',(unit_id,service_ids)).fetchall()
    if len(found)!=len(set(service_ids)):
        raise HTTPException(422,'Serviço não pertence à unidade ou está indisponível.')


def invite(unit_id,data,user):
    with database() as conn:
        require_unit(conn,user,unit_id,('admin',))
        validate_services(conn,unit_id,data.role,data.service_ids)
        create_email_token(conn,'invitation',email(data.email),name=data.name,unit_id=unit_id,
                           role=data.role,service_ids=data.service_ids)
    return {'message':'Convite enviado ao destinatário.'}


def patch_unit(unit_id,data,user):
    with database() as conn:
        row=require_unit(conn,user,unit_id,('admin',))
        values=data.model_dump(exclude_none=True)
        if 'timezone' in values:
            timezone(values['timezone'])
        if values.get('is_active') is False:
            ensure_idle(conn,unit_id)
        for key,value in values.items():
            conn.execute(f'UPDATE units SET {key}=%s WHERE id=%s',(value,unit_id))
        return conn.execute('SELECT * FROM units WHERE id=%s',(unit_id,)).fetchone()


def ensure_idle(conn,unit_id):
    if conn.execute("SELECT 1 FROM tickets t JOIN unit_services s ON s.id=t.service_id WHERE s.unit_id=%s "
                    "AND t.status IN ('pending','waiting','active') LIMIT 1",(unit_id,)).fetchone():
        raise HTTPException(409,'Conclua ou cancele as senhas abertas antes de desativar a unidade.')


def patch_service(service_id,data,user):
    with database() as conn:
        service=conn.execute('SELECT * FROM unit_services WHERE id=%s',(service_id,)).fetchone()
        if not service:
            raise HTTPException(404,'Serviço não encontrado.')
        require_unit(conn,user,service['unit_id'],('admin',))
        values=data.model_dump(exclude_none=True)
        if values.get('is_active') is False and conn.execute("SELECT 1 FROM tickets WHERE service_id=%s AND status IN ('pending','waiting','active') LIMIT 1",(service_id,)).fetchone():
            raise HTTPException(409,'Serviço possui senhas abertas.')
        for key,value in values.items():
            conn.execute(f'UPDATE unit_services SET {key}=%s WHERE id=%s',(value,service_id))
        return conn.execute('SELECT * FROM unit_services WHERE id=%s',(service_id,)).fetchone()


def update_member(unit_id,account_id,data,user):
    with database() as conn:
        require_unit(conn,user,unit_id,('admin',))
        if account_id==user['id'] and not conn.execute("SELECT 1 FROM company_memberships cm JOIN units u ON u.company_id=cm.company_id WHERE u.id=%s AND cm.account_id=%s AND cm.role='owner'",(unit_id,user['id'])).fetchone():
            raise HTTPException(403,'Não altere suas próprias permissões delegadas.')
        resource=conn.execute('SELECT id FROM resources WHERE account_id=%s AND unit_id=%s FOR UPDATE',(account_id,unit_id)).fetchone()
        if resource and conn.execute("SELECT 1 FROM tickets WHERE resource_id=%s AND status='active'",(resource['id'],)).fetchone():
            raise HTTPException(409,'Profissional possui atendimento ativo.')
        conn.execute('DELETE FROM professional_queues WHERE account_id=%s AND queue_id IN '
                     '(SELECT queue_id FROM queue_units WHERE unit_id=%s)',(account_id,unit_id))
        if resource:
            conn.execute('DELETE FROM resource_services WHERE resource_id=%s',(resource['id'],))
            conn.execute('UPDATE resources SET is_active=false WHERE id=%s',(resource['id'],))
        if data is None:
            conn.execute('DELETE FROM unit_memberships WHERE unit_id=%s AND account_id=%s',(unit_id,account_id))
        else:
            validate_services(conn,unit_id,data.role,data.service_ids)
            changed=conn.execute('UPDATE unit_memberships SET role=%s WHERE unit_id=%s AND account_id=%s RETURNING account_id',
                                 (data.role,unit_id,account_id)).fetchone()
            if not changed:
                raise HTTPException(404,'Vínculo não encontrado.')
            if data.role=='professional':
                account=conn.execute('SELECT name FROM accounts WHERE id=%s',(account_id,)).fetchone()
                resource=conn.execute('INSERT INTO resources(id,account_id,unit_id,name) VALUES (%s,%s,%s,%s) '
                    'ON CONFLICT(account_id,unit_id) DO UPDATE SET is_active=true RETURNING id',(uid(),account_id,unit_id,account['name'])).fetchone()
                for service_id in set(data.service_ids):
                    conn.execute('INSERT INTO resource_services VALUES (%s,%s)',(resource['id'],service_id))
                    conn.execute('INSERT INTO professional_queues SELECT %s,id FROM queues WHERE service_id=%s',(account_id,service_id))
    return {'message':'Vínculo atualizado.'}
