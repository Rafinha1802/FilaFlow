import re
from uuid import uuid4
from fastapi import HTTPException
from app.core.config import get_database_url
from app.core.database import connection


def uid():
    return str(uuid4())


def database():
    url = get_database_url()
    if not url:
        raise HTTPException(503, 'Esta operação exige PostgreSQL configurado.')
    return connection(url)


def email(value):
    value = value.strip().lower()
    if len(value) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
        raise HTTPException(422, 'E-mail inválido.')
    return value


def require_company(conn, user, company_id, owner=False):
    if user.get('is_platform'):
        raise HTTPException(403, 'Use as operações da plataforma para provisionamento.')
    row = conn.execute('SELECT m.role FROM company_memberships m JOIN companies c ON c.id=m.company_id '
                       'WHERE m.account_id=%s AND m.company_id=%s AND c.is_active FOR SHARE OF m,c',
                       (user['id'],company_id)).fetchone()
    if not row or (owner and row['role'] != 'owner'):
        raise HTTPException(403, 'Acesso administrativo não permitido.')
    return row


def require_unit(conn, user, unit_id, roles=()):
    row = conn.execute('SELECT u.*,m.role AS company_role,um.role FROM units u JOIN companies c ON c.id=u.company_id '
        'LEFT JOIN company_memberships m ON m.company_id=c.id AND m.account_id=%s '
        'LEFT JOIN unit_memberships um ON um.unit_id=u.id AND um.account_id=%s '
        'WHERE u.id=%s AND u.is_active AND c.is_active', (user['id'],user['id'],unit_id)).fetchone()
    if not row or not (row['company_role'] or (row['role'] and (not roles or row['role'] in roles))):
        raise HTTPException(403, 'Acesso à unidade não permitido.')
    return row
