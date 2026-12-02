import pytest
from fastapi import HTTPException
from app.core.config import get_database_url


def test_production_requires_database_instead_of_in_memory_fallback(monkeypatch):
    monkeypatch.setenv('APP_ENV','production')
    monkeypatch.delenv('DATABASE_URL',raising=False)
    with pytest.raises(HTTPException) as error:
        get_database_url()
    assert error.value.status_code==503
