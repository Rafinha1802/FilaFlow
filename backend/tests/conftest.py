"""V2 integration fixtures always use unique schemas, never public."""
import os
from pathlib import Path
from uuid import uuid4
import psycopg
import pytest
from dotenv import dotenv_values
from psycopg.conninfo import make_conninfo


@pytest.fixture
def v2db(monkeypatch):
    env_path = os.getenv('FILAFLOW_TEST_ENV', 'C:/Users/Sertoriel/Documents/GitHub/FilaFlow/backend/.env')
    settings = dotenv_values(env_path) if Path(env_path).exists() else {}
    url = os.getenv('TEST_DATABASE_URL') or settings.get('TEST_DATABASE_URL') or settings.get('DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required for isolated integration tests')
    schema = 'test_v2_' + uuid4().hex
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(f'CREATE SCHEMA {schema}')
        try:
            scoped = make_conninfo(url, options=f'-c search_path={schema}')
            with psycopg.connect(scoped, autocommit=True) as conn:
                for migration in sorted((Path(__file__).parents[1] / 'migrations').glob('[0-9]*.sql')):
                    conn.execute(migration.read_text(encoding='utf-8-sig'))
            monkeypatch.setenv('DATABASE_URL', scoped)
            monkeypatch.setenv('JWT_SECRET_KEY', 'integration-tests-key-with-thirty-two-characters')
            monkeypatch.delenv('SMTP_HOST', raising=False)
            yield scoped
        finally:
            admin.execute(f'DROP SCHEMA {schema} CASCADE')
