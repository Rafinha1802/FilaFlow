"""Prepara um laboratório separado, sem alterar o banco de trabalho."""
import argparse
import hashlib
from pathlib import Path
import secrets
import subprocess
import sys
from urllib.parse import urlsplit
from uuid import uuid4

from dotenv import dotenv_values
import psycopg
from pwdlib import PasswordHash

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / '.env.update'


def ensure_local_setting(path, name, value):
    """Add a generated local setting without replacing existing secrets."""
    content = path.read_text(encoding='utf-8') if path.exists() else ''
    lines = content.splitlines()
    for index, line in enumerate(lines):
        key, separator, current = line.partition('=')
        if key.strip() == name:
            if separator and current.strip():
                return
            lines[index] = f'{name}={value}'
            path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
            return
    with path.open('a', encoding='utf-8') as stream:
        if content and not content.endswith(('\n', '\r')):
            stream.write('\n')
        stream.write(f'{name}={value}\n')


def local_config():
    if not LOCAL.exists():
        password = secrets.token_urlsafe(32)
        content = (f'UPDATE_DB_PASSWORD={password}\n'
                   f'DATABASE_URL=postgresql://temfyla:{password}@127.0.0.1:5434/temfyla_update\n'
                   f'JWT_SECRET_KEY={secrets.token_urlsafe(48)}\n'
                   'APP_ENV=lab\nSMTP_HOST=127.0.0.1\nSMTP_PORT=1025\n'
                   'SMTP_FROM=noreply@temfyla.local\nPUBLIC_APP_URL=http://localhost:5174\n'
                   'PLATFORM_EMAIL=platform@temfyla.example.invalid\n'
                   f'PLATFORM_PASSWORD={secrets.token_urlsafe(24)}\n'
                   f'DEMO_ACCOUNTS_PASSWORD={secrets.token_urlsafe(24)}\n')
        with LOCAL.open('x', encoding='utf-8') as stream:
            stream.write(content)
    ensure_local_setting(LOCAL, 'DEMO_ACCOUNTS_PASSWORD', secrets.token_urlsafe(24))
    config = dotenv_values(LOCAL)
    url = urlsplit(config.get('DATABASE_URL', ''))
    if url.hostname != '127.0.0.1' or url.port != 5434 or url.path != '/temfyla_update':
        raise SystemExit('O laboratório exige banco temfyla_update em 127.0.0.1:5434.')
    backend_env = ROOT / 'backend' / '.env.update'
    if not backend_env.exists():
        with backend_env.open('x', encoding='utf-8') as stream:
            stream.write(LOCAL.read_text(encoding='utf-8'))
    else:
        ensure_local_setting(backend_env, 'DEMO_ACCOUNTS_PASSWORD', config['DEMO_ACCOUNTS_PASSWORD'])
    return config


def migrate(config, through=None):
    with psycopg.connect(config['DATABASE_URL'], connect_timeout=5, autocommit=True) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS app_migrations (name text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())')
        for path in sorted((ROOT / 'backend' / 'migrations').glob('[0-9][0-9][0-9]_*.sql')):
            if through is not None and int(path.name[:3]) > through:
                continue
            script = path.read_text(encoding='utf-8-sig').strip()
            checksum = hashlib.sha256(script.encode()).hexdigest()
            with conn.transaction():
                conn.execute('SELECT pg_advisory_xact_lock(734701)')
                old = conn.execute('SELECT checksum FROM app_migrations WHERE name=%s', (path.name,)).fetchone()
                if old:
                    if old[0] != checksum:
                        raise SystemExit(f'Migração já aplicada foi alterada: {path.name}')
                    continue
                if script.upper().startswith('BEGIN;'):
                    script = script[6:].strip()
                if script.upper().endswith('COMMIT;'):
                    script = script[:-7].strip()
                conn.execute(script)
                conn.execute('INSERT INTO app_migrations(name,checksum) VALUES (%s,%s)', (path.name, checksum))
            print('Aplicada:', path.name)


def platform(config):
    with psycopg.connect(config['DATABASE_URL'], connect_timeout=5) as conn:
        existing = conn.execute('SELECT is_platform FROM accounts WHERE email=%s', (config['PLATFORM_EMAIL'],)).fetchone()
        if existing:
            if not existing[0]:
                raise SystemExit('Conta existente não pode receber poderes de plataforma implicitamente.')
            print('Conta da plataforma já disponível; senha preservada.')
            return
        conn.execute('''INSERT INTO accounts(id,email,password_hash,is_active,name,email_verified_at,is_platform)
                        VALUES (%s,%s,%s,true,%s,now(),true)''',
                     (str(uuid4()), config['PLATFORM_EMAIL'], PasswordHash.recommended().hash(config['PLATFORM_PASSWORD']), 'Criador de teste'))
    print('Conta de plataforma criada. Consulte as credenciais no arquivo local privado .env.update.')


def reset_lab(config):
    sys.path.insert(0, str(ROOT / 'backend'))
    from app.v2.demo_seed import require_update_lab, reset_lab_data, seed_demo
    require_update_lab(config.get('DATABASE_URL'))
    with psycopg.connect(config['DATABASE_URL'], connect_timeout=5) as conn:
        reset_lab_data(conn, config['DATABASE_URL'])
        seed_demo(conn, platform_email=config['PLATFORM_EMAIL'],
                  platform_password=config['PLATFORM_PASSWORD'],
                  demo_password=config['DEMO_ACCOUNTS_PASSWORD'])
    print('Laboratório limpo e repopulado com 12 contas fictícias persistentes.')


def seed_lab(config):
    sys.path.insert(0, str(ROOT / 'backend'))
    from app.v2.demo_seed import require_update_lab, seed_demo
    require_update_lab(config.get('DATABASE_URL'))
    with psycopg.connect(config['DATABASE_URL'], connect_timeout=5) as conn:
        seed_demo(conn, platform_email=config['PLATFORM_EMAIL'],
                  platform_password=config['PLATFORM_PASSWORD'],
                  demo_password=config['DEMO_ACCOUNTS_PASSWORD'])
    print('Contas e estrutura da Clínica Vida fictícia preparados no laboratório.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', action='store_true')
    parser.add_argument('--migrate', action='store_true')
    parser.add_argument('--platform', action='store_true')
    parser.add_argument('--seed-demo', action='store_true',
                        help='Cria/atualiza as 12 contas e a estrutura fictícia sem limpar registros.')
    parser.add_argument('--reset-lab', action='store_true',
                        help='Limpa todos os dados de temfyla_update e restaura as 12 contas fictícias.')
    parser.add_argument('--through', type=int, help='Última migração a aplicar; omitir aplica todas.')
    args = parser.parse_args()
    config = local_config()
    if args.start:
        subprocess.run(['docker', 'compose', '--env-file', str(LOCAL), '-f', str(ROOT / 'compose.update.yaml'),
                        'up', '-d', '--wait'], cwd=ROOT, check=True)
    if args.migrate:
        migrate(config, args.through)
    if args.platform:
        platform(config)
    if args.seed_demo:
        seed_lab(config)
    if args.reset_lab:
        reset_lab(config)
    print('Configuração privada preparada. API: porta 8001; frontend: 5174; e-mails: http://localhost:8025.')


if __name__ == '__main__':
    try:
        main()
    except (psycopg.Error, subprocess.CalledProcessError):
        raise SystemExit('Falha na preparação do laboratório; nenhuma credencial foi exibida.')
