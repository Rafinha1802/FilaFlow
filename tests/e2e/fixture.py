"""Private E2E bootstrap/mail reader; only an explicitly isolated update DB."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from urllib.parse import parse_qs, urlsplit, urlencode
from urllib.request import urlopen

from dotenv import dotenv_values
import psycopg


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['platform', 'mail', 'reset'])
    parser.add_argument('email', nargs='?')
    parser.add_argument('--password')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    env_path = Path(os.environ.get('E2E_ENV_FILE', root / 'backend' / '.env.update'))
    config = dotenv_values(env_path)
    url = config.get('DATABASE_URL')
    parsed_url = urlsplit(url or '')
    if (parsed_url.scheme not in {'postgres', 'postgresql'}
            or parsed_url.hostname not in {'127.0.0.1', 'localhost'}
            or parsed_url.path != '/temfyla_update' or parsed_url.port != 5434):
        raise SystemExit('E2E requires the isolated update database on port 5434.')
    backend_dir = Path(os.environ.get('E2E_BACKEND_DIR', root / 'backend')).resolve()
    if not (backend_dir / 'app').is_dir():
        raise SystemExit('E2E_BACKEND_DIR deve apontar para a pasta backend que contém app/.')
    sys.path.insert(0, str(backend_dir))
    os.environ.update({key: value for key, value in config.items() if value is not None})
    from app.services.auth import password_hasher
    if args.action == 'reset':
        from app.v2.demo_seed import reset_lab_data, seed_demo
        with psycopg.connect(url) as conn:
            reset_lab_data(conn, url)
            seed_demo(conn, platform_email=config['PLATFORM_EMAIL'],
                      platform_password=config['PLATFORM_PASSWORD'],
                      demo_password=config['DEMO_ACCOUNTS_PASSWORD'])
        print(json.dumps({'reset': True, 'persistent_demo_accounts': 12}))
        return
    if not args.email:
        parser.error('email is required for platform and mail actions')
    with psycopg.connect(url) as conn:
        if args.action == 'platform':
            from uuid import uuid4
            account_id = str(uuid4())
            conn.execute('INSERT INTO accounts(id,email,name,password_hash,is_active,email_verified_at,is_platform) '
                'VALUES (%s,%s,%s,%s,true,now(),true)',
                (account_id, args.email, 'E2E Platform', password_hasher.hash(args.password)))
            print(json.dumps({'id': account_id}))
        else:
            from app.services.mail_delivery import deliver_mail_batch
            deliver_mail_batch(limit=200)
            mailpit = os.environ.get('E2E_MAILPIT_URL', 'http://127.0.0.1:8025')
            messages = []
            for _ in range(20):
                with urlopen(mailpit + '/api/v1/search?' + urlencode({'query': 'to:' + args.email}), timeout=10) as response:
                    messages = json.load(response)['messages']
                if messages:
                    break
                time.sleep(0.15)
            if not messages:
                raise SystemExit('No delivered test email found in Mailpit.')
            with urlopen(mailpit + '/api/v1/message/' + messages[0]['ID'], timeout=10) as response:
                body = json.load(response)['Text'].strip()
            print(json.dumps({'token': parse_qs(urlsplit(body).query)['token'][0]}))


if __name__ == '__main__':
    main()
