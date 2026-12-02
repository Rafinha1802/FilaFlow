"""Durable invalidation stream. Payloads contain identifiers, never customer PII."""
import asyncio
from fastapi import APIRouter,WebSocket,HTTPException,WebSocketDisconnect
from starlette.concurrency import run_in_threadpool
from app.v2.common import database
from app.v2.identity import authenticate

router=APIRouter()


def record(conn,ticket,actor,event_type):
    conn.execute('UPDATE queues SET version=version+1 WHERE id=%s',(ticket['queue_id'],))
    conn.execute('INSERT INTO ticket_events(ticket_id,actor_id,event_type) VALUES (%s,%s,%s)',
                 (ticket['id'],actor,event_type))
    if conn.execute("SELECT to_regclass('forecast_snapshots') AS relation").fetchone()['relation']:
        from app.services.forecast import refresh_forecasts_after_mutation
        refresh_forecasts_after_mutation(conn,ticket['queue_id'],event_type,ticket['id'])
    # A short commit-order gate prevents a poll cursor skipping a delayed lower ID.
    # Always acquire after the domain locks; no subsequent domain locks are allowed.
    conn.execute('SELECT pg_advisory_xact_lock(748219031)')
    event=conn.execute('INSERT INTO event_outbox(account_id,unit_id,queue_id,ticket_id,event_type) VALUES (%s,%s,%s,%s,%s) RETURNING id',
                 (ticket.get('client_account_id'),ticket['unit_id'],ticket['queue_id'],ticket['id'],event_type)).fetchone()
    if conn.execute("SELECT to_regclass('notifications') AS relation").fetchone()['relation']:
        recipients=set()
        if ticket.get('client_account_id'):
            recipients.add(ticket['client_account_id'])
        if event_type=='POSTPONEMENT_REQUESTED':
            recipients.update(row['account_id'] for row in conn.execute("SELECT account_id FROM unit_memberships WHERE unit_id=%s AND role IN ('admin','reception') "
                'UNION SELECT account_id FROM company_memberships WHERE company_id=%s',(ticket['unit_id'],ticket['company_id'])).fetchall())
        title={'TICKET_CALLED':'Sua senha foi chamada','TICKET_CONFIRMED':'Chegada confirmada','TICKET_FINISHED':'Atendimento concluído',
               'TICKET_CANCELLED':'Senha cancelada','POSTPONEMENT_REQUESTED':'Novo pedido de adiamento','POSTPONEMENT_APPROVED':'Adiamento aprovado',
               'POSTPONEMENT_DENIED':'Adiamento não aprovado'}.get(event_type,'Sua senha foi atualizada')
        for recipient in sorted(recipients):
            conn.execute('INSERT INTO notifications(account_id,ticket_id,unit_id,event_id,kind,title,message) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',
                (recipient,ticket['id'],ticket['unit_id'],event['id'],event_type,title,'Consulte o estado atual da senha no aplicativo.'))
    conn.execute("SELECT pg_notify('temfyla_events',%s)",(ticket['queue_id'],))


def read_events(user,after=0):
    with database() as conn:
        if user['context']=='client':
            rows=conn.execute('SELECT id,event_type,queue_id,ticket_id,created_at FROM event_outbox '
                             'WHERE id>%s AND account_id=%s ORDER BY id LIMIT 100',(after,user['id'])).fetchall()
        else:
            rows=conn.execute('SELECT e.id,e.event_type,e.queue_id,e.ticket_id,e.created_at FROM event_outbox e '
                'JOIN units u ON u.id=e.unit_id JOIN companies c ON c.id=u.company_id '
                'WHERE e.id>%s AND u.is_active AND c.is_active AND ('
                'EXISTS(SELECT 1 FROM company_memberships m WHERE m.company_id=c.id AND m.account_id=%s) OR '
                'EXISTS(SELECT 1 FROM unit_memberships m WHERE m.unit_id=u.id AND m.account_id=%s AND '
                "(m.role<>'professional' OR EXISTS(SELECT 1 FROM professional_queues pq WHERE pq.account_id=m.account_id AND pq.queue_id=e.queue_id)))) "
                'ORDER BY e.id LIMIT 100',(after,user['id'],user['id'])).fetchall()
        return {'items':rows,'cursor':rows[-1]['id'] if rows else after}


@router.websocket('/api/v2/ws')
async def socket_events(socket:WebSocket):
    await socket.accept()
    try:
        subscription=await asyncio.wait_for(socket.receive_json(),5)
        token=subscription.get('token')
        cursor=subscription.get('after',0)
        if not isinstance(token,str) or len(token)>4096 or type(cursor) is not int or cursor<0:
            await socket.close(code=1008)
            return
        await run_in_threadpool(authenticate,token)
        await socket.send_json({'type':'READY','cursor':cursor})
        while True:
            user=await run_in_threadpool(authenticate,token)
            result=await run_in_threadpool(read_events,user,cursor)
            for event in result['items']:
                await asyncio.wait_for(socket.send_json({'type':event['event_type'],'id':event['id'],
                    'ticket_id':event['ticket_id'],'queue_id':event['queue_id']}),2)
            cursor=result['cursor']
            try:
                message=await asyncio.wait_for(socket.receive_json(),1)
                if message.get('type')!='ping':
                    await socket.close(code=1008)
                    return
                await socket.send_json({'type':'pong'})
            except TimeoutError:
                pass
    except HTTPException as error:
        await socket.close(code=1008 if error.status_code in (401,403) else 1011)
    except (WebSocketDisconnect,RuntimeError,OSError,TimeoutError,ValueError,AttributeError):
        pass
