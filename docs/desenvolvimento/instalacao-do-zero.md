# Instalar o TemFyla do zero

Este guia prepara o clone integrado do TemFyla e inicia o laboratório local com dados fictícios. Para este release candidato, use o código integrado em `Homolog` após os commits das branches de desenvolvimento chegarem a ela. Os arquivos privados de ambiente e o volume PostgreSQL são locais a cada computador.

## Pré-requisitos

- Git, Node.js 20 ou posterior com npm e Python 3.11.
- Docker Desktop com motor Linux iniciado no Windows, ou Docker Engine e plugin Compose no Linux.
- Acesso à internet na primeira execução para baixar dependências e imagens.
- Opcional: DBeaver para inspecionar o PostgreSQL.

## Windows · PowerShell

Clone e entre na branch integrada:

```powershell
git clone <URL-DO-REPOSITORIO> FilaFlow
Set-Location FilaFlow
git fetch origin
git switch --track origin/Homolog
```

Crie as dependências e inicie o laboratório limpo. O parâmetro `--reset-lab` apaga os registros de aplicação do banco dedicado `temfyla_update` na porta `5434` antes de recriar a demonstração. Em um clone novo, isso deixa as doze contas de teste prontas.

```powershell
npm ci
python -m venv backend/.venv
& .\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
& .\backend\.venv\Scripts\python.exe scripts/iniciar_update.py --prepare --reset-lab
```

O preparador gera `.env.update` e `backend/.env.update` locais se não existirem; os arquivos são ignorados pelo Git. Ele cria senhas aleatórias e não as imprime. O terminal permanece ativo enquanto API e frontend estão rodando. Para iniciar também o worker experimental de previsões, instale `backend/requirements-ml.txt` em `backend/.venv-ml` e adicione `--ml` ao último comando.

## Linux · Bash

```bash
git clone <URL-DO-REPOSITORIO> FilaFlow
cd FilaFlow
git fetch origin
git switch --track origin/Homolog
npm ci
python3 -m venv backend/.venv
./backend/.venv/bin/python -m pip install -r backend/requirements.txt
./backend/.venv/bin/python scripts/iniciar_update.py --prepare --reset-lab
```

O mesmo arquivo de inicialização seleciona os caminhos do virtualenv compatíveis com o sistema. Para CatBoost, crie `backend/.venv-ml`, instale `backend/requirements-ml.txt` nela e execute o inicializador com `--ml`.

## Serviços e endereços

O Compose `compose.update.yaml` sobe os componentes de infraestrutura; o script Python inicia API, frontend e, opcionalmente, worker no host.

| Serviço | Função | Endereço local |
| --- | --- | --- |
| `db_update` | PostgreSQL 17; estado das contas, empresas, filas, senhas e notificações | `127.0.0.1:5434`, database `temfyla_update` |
| `mailpit` | Captura de convites, verificação e recuperação; não envia mensagens para destinatários reais | SMTP `127.0.0.1:1025`, interface `http://127.0.0.1:8025` |
| API no host | FastAPI, dois processos não são usados no modo nativo padrão | `http://127.0.0.1:8001`; Swagger em `/docs` |
| Frontend no host | Vite/React | `http://localhost:5174` |
| `api_linux` opcional | Build Linux da API para validar operação em container | Profile `linux`, `http://127.0.0.1:8002` |
| `worker_linux` opcional | Worker Linux para a previsão experimental | Profile `ml`, sem porta HTTP |

O volume `update_postgres_data` mantém os dados após parar os serviços. O arquivo `compose.yaml` da raiz é legado e publica outro banco de desenvolvimento na porta `5433`; não confunda esse banco com `temfyla_update`.

Para encerrar o inicializador, use `Ctrl+C`. Para parar os containers sem apagar o volume, em outro terminal na raiz:

```bash
docker compose --env-file .env.update -f compose.update.yaml down
```

Não use `down -v` a menos que queira remover o volume e seus dados locais.

## DBeaver

Crie uma conexão PostgreSQL:

| Campo | Valor |
| --- | --- |
| Host | `127.0.0.1` |
| Port | `5434` |
| Database | `temfyla_update` |
| Username | `temfyla` |
| Password | valor local `UPDATE_DB_PASSWORD` do `.env.update` |

Se preferir JDBC URL, use `jdbc:postgresql://127.0.0.1:5434/temfyla_update`. Não cole a `DATABASE_URL` da API no campo JDBC nem publique senhas em capturas.

O grafo persistente de demonstração tem 12 contas: plataforma, responsável, duas recepcionistas e dois profissionais em cada unidade (Centro e Norte), e dois clientes. Consulte no `.env.update` a senha da plataforma (`PLATFORM_PASSWORD`) e a senha comum das contas de demonstração (`DEMO_ACCOUNTS_PASSWORD`). Os endereços de teste seguem os domínios reservados `.invalid`/`example.invalid`.

## Swagger

Abra <http://127.0.0.1:8001/docs>. Faça `POST /api/v2/auth/login` com e-mail, senha e o contexto de sessão (`operator`, `client` ou `platform`). Copie o token de acesso para **Authorize** no Swagger local e então execute a rota protegida correspondente. As permissões continuam validadas pelo backend em cada chamada. `GET /api/health` confirma que o processo da API responde, mas não substitui o teste da conexão PostgreSQL.

## Verificar o clone

Em dois outros terminais, execute os testes automatizados:

```powershell
npm test
npm run build
Push-Location backend
..\.venv\Scripts\python.exe -m pytest tests -q
Pop-Location
```

Em Linux, use `../.venv/bin/python -m pytest tests -q` de dentro de `backend/`. O guia de [testes atuais](manual-validacao-update.md) traz os cenários E2E e manuais, resultados esperados e passos para conferir o PostgreSQL. `npm run test:e2e` reinicializa o banco de laboratório antes e depois da suíte; não o execute enquanto estiver preservando dados manuais nesse banco.

## Dados fictícios e privacidade

Nomes, e-mails, contas e senhas seedadas são demonstrações; os domínios `.invalid` e `example.invalid` não representam contas reais. `.env.update`, tokens, mensagens e dados do volume não são versionados. A existência desses cuidados não equivale a uma certificação de conformidade com a LGPD nem autoriza dados reais: uso real exige revisão de segurança e privacidade própria.
