import pytest

from app.v2.demo_seed import build_demo_accounts, require_update_lab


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
