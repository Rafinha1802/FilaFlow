from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import psycopg
from fastapi.testclient import TestClient
from app.main import app
from app.v2.access import issue
from v2_helpers import graph,auth


def test_access_expiration_idempotency_and_same_ticket_at_reception(v2db):
    graph(v2db)
    with TestClient(app) as client:
        customer=auth(client,'customer')
        reception=auth(client,'reception')
        request={'service_id':'s','request_id':str(uuid4())}
        assert client.post('/api/v2/client/tickets',headers=customer,json=request).status_code==403
        user={'id':'reception','context':'operator','is_platform':False}
        with ThreadPoolExecutor(max_workers=2) as pool:
            emissions=list(pool.map(lambda _:issue('u',user),range(2)))
        assert emissions[0]==emissions[1]
        assert client.post('/api/v2/entry/resolve',headers=customer,json={'code':emissions[0]['code']}).status_code==200
        created=client.post('/api/v2/client/tickets',headers=customer,json=request)
        assert created.status_code==201,created.text
        ticket=created.json()
        assert ticket['status']=='pending'
        assert client.post('/api/v2/client/tickets',headers=customer,json=request).json()['id']==ticket['id']
        manual={'service_id':'s','customer_email':'customer@example.test','request_id':str(uuid4())}
        confirmed=client.post('/api/v2/operations/tickets',headers=reception,json=manual)
        assert confirmed.status_code==201,confirmed.text
        assert confirmed.json()['id']==ticket['id'] and confirmed.json()['status']=='waiting'
        assert client.post('/api/v2/operations/tickets',headers=reception,json=manual).json()['id']==ticket['id']
        assert client.get('/api/v2/operations/state',headers=reception,params={'service_id':'s2'}).status_code==403
        with psycopg.connect(v2db) as conn:
            conn.execute("UPDATE unit_access_codes SET expires_at=now()-interval '1 second',issued_at=now()-interval '25 hours'")
        assert client.post('/api/v2/entry/resolve',headers=customer,json={'code':emissions[0]['code']}).status_code==400
        assert len(client.get('/api/v2/client/tickets',headers=customer).json()['items'])==1
        other=auth(client,'other')
        assert client.get('/api/v2/client/tickets',headers=other).json()['items']==[]
        events=client.get('/api/v2/events',headers=customer).json()['items']
        assert [event['event_type'] for event in events]==['TICKET_CREATED','TICKET_CONFIRMED']
        assert client.get('/api/v2/events',headers=other).json()['items']==[]
