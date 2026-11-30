"""Bounded process-local SQL pool; connections never cross process boundaries."""
import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from fastapi import HTTPException

_pool = None
_url = None


def open_pool(url):
    global _pool, _url
    from psycopg_pool import ConnectionPool
    _url = url
    _pool = ConnectionPool(url, min_size=0, max_size=int(os.getenv('DB_POOL_MAX', '8')),
                           timeout=5, max_waiting=64, open=True,
                           kwargs={'row_factory': dict_row, 'connect_timeout': 5},
                           configure=_configure)


def _configure(conn):
    conn.execute("SET statement_timeout='15s'")
    conn.execute("SET lock_timeout='5s'")
    conn.commit()


def close_pool():
    global _pool, _url
    if _pool:
        _pool.close()
    _pool = _url = None


@contextmanager
def connection(url):
    try:
        if _pool and url == _url:
            with _pool.connection() as conn:
                yield conn
        else:
            with psycopg.connect(url, row_factory=dict_row, connect_timeout=5) as conn:
                conn.execute("SET LOCAL statement_timeout='15s'")
                conn.execute("SET LOCAL lock_timeout='5s'")
                yield conn
    except psycopg.IntegrityError:
        raise HTTPException(409, 'Operação em conflito com o estado atual.') from None
    except psycopg.Error:
        raise HTTPException(503, 'Banco indisponível.') from None
