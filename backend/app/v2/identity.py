"""Multi-context identity with single-use email credentials and session revocation."""
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from psycopg.types.json import Jsonb
from app.services.auth import password_hasher, dummy_hash, database_signing_key
from app.v2.common import database, email, uid

bearer = HTTPBearer(auto_error=False)
ISSUER = 'temfyla-v2'


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Registration(Input):
    name: str = Field(min_length=2,max_length=150)
    email: str = Field(min_length=3,max_length=254)
    password: SecretStr = Field(min_length=10,max_length=1024)


class Login(Input):
    email: str
    password: SecretStr
    context: str = 'client'


class EmailInput(Input):
    email: str


class TokenInput(Input):
    token: str = Field(min_length=20,max_length=256)


class Reset(TokenInput):
    password: SecretStr = Field(min_length=10,max_length=1024)


class Accept(TokenInput):
    password: SecretStr | None = Field(default=None,min_length=10,max_length=1024)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def public_user(conn, account):
    contexts = []
    if conn.execute('SELECT 1 FROM client_profiles WHERE account_id=%s',(account['id'],)).fetchone():
        contexts.append('client')
    if conn.execute('SELECT 1 FROM company_memberships m JOIN companies c ON c.id=m.company_id '
        'WHERE m.account_id=%s AND c.is_active UNION ALL '
        'SELECT 1 FROM unit_memberships m JOIN units u ON u.id=m.unit_id JOIN companies c ON c.id=u.company_id '
        'WHERE m.account_id=%s AND u.is_active AND c.is_active LIMIT 1',(account['id'],account['id'])).fetchone():
        contexts.append('operator')
    if account['is_platform']:
        contexts.append('platform')
    return {'id':account['id'],'email':account['email'],'name':account['name'],'contexts':contexts}


def authenticate(token):
    try:
        claims=jwt.decode(token,database_signing_key(),algorithms=['HS256'],issuer=ISSUER,
                          options={'require':['sub','exp','iat','iss','ver','context']})
    except jwt.InvalidTokenError:
        raise HTTPException(401,'Sessão inválida.') from None
    with database() as conn:
        account=conn.execute('SELECT * FROM accounts WHERE id=%s AND is_active AND email_verified_at IS NOT NULL',
                             (claims['sub'],)).fetchone()
        if not account or account['token_version'] != claims['ver']:
            raise HTTPException(401,'Sessão revogada.')
        user=public_user(conn,account)
        if claims['context'] not in user['contexts']:
            raise HTTPException(403,'Contexto de acesso indisponível.')
        return {**user,'is_platform':account['is_platform'],'context':claims['context']}


def current_user(credentials: HTTPAuthorizationCredentials | None=Depends(bearer)):
    if not credentials:
        raise HTTPException(401,'Autenticação necessária.')
    return authenticate(credentials.credentials)


def client_user(user=Depends(current_user)):
    if user['context'] != 'client':
        raise HTTPException(403,'Use o contexto de cliente.')
    return user


def operator_user(user=Depends(current_user)):
    if user['context'] != 'operator':
        raise HTTPException(403,'Use o contexto operacional.')
    return user


def platform_user(user=Depends(current_user)):
    if user['context'] != 'platform' or not user['is_platform']:
        raise HTTPException(403,'Acesso restrito à plataforma.')
    return user


def create_email_token(conn,purpose,recipient,*,account_id=None,name='',company_id=None,unit_id=None,role=None,service_ids=None):
    token=secrets.token_urlsafe(32)
    conn.execute('INSERT INTO identity_tokens(id,token_hash,purpose,email,account_id,name,company_id,unit_id,role,service_ids,expires_at) '
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now()+interval '24 hours')",
        (uid(),digest(token),purpose,recipient,account_id,name,company_id,unit_id,role,Jsonb(service_ids or [])))
    route={'verify':'verificar','reset':'redefinir','invitation':'convite'}[purpose]
    url=os.getenv('PUBLIC_APP_URL','http://localhost:5174').rstrip('/')+'/app/'+route+'?token='+token
    conn.execute('INSERT INTO mail_outbox(recipient,subject,body) VALUES (%s,%s,%s)',
                 (recipient,'TemFyla: confirme seu acesso',url))


def rate_limit(kind,key,maximum=10):
    with database() as conn:
        attempt=conn.execute("INSERT INTO auth_attempts(key) VALUES (%s) ON CONFLICT(key) DO UPDATE SET "
            "attempts=CASE WHEN auth_attempts.period < now()-interval '1 minute' THEN 1 ELSE auth_attempts.attempts+1 END,"
            "period=CASE WHEN auth_attempts.period < now()-interval '1 minute' THEN now() ELSE auth_attempts.period END RETURNING attempts",
            (digest(kind+':'+key),)).fetchone()
    if attempt['attempts']>maximum:
        raise HTTPException(429,'Aguarde antes de tentar novamente.')


def register(data: Registration,request: Request):
    address=email(data.email)
    rate_limit('register',request.client.host if request.client else 'unknown',10)
    password_hash=password_hasher.hash(data.password.get_secret_value())
    with database() as conn:
        account=conn.execute('INSERT INTO accounts(id,email,name,password_hash) VALUES (%s,%s,%s,%s) '
            'ON CONFLICT(email) DO NOTHING RETURNING id',(uid(),address,data.name,password_hash)).fetchone()
        if account:
            conn.execute('INSERT INTO client_profiles(account_id,display_name) VALUES (%s,%s)',(account['id'],data.name))
            create_email_token(conn,'verify',address,account_id=account['id'])
        else:
            existing=conn.execute('SELECT id FROM accounts WHERE email=%s AND NOT is_active AND email_verified_at IS NULL',(address,)).fetchone()
            if existing:
                create_email_token(conn,'verify',address,account_id=existing['id'])
    return {'message':'Se o endereço estiver disponível, você receberá as instruções por e-mail.'}


def login(data,request: Request):
    address=email(data.email)
    with database() as conn:
        attempt=conn.execute("INSERT INTO auth_attempts(key) VALUES (%s) ON CONFLICT(key) DO UPDATE SET "
            "attempts=CASE WHEN auth_attempts.period < now()-interval '1 minute' THEN 1 ELSE auth_attempts.attempts+1 END,"
            "period=CASE WHEN auth_attempts.period < now()-interval '1 minute' THEN now() ELSE auth_attempts.period END RETURNING attempts",
            (digest(address+':'+(request.client.host if request.client else 'unknown')),)).fetchone()
    if attempt['attempts']>10:
        raise HTTPException(429,'Aguarde antes de tentar novamente.')
    with database() as conn:
        account=conn.execute('SELECT * FROM accounts WHERE email=%s',(address,)).fetchone()
        try:
            valid=password_hasher.verify(data.password.get_secret_value(),account['password_hash'] if account and account['password_hash'] else dummy_hash)
        except (ValueError,TypeError):
            valid=False
        if not valid or not account or not account['is_active'] or not account['email_verified_at']:
            raise HTTPException(401,'Credenciais inválidas ou endereço não confirmado.')
        user=public_user(conn,account)
        if data.context not in user['contexts']:
            raise HTTPException(403,'Contexto não autorizado.')
        now=datetime.now(timezone.utc)
        token=jwt.encode({'sub':account['id'],'ver':account['token_version'],'context':data.context,'iat':now,
                          'exp':now+timedelta(minutes=30),'iss':ISSUER},database_signing_key(),algorithm='HS256')
        return {'access_token':token,'token_type':'bearer','user':user}


def consume(conn,token,purpose):
    row=conn.execute('SELECT * FROM identity_tokens WHERE token_hash=%s AND purpose=%s '
                     'AND consumed_at IS NULL AND expires_at>clock_timestamp() FOR UPDATE',(digest(token),purpose)).fetchone()
    if not row:
        raise HTTPException(400,'Link inválido ou expirado.')
    conn.execute('UPDATE identity_tokens SET consumed_at=clock_timestamp() WHERE id=%s',(row['id'],))
    return row


def verify(data: TokenInput):
    with database() as conn:
        token=consume(conn,data.token,'verify')
        conn.execute('UPDATE accounts SET is_active=true,email_verified_at=now() WHERE id=%s',(token['account_id'],))
    return {'message':'E-mail confirmado. Entre com sua senha.'}


def forgot(data: EmailInput,request: Request):
    rate_limit('forgot',request.client.host if request.client else 'unknown',10)
    with database() as conn:
        account=conn.execute('SELECT id,email FROM accounts WHERE email=%s AND is_active',(email(data.email),)).fetchone()
        if account:
            create_email_token(conn,'reset',account['email'],account_id=account['id'])
    return {'message':'Se a conta existir, você receberá as instruções por e-mail.'}


def reset(data: Reset):
    encoded=password_hasher.hash(data.password.get_secret_value())
    with database() as conn:
        token=consume(conn,data.token,'reset')
        conn.execute('UPDATE accounts SET password_hash=%s,token_version=token_version+1 WHERE id=%s',
                     (encoded,token['account_id']))
    return {'message':'Senha redefinida. Entre novamente.'}


def accept(data,credentials):
    user=authenticate(credentials.credentials) if credentials else None
    with database() as conn:
        invitation=consume(conn,data.token,'invitation')
        # Serialize invitations and registration for the same identity.
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(invitation['email'],))
        account=conn.execute('SELECT * FROM accounts WHERE email=%s FOR UPDATE',(invitation['email'],)).fetchone()
        if account:
            if not user or user['id']!=account['id']:
                raise HTTPException(401,'Confirme seu e-mail e entre na conta destinatária para aceitar este convite. Use recuperação de senha se necessário.')
        else:
            if not data.password:
                raise HTTPException(422,'Defina uma senha para a nova conta.')
            account=conn.execute('INSERT INTO accounts(id,email,name,password_hash,is_active,email_verified_at) '
                'VALUES (%s,%s,%s,%s,true,now()) RETURNING *',
                (uid(),invitation['email'],invitation['name'],password_hasher.hash(data.password.get_secret_value()))).fetchone()
        if invitation['company_id']:
            company=conn.execute('SELECT id FROM companies WHERE id=%s AND is_active FOR SHARE',(invitation['company_id'],)).fetchone()
            if not company:
                raise HTTPException(409,'Empresa indisponível.')
            conn.execute('INSERT INTO company_memberships VALUES (%s,%s,%s) ON CONFLICT DO NOTHING',
                         (account['id'],company['id'],invitation['role']))
        if invitation['unit_id']:
            conn.execute('INSERT INTO unit_memberships VALUES (%s,%s,%s) ON CONFLICT(account_id,unit_id) DO UPDATE SET role=excluded.role',
                         (account['id'],invitation['unit_id'],invitation['role']))
            if invitation['role']=='professional':
                resource=conn.execute('INSERT INTO resources(id,account_id,unit_id,name) VALUES (%s,%s,%s,%s) '
                    'ON CONFLICT(account_id,unit_id) DO UPDATE SET is_active=true RETURNING id',
                    (uid(),account['id'],invitation['unit_id'],account['name'])).fetchone()
                for service_id in invitation['service_ids']:
                    conn.execute('INSERT INTO resource_services VALUES (%s,%s) ON CONFLICT DO NOTHING',(resource['id'],service_id))
                    conn.execute('INSERT INTO professional_queues SELECT %s,id FROM queues WHERE service_id=%s ON CONFLICT DO NOTHING',
                                 (account['id'],service_id))
    return {'message':'Convite aceito. Entre no contexto operacional.'}
