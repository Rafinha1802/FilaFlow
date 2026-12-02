import psycopg
import pytest


def test_schema_constraints_and_transaction_rollback(v2db):
    with psycopg.connect(v2db) as conn:
        conn.execute("INSERT INTO companies(id,name) VALUES ('c','Company')")
        conn.execute("INSERT INTO units(id,company_name,name,company_id) VALUES ('u','Company','Unit','c')")
        conn.execute("INSERT INTO unit_services(id,unit_id,name) VALUES ('s','u','Service')")
        conn.execute("INSERT INTO queues VALUES ('q','Company','Unit','Professional','Room','Service','s')")
    with pytest.raises(psycopg.errors.UniqueViolation):
        with psycopg.connect(v2db) as conn:
            conn.execute("INSERT INTO queues VALUES ('q2','Company','Unit','Professional','Room','Service','s')")
    with psycopg.connect(v2db) as conn:
        assert conn.execute('SELECT count(*) FROM queues').fetchone()[0] == 1
