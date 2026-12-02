"""Fictional, reproducible data for the isolated TemFyla update laboratory."""

from urllib.parse import urlsplit
from pwdlib import PasswordHash
from psycopg import sql


DEMO_COMPANY = ("demo:clinica-vida", "Clínica Vida")
DEMO_UNITS = (
    ("demo:centro", "Unidade Centro"),
    ("demo:norte", "Unidade Norte"),
)
DEMO_SERVICES = (
    ("demo:servico:centro", "demo:centro", "Atendimento Centro", "demo:fila:centro"),
    ("demo:servico:norte", "demo:norte", "Atendimento Norte", "demo:fila:norte"),
)


def build_demo_accounts(platform_email: str):
    """Return the 12 fixed fictional accounts, with role and unit metadata."""
    rows = [
        ("demo:platform", platform_email.strip().lower(), "Criador de teste", "platform", None),
        ("demo:owner", "responsavel@clinica-vida.example.invalid", "Responsável Clínica Vida", "owner", None),
    ]
    for unit_key, unit_label in (("centro", "Centro"), ("norte", "Norte")):
        for index in (1, 2):
            rows.append((
                f"demo:recepcao:{unit_key}:{index}",
                f"recepcao.{unit_key}.{index:02d}@clinica-vida.example.invalid",
                f"Recepção {unit_label} {index}", "reception", unit_key,
            ))
        for index in (1, 2):
            rows.append((
                f"demo:profissional:{unit_key}:{index}",
                f"profissional.{unit_key}.{index:02d}@clinica-vida.example.invalid",
                f"Profissional {unit_label} {index}", "professional", unit_key,
            ))
    rows.extend([
        ("demo:cliente:01", "cliente01@example.invalid", "Cliente de teste 1", "client", None),
        ("demo:cliente:02", "cliente02@example.invalid", "Cliente de teste 2", "client", None),
    ])
    return tuple(rows)


def require_update_lab(url: str) -> None:
    parsed = urlsplit(url or "")
    if (parsed.scheme not in {"postgres", "postgresql"} or parsed.hostname not in {"127.0.0.1", "localhost"}
            or parsed.port != 5434 or parsed.path != "/temfyla_update"):
        raise ValueError("A operação exige temfyla_update em 127.0.0.1:5434.")


def reset_lab_data(conn, url: str) -> None:
    """Clear only the isolated lab's application tables and recreate its seed graph."""
    require_update_lab(url)
    tables = [row[0] for row in conn.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'app_migrations'"
    ).fetchall()]
    if tables:
        conn.execute(sql.SQL("TRUNCATE TABLE {} CASCADE").format(
            sql.SQL(", ").join(sql.Identifier("public", name) for name in tables)
        ))


def seed_demo(conn, *, platform_email: str, platform_password: str, demo_password: str) -> None:
    if not platform_password or not demo_password:
        raise ValueError("Credenciais locais da plataforma e das contas de demonstração são necessárias.")
    hasher = PasswordHash.recommended()
    company_id, company_name = DEMO_COMPANY
    conn.execute("INSERT INTO companies(id,name) VALUES (%s,%s) ON CONFLICT(id) DO UPDATE SET name=excluded.name",
                 (company_id, company_name))
    for unit_id, unit_name in DEMO_UNITS:
        conn.execute(
            "INSERT INTO units(id,company_id,company_name,name,timezone) VALUES (%s,%s,%s,%s,'America/Sao_Paulo') "
            "ON CONFLICT(id) DO UPDATE SET company_id=excluded.company_id,company_name=excluded.company_name,"
            "name=excluded.name,timezone=excluded.timezone",
            (unit_id, company_id, company_name, unit_name),
        )
    for service_id, unit_id, service_name, queue_id in DEMO_SERVICES:
        conn.execute("INSERT INTO unit_services(id,unit_id,name,default_duration_minutes) VALUES (%s,%s,%s,15) "
                     "ON CONFLICT(id) DO UPDATE SET unit_id=excluded.unit_id,name=excluded.name,"
                     "default_duration_minutes=excluded.default_duration_minutes,is_active=true",
                     (service_id, unit_id, service_name))
        unit_name = next(name for key, name in DEMO_UNITS if key == unit_id)
        conn.execute(
            "INSERT INTO queues(id,company_name,unit_name,attendant_name,room,service_name,service_id) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET "
            "company_name=excluded.company_name,unit_name=excluded.unit_name,attendant_name=excluded.attendant_name,"
            "room=excluded.room,service_name=excluded.service_name,service_id=excluded.service_id",
            (queue_id, company_name, unit_name, "Equipe de teste", "Sala de atendimento", service_name, service_id),
        )
        conn.execute("INSERT INTO queue_units(queue_id,unit_id) VALUES (%s,%s) ON CONFLICT(queue_id) "
                     "DO UPDATE SET unit_id=excluded.unit_id", (queue_id, unit_id))

    accounts = list(build_demo_accounts(platform_email))
    existing_platform = conn.execute("SELECT id,is_platform FROM accounts WHERE email=%s",
                                     (platform_email.strip().lower(),)).fetchone()
    if existing_platform:
        if not existing_platform[1]:
            raise ValueError("O e-mail da plataforma já pertence a outra conta no laboratório.")
        accounts[0] = (existing_platform[0], *accounts[0][1:])
    for account_id, email, name, role, _unit in accounts:
        password = platform_password if role == "platform" else demo_password
        conn.execute(
            "INSERT INTO accounts(id,email,password_hash,is_active,name,email_verified_at,is_platform) "
            "VALUES (%s,%s,%s,true,%s,now(),%s) ON CONFLICT(id) DO UPDATE SET "
            "email=excluded.email,password_hash=COALESCE(accounts.password_hash,excluded.password_hash),"
            "is_active=true,name=excluded.name,email_verified_at=COALESCE(accounts.email_verified_at,now()),"
            "is_platform=excluded.is_platform",
            (account_id, email, hasher.hash(password), name, role == "platform"),
        )
    conn.execute("INSERT INTO company_memberships(account_id,company_id,role) VALUES (%s,%s,'owner') "
                 "ON CONFLICT(account_id,company_id) DO UPDATE SET role=excluded.role",
                 ("demo:owner", company_id))
    for account_id, _email, _name, role, unit_key in accounts:
        if role not in {"reception", "professional"}:
            continue
        unit_id = f"demo:{unit_key}"
        conn.execute("INSERT INTO unit_memberships(account_id,unit_id,role) VALUES (%s,%s,%s) "
                     "ON CONFLICT(account_id,unit_id) DO UPDATE SET role=excluded.role",
                     (account_id, unit_id, role))
        if role == "professional":
            service_id, _queue_service_unit, _service_name, queue_id = next(
                service for service in DEMO_SERVICES if service[1] == unit_id
            )
            resource_id = f"demo:resource:{unit_key}:{account_id.rsplit(':', 1)[-1]}"
            conn.execute("INSERT INTO resources(id,account_id,unit_id,name) VALUES (%s,%s,%s,%s) "
                         "ON CONFLICT(account_id,unit_id) DO UPDATE SET name=excluded.name,is_active=true",
                         (resource_id, account_id, unit_id, _name))
            resource_id = conn.execute("SELECT id FROM resources WHERE account_id=%s AND unit_id=%s",
                                       (account_id, unit_id)).fetchone()[0]
            conn.execute("INSERT INTO resource_services(resource_id,service_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                         (resource_id, service_id))
            conn.execute("INSERT INTO professional_queues(account_id,queue_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                         (account_id, queue_id))
    for account_id, _email, name, role, _unit in accounts:
        if role == "client":
            conn.execute("INSERT INTO client_profiles(account_id,display_name) VALUES (%s,%s) "
                         "ON CONFLICT(account_id) DO UPDATE SET display_name=excluded.display_name", (account_id, name))
