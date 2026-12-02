import pytest

from app.v2.demo_seed import build_demo_accounts, require_update_lab
from app.v2 import demo_seed


def test_demo_inventory_has_twelve_unique_fictional_accounts():
    accounts = build_demo_accounts("platform@temfyla.example.invalid")
    assert len(accounts) == 12
    assert len({account[0] for account in accounts}) == 12
    assert len({account[1] for account in accounts}) == 12
    roles = [account[3] for account in accounts]
    assert roles.count("platform") == 1
    assert roles.count("owner") == 1
    assert roles.count("reception") == 4
    assert roles.count("professional") == 4
    assert roles.count("client") == 2
    assert all(account[1].endswith(".invalid") for account in accounts)


@pytest.mark.parametrize("url", [
    "postgresql://temfyla:local@127.0.0.1:5434/temfyla_update",
    "postgresql://temfyla:local@localhost:5434/temfyla_update",
])
def test_lab_reset_accepts_only_the_update_database(url):
    require_update_lab(url)


@pytest.mark.parametrize("url", [
    "postgresql://temfyla:local@127.0.0.1:5432/temfyla",
    "postgresql://temfyla:local@db_update:5432/temfyla_update",
    "postgresql://temfyla:local@127.0.0.1:5434/temfyla",
    "postgresql://temfyla:local@example.com:5434/temfyla_update",
])
def test_lab_reset_refuses_other_databases(url):
    with pytest.raises(ValueError):
        require_update_lab(url)


class _Result:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class _SeedConnection:
    def __init__(self):
        self.calls = []

    def execute(self, query, params=None):
        query = str(query)
        self.calls.append((query, params))
        if query.startswith('SELECT id,is_platform FROM accounts'):
            return _Result(('platform-existing', True))
        if query.startswith('SELECT id FROM resources'):
            return _Result((f'resource:{params[0]}',))
        return _Result()


def test_seed_upserts_the_same_twelve_accounts_without_resetting_data(monkeypatch):
    class HasherStub:
        def hash(self, _password):
            return 'test-hash'

    monkeypatch.setattr(demo_seed.PasswordHash, 'recommended', lambda: HasherStub())
    connection = _SeedConnection()

    demo_seed.seed_demo(
        connection,
        platform_email='platform@temfyla.example.invalid',
        platform_password='platform-test-password',
        demo_password='demo-test-password',
    )

    account_writes = [(query, params) for query, params in connection.calls
                      if query.startswith('INSERT INTO accounts(')]
    assert len(account_writes) == 12
    assert account_writes[0][1][0] == 'platform-existing'
    assert all('ON CONFLICT(id) DO UPDATE' in query for query, _ in account_writes)
    assert all('password_hash=COALESCE(accounts.password_hash,excluded.password_hash)' in query
               for query, _ in account_writes)
    assert not any(query.lstrip().upper().startswith(('DELETE', 'TRUNCATE'))
                   for query, _ in connection.calls)
