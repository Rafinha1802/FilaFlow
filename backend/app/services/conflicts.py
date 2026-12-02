"""Persistent conflict warnings without disclosure of another company's care."""
from app.v2.common import database
from app.services.forecast import build_forecasts


def sync_conflict_alerts():
    with database() as conn:
        if not conn.execute("SELECT to_regclass('forecast_conflict_alerts') AS ok").fetchone()['ok']:
            return 0
        if not conn.execute('SELECT pg_try_advisory_xact_lock(7491201) AS acquired').fetchone()['acquired']:
            return 0
        clients=conn.execute("""SELECT t.client_account_id AS account_id FROM tickets t
            LEFT JOIN forecast_conflict_checks c ON c.account_id=t.client_account_id
            WHERE t.client_account_id IS NOT NULL AND t.status IN ('waiting','active')
            GROUP BY t.client_account_id,c.checked_at
            HAVING count(*)>1 ORDER BY c.checked_at NULLS FIRST,t.client_account_id LIMIT 100""").fetchall()
        sent=0
        for client in clients:
            account=client['account_id']
            conn.execute('INSERT INTO forecast_conflict_checks VALUES (%s,clock_timestamp()) '
                         'ON CONFLICT(account_id) DO UPDATE SET checked_at=excluded.checked_at',(account,))
            for conflict in build_forecasts(conn,account)['conflicts']:
                first,second=sorted(conflict['ticket_ids'])
                new=conn.execute("""INSERT INTO forecast_conflict_alerts VALUES (%s,%s,%s,clock_timestamp())
                    ON CONFLICT(account_id,first_ticket,second_ticket) DO UPDATE SET notified_at=excluded.notified_at
                    WHERE forecast_conflict_alerts.notified_at < clock_timestamp()-interval '20 minutes'
                    RETURNING first_ticket""",(account,first,second)).fetchone()
                if not new:
                    continue
                for ticket_id in (first,second):
                    ticket=conn.execute('SELECT t.queue_id,s.unit_id,u.company_id FROM tickets t '
                        'JOIN unit_services s ON s.id=t.service_id JOIN units u ON u.id=s.unit_id WHERE t.id=%s',(ticket_id,)).fetchone()
                    conn.execute('SELECT pg_advisory_xact_lock(748219031)')
                    event=conn.execute("INSERT INTO event_outbox(account_id,unit_id,queue_id,ticket_id,event_type) "
                        "VALUES (%s,%s,%s,%s,'POSSIBLE_CONFLICT') RETURNING id",
                        (account,ticket['unit_id'],ticket['queue_id'],ticket_id)).fetchone()
                    recipients={account}
                    recipients.update(row['account_id'] for row in conn.execute("""SELECT m.account_id
                        FROM unit_memberships m WHERE m.unit_id=%s AND (m.role IN ('admin','reception') OR
                        EXISTS(SELECT 1 FROM professional_queues pq WHERE pq.account_id=m.account_id AND pq.queue_id=%s))
                        UNION SELECT cm.account_id FROM company_memberships cm WHERE cm.company_id=%s""",
                        (ticket['unit_id'],ticket['queue_id'],ticket['company_id'])).fetchall())
                    for recipient in recipients:
                        conn.execute("""INSERT INTO notifications(account_id,ticket_id,unit_id,event_id,kind,title,message)
                            VALUES (%s,%s,%s,%s,'POSSIBLE_CONFLICT','Possível conflito de previsões',
                            'Esta senha pode conflitar com outro atendimento. Converse com a recepção para revisar a ordem.')
                            ON CONFLICT DO NOTHING""",(recipient,ticket_id,ticket['unit_id'],event['id']))
                    sent+=1
        return sent
