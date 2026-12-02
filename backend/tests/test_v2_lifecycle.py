from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.v2 import lifecycle,tickets,attendance
from v2_helpers import graph,auth


def actor(name):
    return {'id':name,'context':'client' if name in ('customer','other') else 'operator','is_platform':False}


def test_each_approval_moves_one_place_and_replay_is_idempotent(v2db):
    graph(v2db)
    reception=actor('reception')
    rows=[]
    for customer in ('customer','other',None):
        rows.append(tickets.manual_create(tickets.ManualInput(service_id='s',request_id=uuid4(),is_priority=True,
            **({'customer_email':customer+'@example.test'} if customer else {'customer_name':'Third'})),reception))
    first=rows[0]['id']
    before=tickets.state('s',reception)['waiting']
    requested=lifecycle.postpone(first,actor('customer'))
    assert lifecycle.postpone(first,actor('customer'))['id']==requested['id']
    assert [row['id'] for row in tickets.state('s',reception)['waiting']]==[row['id'] for row in before]
    lifecycle.decide(requested['id'],reception,True)
    lifecycle.decide(requested['id'],reception,True)
    assert [row['id'] for row in tickets.state('s',reception)['waiting']]==[rows[1]['id'],first,rows[2]['id']]
    second=lifecycle.postpone(first,actor('customer'))
    lifecycle.decide(second['id'],reception,True)
    after=tickets.state('s',reception)['waiting']
    assert [row['id'] for row in after]==[rows[1]['id'],rows[2]['id'],first]
    assert after[-1]['is_priority'] and after[-1]['waiting_since']==before[0]['waiting_since']
    called=attendance.call_next(attendance.NextInput(service_id='s'),actor('professional'))['called_ticket']
    attendance.finish(called['id'],actor('professional'))
    rated=lifecycle.rate(called['id'],lifecycle.RatingInput(stars=4),actor('other'))
    assert rated['stars']==4
    with TestClient(app) as client:
        other=auth(client,'other')
        inbox=client.get('/api/v2/client/notifications',headers=other)
        assert inbox.status_code==200
        assert inbox.json()['total']>=2
        assert client.put(f'/api/v2/client/tickets/{called["id"]}/rating',headers=other,json={'stars':5}).status_code==200


def test_cancel_race_with_call_has_one_outcome(v2db):
    graph(v2db)
    ticket=tickets.manual_create(tickets.ManualInput(service_id='s',customer_email='customer@example.test',request_id=uuid4()),actor('reception'))
    def cancel():
        try:
            return lifecycle.cancel(ticket['id'],actor('customer'))['status']
        except HTTPException as error:
            return error.status_code
    def call():
        return attendance.call_next(attendance.NextInput(service_id='s'),actor('professional'))['called_ticket']
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(cancel)
        b=pool.submit(call)
        outcome,called=a.result(),b.result()
    assert (outcome=='cancelled' and called is None) or (outcome==409 and called['id']==ticket['id'])
    assert tickets.client_list(actor('other'))['items']==[]
