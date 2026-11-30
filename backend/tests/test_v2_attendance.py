from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import psycopg
from fastapi.testclient import TestClient
from fastapi import HTTPException
from app.main import app
from app.v2.attendance import call_next,finish,NextInput
from v2_helpers import graph,auth


def test_two_professionals_share_queue_and_finish_preserves_other(v2db):
    graph(v2db)
    with TestClient(app) as client:
        reception=auth(client,'reception')
        for name in ('One','Two','Three'):
            assert client.post('/api/v2/operations/tickets',headers=reception,json={
                'service_id':'s','customer_name':name,'request_id':str(uuid4())}).status_code==201
    users=[{'id':name,'context':'operator','is_platform':False} for name in ('professional','professional2')]
    with ThreadPoolExecutor(max_workers=2) as pool:
        calls=list(pool.map(lambda user:call_next(NextInput(service_id='s'),user),users))
    ids=[call['called_ticket']['id'] for call in calls]
    assert len(set(ids))==2
    assert len(calls[-1]['active']) in (1,2)
    result=finish(ids[0],users[0])
    assert [row['id'] for row in result['active']]==[ids[1]]
    assert result['waiting'][0]['customer_name']=='Three'
    with TestClient(app) as client:
        professional=auth(client,'professional')
        assert client.post(f'/api/v2/operations/tickets/{ids[1]}/finish',headers=professional).status_code==403
        assert len(client.get('/api/v2/operations/state',headers=professional,params={'service_id':'s'}).json()['active'])==1


def test_one_person_cannot_be_active_in_two_units(v2db):
    graph(v2db)
    with psycopg.connect(v2db) as conn:
        conn.execute("INSERT INTO unit_memberships VALUES ('professional','u2','professional')")
        conn.execute("INSERT INTO resources VALUES ('second-resource','professional','u2','Same person',true,false)")
        conn.execute("INSERT INTO resource_services VALUES ('second-resource','s2')")
        conn.execute("INSERT INTO tickets(queue_id,service_id,customer_name,service_name,is_priority,order_key) VALUES ('qs','s','One','s',false,1),('qs2','s2','Two','s2',false,1)")
    user={'id':'professional','context':'operator','is_platform':False}
    def call(service):
        try:
            call_next(NextInput(service_id=service),user)
            return 200
        except HTTPException as error:
            return error.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(call,('s','s2')))==[200,409]
