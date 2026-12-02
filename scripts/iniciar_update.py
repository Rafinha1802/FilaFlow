"""Inicia frontend e API de seus checkouts DEV, usando o laboratório isolado."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import urlopen
from urllib.error import URLError
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def backend_checkout(explicit=None):
    if explicit:
        path = Path(explicit).resolve()
    else:
        branch = subprocess.run(['git', 'branch', '--show-current'], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
        if branch.casefold() == 'homolog':
            path = ROOT
        else:
            result = subprocess.run(['git', 'worktree', 'list', '--porcelain'], cwd=ROOT,
                                    capture_output=True, text=True, check=True)
            path = None
            for block in result.stdout.strip().split('\n\n'):
                values = dict(line.split(' ', 1) for line in block.splitlines() if ' ' in line)
                if values.get('branch') == 'refs/heads/DEVBackEnd':
                    path = Path(values['worktree'])
                    break
            path = path or ROOT
    if not (path / 'backend/app/api/v2.py').exists():
        raise SystemExit('Informe --backend-checkout com o checkout DEVBackEnd atualizado.')
    return path

def stop(process):
    if process.poll() is not None:
        return
    if os.name == 'nt':
        # Only the child process tree launched here; never searches/kills by name.
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        os.killpg(process.pid, signal.SIGTERM)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend-checkout')
    parser.add_argument('--prepare', action='store_true', help='Iniciar/migrar o laboratório e preparar as contas demo.')
    parser.add_argument('--reset-lab', action='store_true',
                        help='Com --prepare, apagar os dados do banco isolado antes de repor a massa de teste.')
    parser.add_argument('--ml', action='store_true', help='Iniciar também o worker da venv-ml com o banco de laboratório.')
    parser.add_argument('--smoke-test', action='store_true', help='Validar a inicialização completa e encerrar os processos filhos.')
    parser.add_argument('--host', default='127.0.0.1', help='Host frontend; use 0.0.0.0 somente para teste autorizado na rede local.')
    args = parser.parse_args()
    if args.reset_lab and not args.prepare:
        parser.error('--reset-lab exige --prepare')
    backend = backend_checkout(args.backend_checkout)
    if args.prepare:
        prepare_command = [sys.executable, str(backend / 'scripts/preparar_update.py'), '--start', '--migrate']
        prepare_command.append('--reset-lab' if args.reset_lab else '--seed-demo')
        subprocess.run(prepare_command, cwd=backend, check=True)
    config = backend / 'backend/.env.update'
    if not config.exists():
        raise SystemExit('Prepare o laboratório primeiro com --prepare.')
    ml_python = backend / 'backend/.venv-ml' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if args.ml and not ml_python.exists():
        raise SystemExit('Instale backend/requirements-ml.txt em backend/.venv-ml antes de usar --ml.')
    # Refuse to silently reuse another running API on our dedicated port.
    try:
        with urlopen('http://127.0.0.1:8001/api/health', timeout=1):
            raise SystemExit('Já existe uma API na porta 8001. Encerre-a antes de iniciar este conjunto.')
    except (URLError, TimeoutError, OSError):
        pass
    options = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
    api = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app', '--app-dir', 'backend',
                            '--env-file', str(config), '--host', '127.0.0.1', '--port', '8001'], cwd=backend, **options)
    frontend = None
    worker = None
    try:
        ready = False
        for _ in range(50):
            if api.poll() is not None:
                raise SystemExit('A API não iniciou; confira a configuração e as migrações.')
            try:
                with urlopen('http://127.0.0.1:8001/api/health', timeout=1) as response:
                    ready = response.status == 200
                    break
            except (URLError, TimeoutError, OSError):
                time.sleep(.2)
        if not ready:
            raise SystemExit('Tempo de inicialização da API excedido.')
        env = {**os.environ, 'API_TARGET': 'http://127.0.0.1:8001'}
        frontend = subprocess.Popen(['npm.cmd' if os.name == 'nt' else 'npm', 'run', 'dev', '--',
                                      '--host', args.host, '--strictPort'], cwd=ROOT, env=env, **options)
        if args.ml:
            ml_env = {**os.environ, **{k: v for k, v in dotenv_values(config).items() if v}}
            ml_env['ML_DATABASE_URL'] = ml_env['DATABASE_URL']
            worker = subprocess.Popen([str(ml_python), '-m', 'workers.forecast', '--processes', '2', '--threads', '1', '--laboratory'], cwd=backend / 'backend', env=ml_env, **options)
        print('TemFyla update: http://localhost:5174 | E-mails: http://localhost:8025', flush=True)
        print('Credenciais locais: .env.update do checkout backend. Ctrl+C encerra este conjunto.', flush=True)
        while frontend.poll() is None and api.poll() is None:
            if worker and worker.poll() is not None:
                raise SystemExit('O worker ML encerrou; confira a configuração do laboratório.')
            if args.smoke_test:
                try:
                    with urlopen('http://127.0.0.1:5174', timeout=1) as response:
                        if response.status == 200:
                            print('Inicialização da API e frontend validada; encerrando filhos.', flush=True)
                            break
                except (URLError, TimeoutError, OSError):
                    pass
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        if frontend:
            stop(frontend)
        if worker:
            stop(worker)
        stop(api)


if __name__ == '__main__':
    main()
