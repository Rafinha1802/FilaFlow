"""Upgrade a nonempty old schema without touching public or inferring ownership."""
from pathlib import Path
from uuid import uuid4
import psycopg
from psycopg.conninfo import make_conninfo


def test_upgrade_preserves_old_tickets_and_marks_active_reconciliation(v2db):
    schema='test_upgrade_'+uuid4().hex
    files=sorted((Path(__file__).parents[1]/'migrations').glob('[0-9]*.sql'))
    with psycopg.connect(v2db,autocommit=True) as admin:
        admin.execute(f'CREATE SCHEMA {schema}')
        try:
            with psycopg.connect(make_conninfo(v2db,options=f'-c search_path={schema}'),autocommit=True) as conn:
                for file in files:
                    if int(file.name[:3])>5:
                        continue
                    conn.execute(file.read_text(encoding='utf-8-sig'))
                    if file.name.startswith('002'):
                        conn.execute("INSERT INTO queues VALUES ('old','Same displayed name','Old unit','Legacy professional','Room','Old service')")
                        conn.execute("INSERT INTO tickets(id,queue_id,customer_name,service_name,is_priority,status,called_at) VALUES(900,'old','Fictitious','Old service',false,'active',now())")
                        conn.execute("INSERT INTO tickets(id,queue_id,customer_name,service_name,is_priority,status) VALUES(901,'old','Fictitious','Old service',true,'waiting')")
                for file in files:
                    if int(file.name[:3])>5:
                        conn.execute(file.read_text(encoding='utf-8-sig'))
                rows=conn.execute('SELECT id,status,needs_resource_reconciliation,resource_id FROM tickets ORDER BY id').fetchall()
                assert rows==[(900,'active',True,None),(901,'waiting',False,None)]
                assert conn.execute('SELECT count(*) FROM company_memberships').fetchone()[0]==0
                assert conn.execute('SELECT service_id FROM queues WHERE id=\'old\'').fetchone()[0]=='legacy:old'
        finally:
            admin.execute(f'DROP SCHEMA {schema} CASCADE')
