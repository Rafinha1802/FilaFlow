from urllib.parse import urlsplit,parse_qs
import psycopg
from fastapi.testclient import TestClient
from app.main import app
from app.services.auth import password_hasher

PASSWORD='Test-password-123'


def mail_token(url,recipient):
    with psycopg.connect(url) as conn:
        body=conn.execute('SELECT body FROM mail_outbox WHERE recipient=%s ORDER BY id DESC LIMIT 1',(recipient,)).fetchone()[0]
        return parse_qs(urlsplit(body).query)['token'][0]


def headers(client,email,context='client'):
    response=client.post('/api/v2/auth/login',json={'email':email,'password':PASSWORD,'context':context})
    assert response.status_code==200,response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}


def test_registration_verification_invitation_and_revocation(v2db):
    with TestClient(app) as client:
        body={'name':'Customer','email':'customer@example.test','password':PASSWORD}
        registered=client.post('/api/v2/auth/register',json=body)
        assert registered.status_code==200 and 'token' not in registered.json()
        assert client.post('/api/v2/auth/login',json={**{k:body[k] for k in ('email','password')},'context':'client'}).status_code==401
        token=mail_token(v2db,body['email'])
        assert client.post('/api/v2/auth/verify',json={'token':token}).status_code==200
        assert client.post('/api/v2/auth/verify',json={'token':token}).status_code==400
        customer=headers(client,body['email'])
        with psycopg.connect(v2db) as conn:
            conn.execute('INSERT INTO accounts(id,email,name,password_hash,is_active,email_verified_at,is_platform) '
                "VALUES ('platform','platform@example.test','Platform',%s,true,now(),true)",(password_hasher.hash(PASSWORD),))
        platform=headers(client,'platform@example.test','platform')
        assert client.post('/api/v2/platform/companies',headers=customer,json={'name':'Wrong','owner_name':'Xx','owner_email':body['email']}).status_code==403
        response=client.post('/api/v2/platform/companies',headers=platform,json={'name':'Company','owner_name':'Customer','owner_email':body['email']})
        assert response.status_code==201,response.text
        invite=mail_token(v2db,body['email'])
        assert client.post('/api/v2/auth/invitations/accept',json={'token':invite}).status_code==401
        assert client.post('/api/v2/auth/invitations/accept',headers=customer,json={'token':invite}).status_code==200
        operator=headers(client,body['email'],'operator')
        assert 'client' in client.get('/api/v2/auth/me',headers=operator).json()['contexts']
        assert client.post('/api/v2/auth/forgot',json={'email':body['email']}).status_code==200
        reset=mail_token(v2db,body['email'])
        assert client.post('/api/v2/auth/reset',json={'token':reset,'password':PASSWORD}).status_code==200
        assert client.get('/api/v2/auth/me',headers=customer).status_code==401
