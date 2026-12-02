import hmac
import hashlib
import os
from datetime import datetime,timedelta,timezone
from fastapi import HTTPException
from app.services.auth import database_signing_key
from app.v2.identity import Input,digest
from app.v2.common import database,uid,require_unit


class CodeInput(Input):
    code: str


def code_for(identifier):
    return hmac.new(database_signing_key().encode(),identifier.encode(),hashlib.sha256).hexdigest()[:20].upper()


def issue(unit_id,user):
    with database() as conn:
        require_unit(conn,user,unit_id,('admin','reception'))
        conn.execute('SELECT id FROM units WHERE id=%s FOR UPDATE',(unit_id,))
        active=conn.execute('SELECT * FROM unit_access_codes WHERE unit_id=%s AND expires_at>clock_timestamp() '
                             'ORDER BY expires_at DESC LIMIT 1',(unit_id,)).fetchone()
        if active and active['revoked_at']:
            raise HTTPException(409,'Emissão revogada. Aguarde o término da janela atual.')
        if not active:
            identifier=uid()
            active=conn.execute("INSERT INTO unit_access_codes(id,unit_id,code_hash,expires_at) VALUES (%s,%s,%s,clock_timestamp()+interval '24 hours') RETURNING *",
                                 (identifier,unit_id,digest(code_for(identifier)))).fetchone()
        code=code_for(active['id'])
        return {'code':code,'qr_url':os.getenv('PUBLIC_APP_URL','http://localhost:5174').rstrip('/')+'/app?code='+code,
                'expires_at':active['expires_at'],'unit_id':unit_id}


def resolve(data,user):
    normalized=data.code.strip().replace('-','').upper()
    if len(normalized)!=20:
        raise HTTPException(400,'Código inválido ou expirado.')
    with database() as conn:
        row=conn.execute('SELECT ac.id,ac.unit_id,ac.expires_at,u.name,u.company_id,c.name AS company_name '
            'FROM unit_access_codes ac JOIN units u ON u.id=ac.unit_id JOIN companies c ON c.id=u.company_id '
            'WHERE ac.code_hash=%s AND ac.expires_at>clock_timestamp() AND ac.revoked_at IS NULL AND u.is_active AND c.is_active '
            'FOR SHARE OF ac,u,c',(digest(normalized),)).fetchone()
        if not row:
            raise HTTPException(400,'Código inválido ou expirado.')
        conn.execute('INSERT INTO client_unit_access VALUES (%s,%s,%s) ON CONFLICT(account_id,unit_id) '
                     'DO UPDATE SET access_code_id=excluded.access_code_id',(user['id'],row['unit_id'],row['id']))
        services=conn.execute('SELECT * FROM unit_services WHERE unit_id=%s AND is_active ORDER BY name',(row['unit_id'],)).fetchall()
        return {'unit':{'id':row['unit_id'],'name':row['name'],'company_id':row['company_id'],'company_name':row['company_name']},
                'services':services,'expires_at':row['expires_at']}


def require_grant(conn,account_id,unit_id):
    if not conn.execute('SELECT 1 FROM client_unit_access g JOIN unit_access_codes ac ON ac.id=g.access_code_id '
        'WHERE g.account_id=%s AND g.unit_id=%s AND ac.revoked_at IS NULL AND ac.expires_at>clock_timestamp() FOR SHARE OF g,ac',
        (account_id,unit_id)).fetchone():
        raise HTTPException(403,'Informe uma credencial válida desta unidade antes de emitir.')


def services(user):
    with database() as conn:
        return {'services':conn.execute('SELECT s.*,u.name AS unit_name,c.name AS company_name,c.id AS company_id '
            'FROM unit_services s JOIN units u ON u.id=s.unit_id JOIN companies c ON c.id=u.company_id '
            'JOIN client_unit_access g ON g.unit_id=u.id JOIN unit_access_codes ac ON ac.id=g.access_code_id '
            'WHERE g.account_id=%s AND ac.revoked_at IS NULL AND ac.expires_at>clock_timestamp() '
            'AND s.is_active AND u.is_active AND c.is_active ORDER BY u.name,s.name',(user['id'],)).fetchall()}
