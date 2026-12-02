<p align="center">
  <img src="../public/temfyla-logo.png" alt="TemFyla" width="220">
</p>

# TemFyla · Backend de filas e atendimento

**FastAPI, PostgreSQL e serviços de apoio para as jornadas de cliente, recepção e profissional.** Este backend pertence ao monorepo TemFyla; a aplicação React/Vite fica na raiz.

[Projeto e produto](../README.md) · [Instalação do zero](../docs/desenvolvimento/instalacao-do-zero.md) · [Arquitetura](../docs/arquitetura/arquitetura-atual.md) · [Manual de testes](../docs/desenvolvimento/manual-validacao-update.md)

## O que a API oferece

- Identidade de cliente, operador e plataforma em contextos separados; convites pessoais para responsáveis e equipe.
- Empresas, unidades, serviços, filas compartilhadas, permissões por unidade e qualificações de profissionais.
- Pré-check-in do cliente, confirmação da recepção, emissão operacional, chamada e conclusão da mesma senha.
- Eventos duráveis, acompanhamento de senhas, cancelamento, pedido de adiamento, aprovação da recepção, avaliações e avisos internos.
- Previsões baseadas em referências de duração e um modelo CatBoost experimental, executado em worker separado.

As regras atuais estão na API versionada `/api/v2`. A API anterior em `/api` permanece registrada para compatibilidade e cenários históricos. O produto, suas limitações e os fluxos em teste estão descritos no [README principal](../README.md) e no [índice de documentação](../docs/README.md).

## Executar o laboratório local

Use o inicializador integrado na raiz do monorepo. Ele inicia PostgreSQL e Mailpit pelo Docker Compose, aplica as migrações numeradas, prepara as doze contas demonstrativas e sobe a API e o frontend. Pré-requisitos: Docker Desktop/Docker Engine, Node.js com npm e Python 3.11.

### Windows · PowerShell

```powershell
npm ci
python -m venv backend/.venv
& .\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
& .\backend\.venv\Scripts\python.exe scripts/iniciar_update.py --prepare
```

### Linux · Bash

```bash
npm ci
python3 -m venv backend/.venv
./backend/.venv/bin/python -m pip install -r backend/requirements.txt
./backend/.venv/bin/python scripts/iniciar_update.py --prepare
```

O terminal do inicializador permanece aberto até `Ctrl+C`. O banco mantém os dados no volume `update_postgres_data`. O inicializador procura um checkout `DEVBackEnd` quando o trabalho está separado em worktrees; em um clone integrado, usa `backend/` do próprio checkout.

Para iniciar também o worker experimental de previsão, instale `backend/requirements-ml.txt` em `backend/.venv-ml` e passe `--ml` ao inicializador. Não instale CatBoost na venv da API.

### Reset explícito do laboratório

`--reset-lab` remove os registros das tabelas da aplicação no banco de laboratório e recria as contas e a estrutura de demonstração. Ele aceita apenas `temfyla_update` no host local e na porta `5434`; use-o quando quiser começar esse laboratório do zero:

```powershell
& .\backend\.venv\Scripts\python.exe scripts/iniciar_update.py --prepare --reset-lab
```

Em Linux, troque o executável pelo `./backend/.venv/bin/python`. O comando preserva o histórico de migrações e não se conecta ao banco legado da porta `5433`. Não use contra bancos de outros ambientes.

## Serviços do Compose de laboratório

O arquivo `compose.update.yaml` define os serviços abaixo. API e frontend são executados pelo inicializador no host por padrão.

| Serviço | Função | Acesso no host |
| --- | --- | --- |
| `db_update` | PostgreSQL 17 com as contas, unidades, filas e dados E2E do laboratório | `127.0.0.1:5434`; database `temfyla_update` |
| `mailpit` | Captura mensagens de verificação e convites; não envia e-mail externo | SMTP `127.0.0.1:1025`; interface `http://127.0.0.1:8025` |
| `api_linux` | API em container Linux, iniciada somente com o profile `linux` | `http://127.0.0.1:8002`; interna `8000` |
| `worker_linux` | Worker de previsão em container Linux, disponível com o profile `ml` | sem porta HTTP; artefatos no volume `update_models` |

O volume `update_postgres_data` guarda o banco após parar/reiniciar os containers. `docker compose down` preserva volumes; `docker compose down -v` os remove e apaga permanentemente os dados locais desse projeto Compose. A raiz também contém `compose.yaml`, um banco de desenvolvimento legado na porta `5433`; ele não é o banco deste laboratório.

## Ver os dados no DBeaver

Crie uma conexão PostgreSQL usando:

| Campo | Valor |
| --- | --- |
| Host | `127.0.0.1` |
| Porta | `5434` |
| Database | `temfyla_update` |
| Usuário | `temfyla` |
| Senha | `UPDATE_DB_PASSWORD` do `.env.update` local e ignorado pelo Git |

Também é válida a URL JDBC `jdbc:postgresql://127.0.0.1:5434/temfyla_update`. A `DATABASE_URL` da aplicação não é uma URL JDBC. No DBeaver, mantenha usuário e senha nos campos de autenticação e não cole a senha em capturas ou arquivos versionados.

## Swagger e endereços

Com o inicializador em execução:

- Frontend: <http://localhost:5174/>
- Swagger: <http://127.0.0.1:8001/docs>; selecione as rotas `/api/v2` para os fluxos atuais.
- OpenAPI em JSON: <http://127.0.0.1:8001/openapi.json>.
- Saúde do processo: <http://127.0.0.1:8001/api/health>. `{"status":"ok"}` confirma que a API responde, mas não é por si só uma verificação do banco.
- Mailpit: <http://127.0.0.1:8025/>.

Para testar uma rota protegida, faça login em `/api/v2/auth/login` e escolha o contexto correto (`client`, `operator` ou `platform`) no corpo. Use o token somente no botão **Authorize** da sessão local do Swagger. O contrato e as respostas esperadas por jornada estão no [manual de validação](../docs/desenvolvimento/manual-validacao-update.md).

## Contas e seed demonstrativo

O comando normal de preparação cria/atualiza a massa fictícia sem limpar dados existentes. Ela contém doze contas persistentes:

| Quantidade | Papel e unidade | Padrão do e-mail |
| ---: | --- | --- |
| 1 | Plataforma | Valor `PLATFORM_EMAIL` do arquivo local; instalação nova usa `platform@temfyla.example.invalid` |
| 1 | Responsável da Clínica Vida | `responsavel@clinica-vida.example.invalid` |
| 2 | Recepção · Centro | `recepcao.centro.01/02@clinica-vida.example.invalid` |
| 2 | Profissional · Centro | `profissional.centro.01/02@clinica-vida.example.invalid` |
| 2 | Recepção · Norte | `recepcao.norte.01/02@clinica-vida.example.invalid` |
| 2 | Profissional · Norte | `profissional.norte.01/02@clinica-vida.example.invalid` |
| 2 | Cliente | `cliente01/02@example.invalid` |

As contas operacionais e de cliente usam a senha local guardada em `DEMO_ACCOUNTS_PASSWORD`; a conta de plataforma usa `PLATFORM_PASSWORD`. Os valores são criados pelo preparador e ficam em `.env.update` (e na cópia privada do backend). Não há senha de demonstração fixa documentada nem é necessário compartilhar o arquivo para usar o sistema. Se um seed já existente tiver uma senha definida, o comando idempotente a preserva.

Os testes E2E podem criar identidades e empresas temporárias. O Playwright limpa o laboratório antes da suíte e ao terminá-la, mantendo o inventário acima. Uma execução interrompida é limpa na próxima execução. Use somente o banco dedicado na porta `5434`.

## Testes do backend

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest tests -q
Pop-Location
```

Em Linux, o comando equivalente dentro de `backend/` é `../.venv/bin/python -m pytest tests -q`. Os testes sem banco usam substituições isoladas; cenários PostgreSQL usam configuração de teste própria ou o laboratório conforme o módulo. Para testes completos de interface, use o [guia atual](../docs/desenvolvimento/manual-validacao-update.md).

## Dados de teste, privacidade e limites

Todos os nomes e e-mails incluídos neste seed são fictícios; os domínios `.invalid` e `example.invalid` são reservados para esse propósito. Não há contas, senhas, tokens, documentos ou cadastros fornecidos por clientes reais no repositório. Arquivos `.env*`, dados locais do volume, mensagens do Mailpit e artefatos de modelo são privados e ignorados pelo Git.

Este arranjo de demonstração não constitui certificação de conformidade com a LGPD nem avaliação de segurança para operação real. Antes de usar dados pessoais reais, é necessária uma revisão própria de segurança, privacidade, retenção, controle de acesso, backups e obrigações legais.
