"""Atomic shared queue assignment, exclusive across every resource of one person."""
from fastapi import HTTPException
from app.v2.identity import Input
from app.v2.common import database,require_unit
from app.v2.tickets import scope,service_context,ticket_row,serialize
from app.v2.events import record


class NextInput(Input):
    service_id: str
    resource_id: str | None=None


class ResourceInput(Input):
    resource_id: str


class PauseInput(Input):
    is_paused: bool


def lock_resource(conn,resource_id,service,user,unit):
    resource=conn.execute('SELECT * FROM resources WHERE id=%s AND unit_id=%s AND is_active',
                          (resource_id,service['unit_id'])).fetchone()
    if not resource:
        raise HTTPException(403,'Recurso indisponível nesta unidade.')
    admin=bool(unit['company_role']) or unit['role']=='admin'
    if not admin and resource['account_id']!=user['id']:
        raise HTTPException(403,'Profissional somente pode chamar para si.')
    if not conn.execute('SELECT id FROM accounts WHERE id=%s AND is_active FOR UPDATE',(resource['account_id'],)).fetchone():
        raise HTTPException(403,'Conta do profissional indisponível.')
    resource=conn.execute('SELECT * FROM resources WHERE id=%s FOR UPDATE',(resource_id,)).fetchone()
    qualification=conn.execute('SELECT 1 FROM resource_services rs JOIN unit_memberships m ON m.account_id=%s AND m.unit_id=%s '
        "WHERE rs.resource_id=%s AND rs.service_id=%s AND m.role='professional' FOR SHARE OF rs,m",
        (resource['account_id'],service['unit_id'],resource_id,service['id'])).fetchone()
    if not qualification or not resource['is_active'] or resource['is_paused']:
        raise HTTPException(403,'Recurso pausado ou profissional não habilitado para o serviço.')
    return resource


def state_in_transaction(conn,service,user,unit,called=None):
    role='admin' if unit['company_role'] else unit['role']
    result={'pending':[],'waiting':[],'active':[],'called_ticket':called}
    rows=conn.execute("SELECT id,status FROM tickets WHERE service_id=%s AND status IN ('pending','waiting','active') ORDER BY is_priority DESC,order_key,id",
                      (service['id'],)).fetchall()
    for row in rows:
        if row['status']=='pending' and role=='professional':
            continue
        result[row['status']].append(serialize(conn,ticket_row(conn,row['id'])))
    result['permissions']={key:role in roles for key,roles in {'issue':('admin','reception'),'confirm':('admin','reception'),
        'call':('admin','professional'),'finish':('admin','professional'),'manage':('admin',)}.items()}
    result['version']=conn.execute('SELECT version FROM queues WHERE id=%s',(service['queue_id'],)).fetchone()['version']
    return result


def call_next(data,user):
    with database() as conn:
        service,unit=scope(conn,user,data.service_id,('admin','professional'))
        resource_id=data.resource_id
        if not resource_id:
            resource=conn.execute('SELECT id FROM resources WHERE account_id=%s AND unit_id=%s AND is_active',
                                  (user['id'],service['unit_id'])).fetchone()
            if not resource:
                raise HTTPException(422,'Selecione um recurso habilitado para a chamada.')
            resource_id=resource['id']
        resource=lock_resource(conn,resource_id,service,user,unit)
        service=service_context(conn,data.service_id,lock=True)
        if conn.execute("SELECT 1 FROM tickets WHERE status='active' AND professional_account_id=%s",(resource['account_id'],)).fetchone():
            raise HTTPException(409,'Este profissional já possui atendimento ativo.')
        if conn.execute("SELECT 1 FROM tickets WHERE service_id=%s AND status='active' AND needs_resource_reconciliation",(data.service_id,)).fetchone():
            raise HTTPException(409,'Concilie o atendimento legado antes de novas chamadas deste serviço.')
        waiting=conn.execute("SELECT id FROM tickets WHERE service_id=%s AND status='waiting' ORDER BY is_priority DESC,order_key,id LIMIT 1 FOR UPDATE",
                             (data.service_id,)).fetchone()
        if not waiting:
            return state_in_transaction(conn,service,user,unit)
        conn.execute("UPDATE tickets SET status='active',called_at=clock_timestamp(),configured_duration_at_start=%s,resource_id=%s,professional_account_id=%s,"
                     'needs_resource_reconciliation=false,version=version+1 WHERE id=%s',(service['default_duration_minutes'],resource_id,resource['account_id'],waiting['id']))
        row=ticket_row(conn,waiting['id'])
        record(conn,row,user['id'],'TICKET_CALLED')
        return state_in_transaction(conn,service,user,unit,serialize(conn,row))


def finish(ticket_id,user):
    with database() as conn:
        row=ticket_row(conn,ticket_id)
        service,unit=scope(conn,user,row['service_id'],('admin','professional'),lock=True)
        row=ticket_row(conn,ticket_id)
        admin=bool(unit['company_role']) or unit['role']=='admin'
        if not admin and row['professional_account_id']!=user['id']:
            raise HTTPException(403,'Conclua somente seu próprio atendimento.')
        if row['status']=='finished':
            return state_in_transaction(conn,service,user,unit)
        if row['status']!='active':
            raise HTTPException(409,'A senha não está em atendimento.')
        conn.execute("UPDATE tickets SET status='finished',finished_at=clock_timestamp(),needs_resource_reconciliation=false,version=version+1 WHERE id=%s",(ticket_id,))
        row=ticket_row(conn,ticket_id)
        record(conn,row,user['id'],'TICKET_FINISHED')
        return state_in_transaction(conn,service,user,unit)


def reconcile(ticket_id,data,user):
    with database() as conn:
        row=ticket_row(conn,ticket_id)
        service=service_context(conn,row['service_id'])
        resource=conn.execute('SELECT * FROM resources WHERE id=%s AND unit_id=%s',(data.resource_id,service['unit_id'])).fetchone()
        if not resource:
            raise HTTPException(422,'Recurso de outra unidade.')
        # Platform reconciliation is audited and still enforces qualification/exclusivity.
        unit={'company_role':'owner','role':None}
        resource=lock_resource(conn,data.resource_id,service,user,unit)
        service_context(conn,row['service_id'],lock=True)
        row=ticket_row(conn,ticket_id)
        if row['status']!='active' or not row['needs_resource_reconciliation']:
            raise HTTPException(409,'Atendimento não precisa de conciliação.')
        if conn.execute("SELECT 1 FROM tickets WHERE professional_account_id=%s AND status='active'",(resource['account_id'],)).fetchone():
            raise HTTPException(409,'Profissional já ocupado.')
        conn.execute('UPDATE tickets SET resource_id=%s,professional_account_id=%s,needs_resource_reconciliation=false,version=version+1 WHERE id=%s',
                     (data.resource_id,resource['account_id'],ticket_id))
        row=ticket_row(conn,ticket_id)
        record(conn,row,user['id'],'LEGACY_RECONCILED')
        return serialize(conn,row)


def pause(resource_id,data,user):
    with database() as conn:
        resource=conn.execute('SELECT * FROM resources WHERE id=%s',(resource_id,)).fetchone()
        if not resource:
            raise HTTPException(404,'Recurso não encontrado.')
        unit=require_unit(conn,user,resource['unit_id'],('admin','professional'))
        if not unit['company_role'] and unit['role']!='admin' and resource['account_id']!=user['id']:
            raise HTTPException(403,'Recurso de outro profissional.')
        conn.execute('UPDATE resources SET is_paused=%s WHERE id=%s',(data.is_paused,resource_id))
        return {'id':resource_id,'is_paused':data.is_paused}
