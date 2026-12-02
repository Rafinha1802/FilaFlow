"""Conflicts notify each unit without revealing the other company's activity."""
from app.services.conflicts import sync_conflict_alerts
from app.services.forecast import refresh_forecasts_after_mutation
from app.v2.events import read_events
from tests.test_ml_postgres import seed,connect


def test_conflict_alerts_persist_deduplicate_and_isolate(v2db):
    with connect(v2db) as conn:
        seed(conn)
        for account,company in (('owner','c'),('other-owner','other-c')):
            conn.execute("INSERT INTO accounts(id,email,name,is_active,password_hash) VALUES (%s,%s,'Fixture',true,'fixture-only')",
                         (account,account+'@example.invalid'))
            conn.execute("INSERT INTO company_memberships(account_id,company_id,role) VALUES (%s,%s,'owner')",
                         (account,company))
        refresh_forecasts_after_mutation(conn,'q','test')
        refresh_forecasts_after_mutation(conn,'other-q','test')
    assert sync_conflict_alerts()==4
    assert sync_conflict_alerts()==0
    with connect(v2db) as conn:
        notifications=conn.execute("SELECT * FROM notifications WHERE account_id='owner'").fetchall()
        assert len(notifications)==2
        assert all(row['unit_id']=='u' and 'other-c' not in row['message'] for row in notifications)
        assert conn.execute("SELECT count(*) AS n FROM notifications WHERE account_id='customer'").fetchone()['n']==2
    events=read_events({'id':'owner','context':'operator'})
    assert len(events['items'])==2
    assert all(event['queue_id']=='q' for event in events['items'])
