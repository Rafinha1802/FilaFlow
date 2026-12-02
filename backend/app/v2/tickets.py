"""Single persistent ticket identity shared by customer and operational portals."""
from uuid import UUID
from fastapi import HTTPException
from pydantic import Field
from app.v2.identity import Input
from app.v2.common import database,email,require_unit
from app.v2.access import require_grant
from app.v2.events import record


class ClientTicketInput(Input):
    service_id: str
    request_id: UUID


class ManualInput(ClientTicketInput):
    customer_email: str | None=None
    customer_name: str | None=Field(default=None,min_length=1,max_length=150)
    is_priority: bool=Field(default=False,strict=True)


class Confirmation(Input):
    is_priority: bool=Field(default=False,strict=True)


def service_context(conn,service_id,*,lock=False):
    row=conn.execute('SELECT s.*,q.id AS queue_id,q.version AS queue_version,u.name AS unit_name,u.company_id,c.name AS company_name '
        'FROM unit_services s JOIN queues q ON q.service_id=s.id JOIN units u ON u.id=s.unit_id JOIN companies c ON c.id=u.company_id '
        'WHERE s.id=%s AND s.is_active AND u.is_active AND c.is_active'+(' FOR UPDATE OF q' if lock else ''),(service_id,)).fetchone()
    if not row:
        raise HTTPException(404,'Serviço indisponível.')
    return row


def scope(conn,user,service_id,roles=(),*,lock=False):
    service=service_context(conn,service_id,lock=lock)
    unit=require_unit(conn,user,service['unit_id'],roles)
    if not unit['company_role'] and unit['role']=='professional':
        if not conn.execute('SELECT 1 FROM resources r JOIN resource_services rs ON rs.resource_id=r.id '
            'WHERE r.account_id=%s AND r.unit_id=%s AND r.is_active AND rs.service_id=%s',
            (user['id'],service['unit_id'],service_id)).fetchone():
            raise HTTPException(403,'Profissional não habilitado para este serviço.')
    return service,unit


def ticket_row(conn,ticket_id):
    row=conn.execute('SELECT t.*,s.unit_id,u.company_id,c.name AS company_name,u.name AS unit_name,s.name AS current_service_name,'
        'r.name AS resource_name FROM tickets t JOIN unit_services s ON s.id=t.service_id JOIN units u ON u.id=s.unit_id '
        'JOIN companies c ON c.id=u.company_id LEFT JOIN resources r ON r.id=t.resource_id WHERE t.id=%s',(ticket_id,)).fetchone()
    if not row:
        raise HTTPException(404,'Senha não encontrada.')
    return row


def serialize(conn,row):
    data={key:row.get(key) for key in ('id','queue_id','client_account_id','company_id','company_name','unit_id','unit_name',
        'service_id','service_name','status','is_priority','issued_at','confirmed_at','waiting_since','called_at','finished_at',
        'cancelled_at','resource_id','resource_name','customer_name','version','source')}
    data['needs_resource_reconciliation']=row.get('needs_resource_reconciliation',False)
    data['ticket_number']='#'+str(row['id'])
    ahead=0
    if row['status']=='waiting':
        ahead=conn.execute("SELECT count(*) AS n FROM tickets WHERE queue_id=%s AND status='waiting' AND "
            '(is_priority>%s OR (is_priority=%s AND (order_key,id)<(%s,%s)))',
            (row['queue_id'],row['is_priority'],row['is_priority'],row['order_key'],row['id'])).fetchone()['n']
    data['position']=ahead+1 if row['status']=='waiting' else None
    data['people_ahead']=ahead if row['status']=='waiting' else None
    data['rating']=None
    data['postpone_request']=None
    data['forecast']=None
    if conn.execute("SELECT to_regclass('ticket_ratings') AS relation").fetchone()['relation']:
        rating=conn.execute('SELECT stars FROM ticket_ratings WHERE ticket_id=%s',(row['id'],)).fetchone()
        data['rating']=rating['stars'] if rating else None
        data['postpone_request']=conn.execute('SELECT id,status,created_at FROM postponement_requests WHERE ticket_id=%s '
            'ORDER BY id DESC LIMIT 1',(row['id'],)).fetchone()
    if conn.execute("SELECT to_regclass('forecast_snapshots') AS relation").fetchone()['relation']:
        from app.services.forecast import forecast_for_ticket
        data['forecast']=forecast_for_ticket(conn,row)
    return data


def client_create(data,user):
    with database() as conn:
        conn.execute('SELECT id FROM accounts WHERE id=%s FOR UPDATE',(user['id'],))
        previous=conn.execute('SELECT id,service_id FROM tickets WHERE client_account_id=%s AND request_id=%s',
                              (user['id'],data.request_id)).fetchone()
        if previous:
            if previous['service_id']!=data.service_id:
                raise HTTPException(409,'Pedido já utilizado para outro serviço.')
            return serialize(conn,ticket_row(conn,previous['id']))
        service=service_context(conn,data.service_id,lock=True)
        require_grant(conn,user['id'],service['unit_id'])
        if conn.execute("SELECT 1 FROM tickets WHERE client_account_id=%s AND service_id=%s AND status IN ('pending','waiting','active')",
                        (user['id'],data.service_id)).fetchone():
            raise HTTPException(409,'Você já possui uma senha aberta para este serviço.')
        row=conn.execute('INSERT INTO tickets(queue_id,service_id,customer_name,service_name,is_priority,status,client_account_id,request_id,waiting_since,order_key,source) '
            "VALUES (%s,%s,%s,%s,false,'pending',%s,%s,NULL,0,'client') RETURNING id",
            (service['queue_id'],data.service_id,user['name'],service['name'],user['id'],data.request_id)).fetchone()
        row=ticket_row(conn,row['id'])
        record(conn,row,user['id'],'TICKET_CREATED')
        return serialize(conn,row)


def client_list(user,limit=25,offset=0,status=None):
    with database() as conn:
        conditions='client_account_id=%s'
        args=[user['id']]
        if status=='active':
            conditions+=" AND status IN ('pending','waiting','active')"
        elif status=='history':
            conditions+=" AND status IN ('finished','cancelled')"
        total=conn.execute('SELECT count(*) AS n FROM tickets WHERE '+conditions,args).fetchone()['n']
        rows=conn.execute('SELECT id FROM tickets WHERE '+conditions+' ORDER BY id DESC LIMIT %s OFFSET %s',args+[limit,offset]).fetchall()
        return {'items':[serialize(conn,ticket_row(conn,row['id'])) for row in rows],'total':total,'limit':limit,'offset':offset}


def manual_create(data,user):
    if bool(data.customer_email)==bool(data.customer_name):
        raise HTTPException(422,'Informe e-mail ou nome para atendimento sem conta.')
    with database() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(user['id']+str(data.request_id),))
        previous=conn.execute('SELECT * FROM operation_requests WHERE account_id=%s AND request_id=%s',
                              (user['id'],data.request_id)).fetchone()
        if previous:
            if previous['service_id']!=data.service_id:
                raise HTTPException(409,'Pedido já usado em outro serviço.')
            scope(conn,user,data.service_id,('admin','reception'))
            return serialize(conn,ticket_row(conn,previous['ticket_id']))
        customer=None
        if data.customer_email:
            customer=conn.execute('SELECT a.id,a.name FROM accounts a JOIN client_profiles p ON p.account_id=a.id '
                'WHERE a.email=%s AND a.is_active AND a.email_verified_at IS NOT NULL FOR UPDATE OF a',
                (email(data.customer_email),)).fetchone()
            if not customer:
                raise HTTPException(422,'Solicite ao cliente o autocadastro e a confirmação do e-mail.')
        service,_=scope(conn,user,data.service_id,('admin','reception'),lock=True)
        existing=conn.execute("SELECT id,status FROM tickets WHERE client_account_id=%s AND service_id=%s AND status IN ('pending','waiting','active')",
                              (customer['id'] if customer else None,data.service_id)).fetchone()
        if existing and existing['status']!='pending':
            raise HTTPException(409,'Cliente já possui senha em espera ou atendimento neste serviço.')
        order_key=conn.execute('SELECT COALESCE(max(order_key),0)+1 AS value FROM tickets WHERE queue_id=%s',(service['queue_id'],)).fetchone()['value']
        if existing:
            row=conn.execute("UPDATE tickets SET status='waiting',confirmed_at=clock_timestamp(),confirmed_by=%s,waiting_since=clock_timestamp(),"
                'is_priority=%s,order_key=%s,version=version+1 WHERE id=%s RETURNING id',
                (user['id'],data.is_priority,order_key,existing['id'])).fetchone()
        else:
            row=conn.execute('INSERT INTO tickets(queue_id,service_id,customer_name,service_name,is_priority,client_account_id,confirmed_at,confirmed_by,waiting_since,order_key,source) '
                "VALUES (%s,%s,%s,%s,%s,%s,clock_timestamp(),%s,clock_timestamp(),%s,'reception') RETURNING id",
                (service['queue_id'],data.service_id,customer['name'] if customer else data.customer_name,service['name'],data.is_priority,
                 customer['id'] if customer else None,user['id'],order_key)).fetchone()
        conn.execute('INSERT INTO operation_requests VALUES (%s,%s,%s,%s)',(user['id'],data.request_id,data.service_id,row['id']))
        row=ticket_row(conn,row['id'])
        record(conn,row,user['id'],'TICKET_CONFIRMED')
        return serialize(conn,row)


def confirm(ticket_id,data,user):
    with database() as conn:
        row=ticket_row(conn,ticket_id)
        scope(conn,user,row['service_id'],('admin','reception'),lock=True)
        row=ticket_row(conn,ticket_id)
        if row['status']=='pending':
            key=conn.execute('SELECT COALESCE(max(order_key),0)+1 AS value FROM tickets WHERE queue_id=%s',(row['queue_id'],)).fetchone()['value']
            conn.execute("UPDATE tickets SET status='waiting',confirmed_at=clock_timestamp(),confirmed_by=%s,waiting_since=clock_timestamp(),"
                'is_priority=%s,order_key=%s,version=version+1 WHERE id=%s',(user['id'],data.is_priority,key,ticket_id))
            row=ticket_row(conn,ticket_id)
            record(conn,row,user['id'],'TICKET_CONFIRMED')
        elif row['status'] not in ('waiting','active','finished'):
            raise HTTPException(409,'Esta senha não pode ser confirmada.')
        return serialize(conn,row)


def operations_units(user):
    with database() as conn:
        units=conn.execute('SELECT DISTINCT u.* FROM units u JOIN companies c ON c.id=u.company_id '
            'LEFT JOIN company_memberships cm ON cm.company_id=c.id AND cm.account_id=%s '
            'LEFT JOIN unit_memberships um ON um.unit_id=u.id AND um.account_id=%s '
            'WHERE u.is_active AND c.is_active AND (cm.account_id IS NOT NULL OR um.account_id IS NOT NULL) ORDER BY u.name',
            (user['id'],user['id'])).fetchall()
        service_rows=[]
        resources=[]
        for unit in units:
            permission=require_unit(conn,user,unit['id'])
            professional=not permission['company_role'] and permission['role']=='professional'
            service_rows.extend(conn.execute('SELECT s.* FROM unit_services s WHERE s.unit_id=%s AND s.is_active '+
                ('AND EXISTS(SELECT 1 FROM resource_services rs JOIN resources r ON r.id=rs.resource_id WHERE rs.service_id=s.id AND r.account_id=%s AND r.is_active)' if professional else '')+
                ' ORDER BY s.name',([unit['id'],user['id']] if professional else [unit['id']])).fetchall())
            resources.extend(conn.execute('SELECT r.*,COALESCE((SELECT jsonb_agg(rs.service_id) FROM resource_services rs WHERE rs.resource_id=r.id),\'[]\'::jsonb) AS service_ids '
                'FROM resources r WHERE r.unit_id=%s AND r.is_active'+(' AND r.account_id=%s' if professional else ''),
                ([unit['id'],user['id']] if professional else [unit['id']])).fetchall())
        return {'units':units,'services':service_rows,'resources':resources}


def state(service_id,user):
    with database() as conn:
        service,unit=scope(conn,user,service_id)
        role='admin' if unit['company_role'] else unit['role']
        rows=conn.execute("SELECT id,status FROM tickets WHERE service_id=%s AND status IN ('pending','waiting','active') "
                          'ORDER BY is_priority DESC,order_key,id',(service_id,)).fetchall()
        result={key:[] for key in ('pending','waiting','active')}
        for row in rows:
            if row['status']=='pending' and role=='professional':
                continue
            result[row['status']].append(serialize(conn,ticket_row(conn,row['id'])))
        result['permissions']={key:role in roles for key,roles in {'issue':('admin','reception'),'confirm':('admin','reception'),
            'call':('admin','professional'),'finish':('admin','professional'),'manage':('admin',)}.items()}
        result['version']=service['queue_version']
        return result
