"""Executa a regressão com a configuração local sem publicar credenciais."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend-dir", type=Path, default=ROOT / "backend")
    parser.add_argument("--backend-only", action="store_true")
    parser.add_argument("--frontend-only", action="store_true")
    args = parser.parse_args()
    if args.backend_only and args.frontend_only:
        parser.error("Escolha somente um filtro de execução.")
    config = dotenv_values(ROOT / "backend" / ".env")
    env = os.environ.copy()
    url = env.get("TEST_DATABASE_URL") or config.get("DATABASE_URL")
    if not args.frontend_only and not url:
        parser.error("Configure o PostgreSQL local antes da regressão completa.")
    if url:
        env["TEST_DATABASE_URL"] = url
    private = [str(value) for key, value in config.items()
               if value and any(word in key.upper() for word in ("PASSWORD", "SECRET", "TOKEN", "HASH", "URL"))]
    if url:
        private.extend([url, unquote(urlsplit(url).password or "")])
    commands = []
    if not args.frontend_only:
        commands.append(([sys.executable, "-m", "pytest", "tests", "-q", "--tb=short"], args.backend_dir))
    if not args.backend_only:
        tests = [str(p.relative_to(ROOT)) for p in sorted((ROOT / "tests").glob("*.test.js"))]
        commands.extend([(["node", "--test", *tests], ROOT),
                         (["npm.cmd" if os.name == "nt" else "npm", "run", "build"], ROOT)])
    for command, directory in commands:
        print("Executando:", " ".join(command), flush=True)
        try:
            result = subprocess.run(command, cwd=directory, env=env, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=300)
        except (OSError, subprocess.TimeoutExpired) as error:
            print("Não foi possível concluir a verificação:", type(error).__name__)
            return 1
        report = result.stdout + result.stderr
        for value in sorted(set(private), key=len, reverse=True):
            if value:
                report = report.replace(value, "[configuração privada omitida]")
        print(report, flush=True)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
