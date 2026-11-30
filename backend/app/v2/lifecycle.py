"""Owner-authorized cancellation, approval-based single-place swaps and ratings."""
from fastapi import HTTPException
from pydantic import Field
from app.v2.identity import Input
from app.v2.common import database
from app.v2.tickets import ticket_row,serialize,service_context,scope
from app.v2.events import record


class RatingInput(Input):
    stars: int=Field(ge=1,le=5,strict=True)


def owned(conn,ticket_id,user,lock=True):
    row=ticket_row(conn,ticket_id)
    if row['client_account_id']!=user['id']:
        raise HTTPException(404,'Senha não encontrada.')
    if lock:
        # Historical ownership survives service deactivation and credential expiry.
        conn.execute('SELECT id FROM queues WHERE id=%s FOR UPDATE',(row['queue_id'],))
        row=ticket_row(conn,ticket_id)
    return row


def cancel(ticket_id,user):
    with database() as conn:
        row=owned(conn,ticket_id,user)
        if row['status']=='cancelled':
            return serialize(conn,row)
        if row['status'] not in ('pending','waiting'):
            raise HTTPException(409,'Somente senhas pendentes ou em espera podem ser canceladas.')
        conn.execute("UPDATE tickets SET status='cancelled',cancelled_at=clock_timestamp(),cancelled_by=%s,version=version+1 WHERE id=%s",(user['id'],ticket_id))
        conn.execute("UPDATE postponement_requests SET status='denied',decided_at=clock_timestamp(),decided_by=%s WHERE ticket_id=%s AND status='pending'",(user['id'],ticket_id))
        row=ticket_row(conn,ticket_id)
        record(conn,row,user['id'],'TICKET_CANCELLED')
        return serialize(conn,row)


def postpone(ticket_id,user):
    with database() as conn:
        row=owned(conn,ticket_id,user)
        if row['status']!='waiting':
            raise HTTPException(409,'Solicite adiamento somente de uma senha em espera.')
        previous=conn.execute("SELECT * FROM postponement_requests WHERE ticket_id=%s AND status='pending'",(ticket_id,)).fetchone()
        if previous:
            return previous
        result=conn.execute('INSERT INTO postponement_requests(ticket_id,account_id) VALUES (%s,%s) RETURNING *',(ticket_id,user['id'])).fetchone()
        record(conn,row,user['id'],'POSTPONEMENT_REQUESTED')
        return result


def decide(request_id,user,approve):
    with database() as conn:
        request=conn.execute('SELECT * FROM postponement_requests WHERE id=%s',(request_id,)).fetchone()
        if not request:
            raise HTTPException(404,'Pedido não encontrado.')
        row=ticket_row(conn,request['ticket_id'])
        scope(conn,user,row['service_id'],('admin','reception'),lock=True)
        request=conn.execute('SELECT * FROM postponement_requests WHERE id=%s FOR UPDATE',(request_id,)).fetchone()
        expected='approved' if approve else 'denied'
        if request['status']!='pending':
            if request['status']!=expected:
                raise HTTPException(409,'Pedido já recebeu outra decisão.')
            return {'request':request,'ticket':serialize(conn,ticket_row(conn,row['id']))}
        row=ticket_row(conn,row['id'])
        swapped=None
        if approve:
            if row['status']!='waiting':
                raise HTTPException(409,'Senha não está mais em espera.')
            swapped=conn.execute("SELECT id,order_key FROM tickets WHERE queue_id=%s AND status='waiting' AND is_priority=%s "
                'AND (order_key,id)>(%s,%s) ORDER BY order_key,id LIMIT 1 FOR UPDATE',
                (row['queue_id'],row['is_priority'],row['order_key'],row['id'])).fetchone()
            if not swapped:
                raise HTTPException(409,'Não há próxima posição da mesma prioridade para ceder.')
            conn.execute('UPDATE tickets SET order_key=%s,version=version+1 WHERE id=%s',(swapped['order_key'],row['id']))
            conn.execute('UPDATE tickets SET order_key=%s,version=version+1 WHERE id=%s',(row['order_key'],swapped['id']))
        request=conn.execute('UPDATE postponement_requests SET status=%s,decided_at=clock_timestamp(),decided_by=%s,swapped_ticket_id=%s '
                             'WHERE id=%s RETURNING *',(expected,user['id'],swapped['id'] if swapped else None,request_id)).fetchone()
        row=ticket_row(conn,row['id'])
        record(conn,row,user['id'],'POSTPONEMENT_APPROVED' if approve else 'POSTPONEMENT_DENIED')
        if swapped:
            record(conn,ticket_row(conn,swapped['id']),user['id'],'QUEUE_POSITION_CHANGED')
        return {'request':request,'ticket':serialize(conn,row)}


def rate(ticket_id,data,user):
    with database() as conn:
        row=owned(conn,ticket_id,user)
        if row['status']!='finished':
            raise HTTPException(409,'Avalie somente atendimentos concluídos.')
        previous=conn.execute('SELECT * FROM ticket_ratings WHERE ticket_id=%s FOR UPDATE',(ticket_id,)).fetchone()
        if previous and not conn.execute("SELECT 1 FROM ticket_ratings WHERE ticket_id=%s AND created_at>clock_timestamp()-interval '24 hours'",(ticket_id,)).fetchone():
            raise HTTPException(409,'O prazo para editar a avaliação terminou.')
        result=conn.execute('INSERT INTO ticket_ratings(ticket_id,account_id,stars) VALUES (%s,%s,%s) '
            'ON CONFLICT(ticket_id) DO UPDATE SET stars=excluded.stars,updated_at=clock_timestamp() RETURNING *',
            (ticket_id,user['id'],data.stars)).fetchone()
        return result


def inbox(user,limit=25,offset=0):
    with database() as conn:
        # A revoked operational membership must also revoke old unit notifications.
        predicate='n.account_id=%s AND ('
        params=[user['id']]
        if user['context']=='client':
            predicate+='t.client_account_id=%s)'
            params.append(user['id'])
        else:
            predicate+='EXISTS(SELECT 1 FROM unit_memberships m WHERE m.account_id=%s AND m.unit_id=n.unit_id) OR '
            predicate+='EXISTS(SELECT 1 FROM company_memberships cm JOIN units u ON u.company_id=cm.company_id WHERE cm.account_id=%s AND u.id=n.unit_id))'
            params.extend([user['id'],user['id']])
        total=conn.execute('SELECT count(*) AS n FROM notifications n JOIN tickets t ON t.id=n.ticket_id WHERE '+predicate,params).fetchone()['n']
        rows=conn.execute('SELECT n.* FROM notifications n JOIN tickets t ON t.id=n.ticket_id WHERE '+predicate+
            ' ORDER BY n.id DESC LIMIT %s OFFSET %s',params+[limit,offset]).fetchall()
        return {'items':rows,'total':total,'limit':limit,'offset':offset}


def read_notification(notification_id,user):
    with database() as conn:
        row=conn.execute('SELECT * FROM notifications WHERE id=%s AND account_id=%s',(notification_id,user['id'])).fetchone()
        if not row:
            raise HTTPException(404,'Notificação não encontrada.')
        if user['context']=='operator':
            from app.v2.common import require_unit
            require_unit(conn,user,row['unit_id'])
        elif not conn.execute('SELECT 1 FROM tickets WHERE id=%s AND client_account_id=%s',(row['ticket_id'],user['id'])).fetchone():
            raise HTTPException(404,'Notificação não encontrada.')
        return conn.execute('UPDATE notifications SET read_at=COALESCE(read_at,clock_timestamp()) WHERE id=%s RETURNING *',(notification_id,)).fetchone()
