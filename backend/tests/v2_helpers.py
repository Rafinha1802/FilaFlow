import psycopg
from app.services.auth import password_hasher
from test_v2_identity import PASSWORD,headers


def graph(url):
    hashed=password_hasher.hash(PASSWORD)
    with psycopg.connect(url) as conn:
        for account in ('owner','reception','professional','professional2','customer','other'):
            conn.execute('INSERT INTO accounts(id,email,name,password_hash,is_active,email_verified_at) VALUES (%s,%s,%s,%s,true,now())',
                         (account,account+'@example.test',account,hashed))
        for customer in ('customer','other'):
            conn.execute('INSERT INTO client_profiles VALUES (%s,%s)',(customer,customer))
        for company,unit,service in (('c','u','s'),('c2','u2','s2')):
            conn.execute('INSERT INTO companies(id,name) VALUES (%s,%s)',(company,company))
            conn.execute('INSERT INTO units(id,name,company_name,company_id) VALUES (%s,%s,%s,%s)',(unit,unit,company,company))
            conn.execute('INSERT INTO unit_services(id,unit_id,name) VALUES (%s,%s,%s)',(service,unit,service))
            conn.execute('INSERT INTO queues(id,company_name,unit_name,attendant_name,room,service_name,service_id) '
                         'VALUES (%s,%s,%s,%s,%s,%s,%s)',('q'+service,company,unit,'Team','Room',service,service))
            conn.execute('INSERT INTO queue_units VALUES (%s,%s)',('q'+service,unit))
        conn.execute("INSERT INTO company_memberships VALUES ('owner','c','owner')")
        conn.execute("INSERT INTO unit_memberships VALUES ('reception','u','reception'),('professional','u','professional'),('professional2','u','professional')")
        for professional in ('professional','professional2'):
            conn.execute('INSERT INTO resources(id,account_id,unit_id,name) VALUES (%s,%s,%s,%s)',('r'+professional,professional,'u',professional))
            conn.execute('INSERT INTO resource_services VALUES (%s,%s)',('r'+professional,'s'))
            conn.execute('INSERT INTO professional_queues VALUES (%s,%s)',(professional,'qs'))


def auth(client,account,context=None):
    return headers(client,account+'@example.test',context or ('client' if account in ('customer','other') else 'operator'))
