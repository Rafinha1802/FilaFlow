<p align="center">
  <img src="../public/temfyla-logo.png" alt="TemFyla" width="240">
</p>

# ⚙️ TemFyla · API de filas

**Da chegada à conclusão, uma mesma senha.** O update nas branches DEV
acrescenta empresas/unidades, convites, cadastro cliente, serviços e recursos,
código/QR por 24 horas, fila compartilhada, histórico, avaliações e avisos.
A jornada /api/v2 usa PostgreSQL; os contratos abaixo de /api sem v2 são a
referência legada e não devem contornar as regras novas.

| Módulo | Responsabilidade |
| --- | --- |
| Identidade e gestão | Plataforma provisiona; responsável convida e delega por unidade. |
| Atendimento | Prioridade/chegada, confirmação da recepção e exclusividade global por profissional. |
| Previsão | Referência configurada/histórica e CatBoost em worker separado. |
| Eventos | Outbox persistido, autorização por contexto e recuperação entre workers. |

O laboratório usa banco, volume e Mailpit separados. Comece pelo
[ambiente do update](../docs/desenvolvimento/ambiente-update.md),
[execução ML](../docs/desenvolvimento/checkpoint-11-2.md) e
[processos e medições](../docs/desenvolvimento/checkpoint-12-1.md).
O treino sintético não demonstra precisão real. O aceite manual e a
integração na Homolog permanecem pendentes.

## Referência da jornada anterior

[Produto](../README.md) · [Ambiente local](../docs/desenvolvimento/ambiente-local.md) · [Arquitetura](../docs/arquitetura/arquitetura-atual.md)

API mínima em Python com FastAPI, independente do frontend React.
Disponibiliza `GET /api/health`, que responde com HTTP 200 e `{"status": "ok"}`,
e `GET /api/queues`, que lista o catálogo de filas.
Também oferece `POST /api/auth/login` e `GET /api/auth/me` para autenticação
com contas persistidas quando o PostgreSQL está configurado.
`POST /api/tickets/manual` emite uma senha e exige autenticação.
`GET /api/tickets` consulta a fila empresarial e `POST /api/tickets/next` chama
a próxima senha. Ambos exigem autenticação e o parâmetro `queue_id`.
`/ws` avisa os painéis empresariais autenticados sobre emissões e chamadas.

## Pré-check-in do cliente

A API oferece POST /api/pre-checkins e GET /api/pre-checkins/me para contas
de cliente. Recepção e administrador da unidade consultam os pedidos
pendentes e confirmam a mesma senha em POST /api/pre-checkins/{ticket_id}/confirm.
A migração 004 e a ativação das contas estão no
[roteiro do checkpoint 5.1](../docs/desenvolvimento/ambiente-local.md#validar-pré-check-in-e-confirmação-checkpoint-51).

## Operação profissional e acompanhamento individual

A migração 005 acrescenta as atribuições de filas aos profissionais.
O cliente consulta a própria senha em GET /api/pre-checkins/{ticket_id}
e pode assinar suas atualizações em /ws/tickets. O estado persistido inclui
os horários de chamada e conclusão. O
[roteiro do checkpoint 5.2](../docs/desenvolvimento/ambiente-local.md#validar-operação-profissional-e-acompanhamento-checkpoint-52)
descreve a migração, o seed e o teste em sessões separadas.

## Arquivos e responsabilidades

- `app/__init__.py`: identifica o pacote Python da aplicação.
- `app/main.py`: cria a aplicação e define o endpoint de saúde.
- `app/api/queues.py`: recebe a requisição HTTP de listagem e chama o serviço.
- `app/schemas/queues.py`: define os campos e tipos da resposta, sem criar tabelas.
- `app/services/queues.py`: fornece o resumo demonstrativo da Clínica Vida.
- `app/api/auth.py`: recebe o login JSON e protege a consulta do usuário atual.
- `app/schemas/auth.py`: define os dados de entrada e as respostas de autenticação.
- `app/services/auth.py`: verifica a senha, assina tokens e valida seu uso.
- `app/api/tickets.py`: expõe emissão, consulta e chamada com token válido.
- `app/schemas/tickets.py`: define emissão, estado da fila e resposta de chamada.
- `app/services/tickets.py`: guarda senhas e atendimento atual e controla a ordem de chamada.
- `app/api/websocket.py`: autentica a assinatura e acompanha a conexão WebSocket.
- `app/services/events.py`: guarda assinantes e envia avisos de mudança na fila.
- `app/core/config.py`: lê as configurações opcionais de banco e autenticação.
- `.env.example`: documenta as variáveis previstas, sem credenciais.
- `tests/test_health.py`: verifica o código HTTP e o JSON da resposta.
- `tests/test_config.py`: verifica a leitura das configurações do ambiente.
- `tests/test_queues.py`: verifica a listagem pública com e sem configuração de banco.
- `tests/test_auth.py`: verifica login, acesso protegido e rejeição de tokens inválidos.
- `tests/test_tickets.py`: verifica emissão, prioridade, chamada, fila vazia e concorrência.
- `tests/test_websocket.py`: verifica autenticação, eventos para vários clientes e desconexões.
- `requirements.txt`: lista as dependências da aplicação e do teste.
- `.gitignore`: impede o versionamento do ambiente virtual, caches e arquivos `.env`.

## Dependências

- **FastAPI**: define a API em `app/main.py` e gera sua documentação interativa.
- **Uvicorn**: servidor que executa a aplicação e recebe as requisições HTTP.
- **websockets**: implementação do protocolo WebSocket utilizada pelo Uvicorn
  para atender `/ws`. Não requer um serviço externo.
- **Pydantic**: define e valida o formato da resposta em `app/schemas/queues.py`.
  Já era instalado pelo FastAPI; agora está declarado como dependência direta.
- **pytest**: executa os testes da pasta `tests/`.
- **HTTPX**: utilizado pelo `TestClient` do FastAPI para testar requisições sem iniciar um servidor externo.
- **PyJWT**: assina e valida tokens JWT em `app/services/auth.py`.
- **pwdlib[argon2]**: calcula e verifica hashes Argon2 de senhas; usado no serviço
  de autenticação e no comando de configuração abaixo. O extra `argon2` instala
  a implementação do algoritmo, evitando implementar criptografia manualmente.

## Preparar o ambiente no Windows (PowerShell)

Validado com Python 3.14.2. As versões das dependências diretas estão fixadas
em `requirements.txt` para registrar as versões usadas nesta etapa.

Com Python instalado, execute a partir da raiz do projeto:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

O ambiente virtual mantém as dependências Python isoladas deste projeto.
Os comandos usam seu executável diretamente, sem precisar ativar o ambiente
ou modificar a política de execução do PowerShell.

## Executar

Dentro de `backend/`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Em `app.main:app`, `app.main` indica o arquivo `app/main.py`, e o último
`app` é o objeto FastAPI definido nele. `--reload` reinicia o servidor
quando o código muda durante o desenvolvimento. Use `Ctrl+C` para parar.

- Saúde: http://127.0.0.1:8000/api/health
- Filas: http://127.0.0.1:8000/api/queues
- Documentação interativa: http://127.0.0.1:8000/docs

Para conferir a resposta em outro terminal PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

O resultado deve apresentar `status` com valor `ok`.

## Listagem demonstrativa de filas

`GET /api/queues` é público e retorna HTTP 200 com um array JSON:

```json
[
  {
    "id": "clinica-vida",
    "companyName": "Clínica Vida",
    "unitName": "Unidade Centro",
    "attendantName": "Dr. Carlos Mendes",
    "room": "Consultório 04",
    "serviceName": "Consulta Oftalmologia Geral"
  }
]
```

O fluxo é: `main.py` registra a rota de `api/queues.py`, que chama
`services/queues.py`. O schema `QueueSummary` descreve a resposta e é usado
pelo FastAPI para validá-la e documentá-la em `/docs`.

Os dados estão definidos no código Python e são recriados a cada consulta.
Não há cadastro, alteração ou persistência de filas nesta etapa.
O backend não importa arquivos React nem depende do frontend para iniciar.

Para consultar em PowerShell com o servidor iniciado:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/queues | ConvertTo-Json -Depth 5
```

Para conferir a integração manualmente, mantenha o backend na porta 8000 e
execute `npm run dev` em outro terminal na raiz do projeto (após `npm ci`,
caso as dependências do frontend ainda não estejam instaladas).
Abra http://localhost:5174/empresa/dashboard e confira, na aba Network das
ferramentas do navegador, a resposta 200 de `/api/queues` e seu array JSON.
Faça login com uma conta habilitada no modo de execução escolhido. Após entrar,
o painel deve manter Clínica Vida, Dr. Carlos Mendes e Consultório 04.

A chamada existente do React já aceita esses campos. Essa resposta pública
não inclui pacientes. O painel consulta as senhas separadamente em
`GET /api/tickets?queue_id=clinica-vida`, com autenticação.
As filas demonstrativas do aplicativo cliente continuam locais.
O login empresarial agora exige as credenciais configuradas no backend.
Não há login automático com credenciais fixas. O WebSocket é aberto somente
quando a área empresarial está autenticada.

## Configuração por variáveis de ambiente

Quando presente, `DATABASE_URL` ativa o PostgreSQL para catálogo e senhas.
Sem ela, a API usa dados em memória. O endpoint de saúde verifica o processo.
O inicializador lê `backend/.env` quando ele existe. Consulte o
[guia local](../docs/desenvolvimento/ambiente-local.md) para gerar a configuração e aplicar as migrações.

## Autenticação e escopo operacional

Com PostgreSQL, a API usa as contas habilitadas no banco. A rota
`GET /api/queues/me` retorna as filas operacionais e o papel por unidade.
Para provisionar e validar as contas do piloto, siga o
[roteiro do checkpoint 4.2](../docs/desenvolvimento/ambiente-local.md#validar-autenticação-e-permissões-por-unidade-checkpoint-42).

### Autenticação de desenvolvimento em memória

Esta etapa permite um único usuário empresarial, configurado por ambiente.
Não cria usuários no banco nem oferece cadastro. O login recebe JSON
com `email` e `password`, compatível com o serviço HTTP existente do React.

| Variável | Uso |
| --- | --- |
| `DEMO_USER_EMAIL` | E-mail escolhido para o usuário de desenvolvimento. |
| `DEMO_PASSWORD_HASH` | Hash Argon2 da senha escolhida; não é a senha em texto. |
| `JWT_SECRET_KEY` | Chave aleatória para assinatura, com pelo menos 32 bytes. |

Nenhum valor é preenchido automaticamente. Configuração ausente ou incompleta
faz o login responder `503`, enquanto saúde e filas continuam disponíveis.
O hash não reconhecido também gera `503`. E-mail é comparado sem distinguir
maiúsculas e minúsculas e sem espaços nas extremidades; a senha é preservada.

Atualize as dependências, dentro de `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

No mesmo terminal em que iniciará o servidor, configure seu usuário. O comando
da senha solicita a digitação sem mostrá-la e guarda somente o hash no ambiente:

```powershell
$env:DEMO_USER_EMAIL = Read-Host 'E-mail de desenvolvimento'
$env:DEMO_PASSWORD_HASH = .\.venv\Scripts\python.exe -c "from getpass import getpass; from pwdlib import PasswordHash; print(PasswordHash.recommended().hash(getpass('Senha de desenvolvimento: ')))"
$env:JWT_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

As variáveis valem somente para essa sessão e os processos iniciados nela.
Não há carregamento automático de `.env`. Reinicie o servidor após alterar
as variáveis; gerar outra chave invalida os tokens assinados com a anterior.

Para testar em outro terminal PowerShell, informe o mesmo e-mail e senha:

```powershell
$authCredential = Get-Credential -Message 'Credenciais configuradas no backend'
$loginBody = @{
    email = $authCredential.UserName
    password = $authCredential.GetNetworkCredential().Password
} | ConvertTo-Json
$loginResult = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/login -ContentType 'application/json' -Body $loginBody
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/auth/me -Headers @{ Authorization = "Bearer $($loginResult.access_token)" }
```

O login retorna `access_token`, `token_type: "bearer"` e `user`, contendo
`id: "demo-company"`, seu e-mail e `role: "company"`. A consulta `/me` retorna
esse mesmo usuário. As respostas não contêm senha, hash ou chave secreta.

O JWT dura 30 minutos. O servidor exige assinatura HS256 válida, emissor
`filaflow-dev`, identificação do usuário configurado e os campos de emissão
e expiração. JWT é assinado, não criptografado: seu conteúdo pode ser lido.
Não contém dados secretos. Sem token, com credenciais incorretas ou com token
inválido/expirado, a resposta é `401`. Corpo de login inválido retorna `422`.
Um token enviado quando falta configuração de autenticação recebe `503`.

Em `/docs`, execute o login, copie o `access_token` para **Authorize**
e teste `/api/auth/me`. O botão usa Bearer; não faz login automaticamente.

A função `get_current_user` é uma dependência FastAPI: ela verifica o token
antes de executar `/me`. Outras rotas poderão usá-la em etapas futuras.
`/api/queues` continua público. Não há refresh token, logout no servidor ou
revogação individual; um token emitido permanece válido até expirar, salvo
troca da chave ou do e-mail configurado. A autenticação é destinada ao
desenvolvimento local. O painel empresarial exige login; os acessos de cliente
e profissional continuam demonstrativos.

## Integração do login empresarial (etapa 5)

O formulário existente em `src/components/Company/CompanyLogin.jsx` envia
as credenciais usando `src/services/api.js`. Só uma resposta válida do servidor
libera o painel em `src/App.jsx`. Não há senha padrão nem atalho de demonstração
que contorne o login. Cadastro empresarial e recuperação de senha continuam
indisponíveis; os botões informam essa limitação.

O token e o usuário são armazenados nas chaves existentes `filaflow_token` e
`filaflow_user` do `localStorage`. A senha não é armazenada. Ao acessar a rota
empresarial ou recarregar a página, o frontend consulta `/api/auth/me` antes de
exibir o painel, sem confiar apenas no usuário salvo no navegador.
Se a validação falhar, o formulário reaparece. Uma resposta `401` limpa a sessão
sem tentar autenticar novamente com credenciais de demonstração.

O botão Sair remove a sessão empresarial do navegador. As outras abas recebem
a atualização de armazenamento e também perdem acesso. Isso não revoga o JWT
no servidor: uma cópia do token continua sujeita à validade descrita acima.
O login simulado do cliente deixou de chamar o endpoint empresarial, para não
sobrescrever sua sessão. Os estilos e os demais fluxos demonstrativos foram mantidos.

Para conferir manualmente:

1. Configure o usuário e inicie o backend na porta 8000 conforme as instruções acima.
2. Na raiz do projeto, execute `npm ci` se necessário e depois `npm run dev`.
3. Abra http://localhost:5174/empresa/dashboard. Sem sessão válida, o formulário deve aparecer.
4. Tente uma senha incorreta: deve aparecer uma mensagem de erro, sem abrir o painel.
5. Informe as credenciais configuradas: o painel deve abrir. Recarregue para conferir a restauração via `/api/auth/me`.
6. Abra o painel em outra aba e clique em Sair na primeira. Ambas devem perder o acesso empresarial.
7. Pare o backend e tente entrar: deve aparecer uma mensagem de conexão, sem sucesso simulado.

O backend continua sendo responsável por validar tokens nas rotas protegidas.
A restrição de navegação React não substitui essa validação. Emissão e chamada
estão integradas. A conclusão também é confirmada pelo servidor. O registro de ausência segue pendente.

## Emissão manual de senha (etapa 6)

`POST /api/tickets/manual` exige `Authorization: Bearer <token>` e recebe:

```json
{
  "queue_id": "clinica-vida",
  "customer_name": "Paciente de exemplo",
  "service_name": "Consulta Oftalmologia Geral",
  "is_priority": false
}
```

A resposta é `201 Created`, com esses mesmos campos e `ticket_number` (por exemplo,
`#49`) e `estimated_wait_text: "Aguardando"`. Não há cálculo real de previsão
nesta etapa. Nome e serviço são obrigatórios, aceitam até 150 caracteres e têm
espaços das extremidades removidos. Prioridade é um booleano, opcional com padrão
`false`. Fila desconhecida retorna `404`; dados inválidos, `422`; sem token válido,
`401` (ou `503` se a configuração da autenticação estiver indisponível).

A rota valida o usuário antes de chamar o serviço. O serviço guarda a senha em
uma lista e incrementa o contador dentro de um `Lock`, da biblioteca padrão:
isso impede que duas requisições simultâneas recebam o mesmo número no mesmo
processo. A numeração continua começando em `#49`, conforme a etapa 6, mas a fila
empresarial agora inicia vazia, sem inserir os antigos pacientes demonstrativos.

O painel usa os dados devolvidos pelo servidor. Durante o envio, os campos,
o botão de emissão e o fechamento do modal ficam bloqueados. Se ocorrer erro,
o modal preserva os campos e não adiciona uma senha local. O painel ordena as
senhas pela mesma regra do servidor: prioritárias primeiro, mantendo a ordem de
emissão dentro de cada grupo. Não foi adicionada impressão física, apesar do
texto preexistente do botão.

Limites da memória nesta etapa:

- Execute com um único processo, sem `--workers` múltiplos. Cada processo teria
  seu próprio contador e sua própria lista.
- Reiniciar o servidor, inclusive pelo `--reload`, perde as senhas e reinicia a
  numeração. Recarregue também o painel após reiniciar o backend.
- Recarregar o navegador consulta as senhas e o atendimento atual do servidor.
  Outras abas empresariais autenticadas também recebem avisos via WebSocket.
- Não há repetição automática de POST nem garantia de idempotência. Se a conexão
  cair depois da criação no servidor, a confirmação pode não chegar ao navegador;
  reenviar poderá criar outra senha.

Para conferir manualmente, faça login no painel e clique em **Nova Senha Balcão**.
Preencha nome e serviço, envie e compare o número na fila com a resposta `201`
da aba Network. Repita com prioridade. Depois, com o formulário preenchido,
pare o backend e tente emitir: os campos devem permanecer e nenhuma nova linha
deve aparecer na fila.

## Chamada da próxima senha (etapa 7)

`GET /api/tickets?queue_id=clinica-vida` retorna o estado atual:

```json
{
  "active_ticket": null,
  "remaining_queue": []
}
```

Após emitir senhas, `remaining_queue` contém os objetos de senha em ordem de
chamada. A consulta ocorre ao abrir a área empresarial autenticada e ao recarregar.
Se ela falhar, o painel informa o erro e bloqueia emissão e chamada até recarregar
com sucesso. Os dados do painel não são mais inicializados com pacientes fictícios.

`POST /api/tickets/next?queue_id=clinica-vida` retorna `200` com:

- `called_ticket`: senha chamada, ou `null` quando não há ninguém esperando;
- `active_ticket`: atendimento atual após a operação;
- `remaining_queue`: fila restante na ordem correta.

O servidor atende primeiro as senhas com `is_priority: true`, em ordem de emissão;
depois as demais, também em ordem de emissão. O bloqueio da memória cobre escolha,
retirada e atualização do atendimento, impedindo chamadas duplicadas da mesma senha
por requisições simultâneas. Fila vazia não altera o atendimento atual.

Com PostgreSQL, conclua o atendimento antes de chamar outra senha. O botão **Concluir** atualiza o servidor. **Pular / Ausente** segue pendente.

O painel aguarda a resposta antes de alterar a fila ou anunciar a senha por som.
Uma falha mantém os dados exibidos e apresenta um erro. Não há repetição automática
de chamadas: se uma resposta se perder após o servidor processar o POST, recarregue
para consultar o estado antes de tentar novamente. Enquanto uma emissão ou chamada
estiver em andamento, o painel bloqueia outra dessas operações na mesma aba.
Chamadas distintas feitas em abas diferentes podem avançar mais de uma senha;
o WebSocket atualiza os painéis após cada operação.

Para conferir, emita uma senha normal e duas prioritárias. O botão **Chamar Próximo**
deve chamar as prioritárias na ordem de emissão e depois a normal. Recarregue entre
as chamadas e confira a persistência em memória do servidor. Após esvaziar a fila,
clique novamente: o atendimento atual deve permanecer. Pare o backend antes de uma
chamada e confirme que o painel exibe erro sem avançar a fila local.

## Atualização em tempo real (etapa 8)

Atualize as dependências dentro de `backend/` antes de iniciar o servidor:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

O proxy Vite existente já encaminha `/ws` para a porta 8000. O frontend usa
`ws://` no desenvolvimento HTTP e `wss://` quando a página usa HTTPS.
O navegador envia como primeira mensagem:

```json
{"type": "subscribe", "queue_id": "clinica-vida", "token": "<token obtido no login>"}
```

O token não aparece na URL. O servidor valida a assinatura e a fila antes de
registrar o assinante. Sem uma assinatura válida, nenhum evento de fila é enviado.
Uma assinatura válida recebe `{"type":"READY","queue_id":"clinica-vida"}`.

Após uma emissão, o servidor envia `QUEUE_UPDATED`; após uma chamada efetiva,
envia `TICKET_CALLED`. Os avisos contêm apenas `type` e `queue_id`, sem nomes de
pacientes. Ao receber um aviso, cada painel consulta o estado completo pela API
autenticada. Assim, o servidor continua sendo a fonte dos dados, e uma resposta
HTTP e um evento WebSocket não adicionam a mesma senha duas vezes.
Fila vazia não gera um evento de chamada.

Consultas são agrupadas quando vários avisos chegam juntos. Uma consulta iniciada
antes de uma operação local não sobrescreve sua resposta; o painel consulta
novamente o estado mais recente. A confirmação e o som da chamada permanecem na
aba que executou o comando. Nas demais abas, os dados são atualizados sem repetir
o anúncio sonoro.

O cliente envia `ping` a cada 20 segundos e o servidor responde `pong`, verificando
novamente o token. O token também é verificado antes de cada aviso. Token inválido
ou expirado encerra a conexão com código `1008`; o frontend limpa a sessão e
solicita novo login. O servidor aguarda até 5 segundos pela assinatura inicial e
até 45 segundos entre mensagens. Conexões inativas são encerradas.

Em quedas comuns, o cliente tenta reconectar após 2 segundos. Ao receber outro
`READY`, consulta novamente a fila para recuperar mudanças ocorridas durante a
queda. Se faltar confirmação de conexão ou `pong` por 10 segundos, o cliente
fecha o socket para permitir a reconexão. Sair da conta ou deixar a área empresarial
fecha a conexão e cancela os temporizadores. O painel informa quando a atualização
em tempo real está interrompida.

Para conferir, abra duas abas em `/empresa/dashboard` com uma sessão válida.
Emita uma senha na primeira e veja a linha aparecer na segunda; chame na segunda
e confira o atendimento atual nas duas. Interrompa temporariamente a conexão de
uma aba e confira a recuperação ao reconectar. Ao sair, as conexões devem fechar.
O app de clientes e o consultório profissional continuam demonstrativos nesta etapa.

Os assinantes ficam na memória de um único processo. Use um worker. Após reconectar, o painel consulta o estado atual via HTTP. Com PostgreSQL, as senhas sobrevivem ao reinício da API.

## Testar

Dentro de `backend/`, sem precisar iniciar o servidor:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

Resultado esperado: `61 passed` (incluindo os testes de WebSocket).
Os testes isolam as variáveis
com `monkeypatch`, sem alterar permanentemente o ambiente e sem acessar banco.

Na combinação de versões validada, o Starlette (dependência do FastAPI)
emite um aviso de descontinuação do uso de HTTPX no cliente de testes.
O teste continua funcionando; o aviso não foi ocultado.

Para testar o serviço HTTP e o gerenciamento de sessão, execute na raiz do projeto
(validado com Node.js 24.13.0):

```powershell
node --test tests/auth-api.test.js
npm run build
```

Resultado esperado: 38 testes JavaScript aprovados e compilação concluída.
Os testes usam `node:test`, integrado ao Node, com respostas HTTP simuladas.
Cobrem login, erros, restauração, logout, respostas atrasadas, emissão, chamada e WebSocket,
sem credenciais reais.
Na validação desta etapa também foi usado Edge com Playwright temporário para
exercitar o fluxo completo com o backend local. Playwright não foi adicionado
ao `package.json` ou ao `package-lock.json`.

## Limites desta etapa

Não há persistência em banco.
O piloto usa contas operacionais provisionadas no banco. O modo em memória usa uma conta de desenvolvimento.
A listagem de filas é apenas demonstrativa e não exige autenticação.
O PostgreSQL é opcional para os testes em memória. Para testar persistência, configure `TEST_DATABASE_URL` conforme o guia local.

O login empresarial, a emissão, a consulta, a chamada e a atualização em tempo real estão integrados.
Os demais fluxos continuam
demonstrativos; chamadas a endpoints ainda não implementados não são atendidas
por esta API.
O proxy Vite existente já direciona `/api` para a porta 8000 no desenvolvimento.
Na raiz do monorepo, use o inicializador integrado conforme o guia de ambiente local.

## Referências

- [Testes com FastAPI, pytest e HTTPX](https://fastapi.tiangolo.com/tutorial/testing/)
- [Execução com Uvicorn](https://fastapi.tiangolo.com/deployment/manually/)
- [Modelos de resposta](https://fastapi.tiangolo.com/tutorial/response-model/)
- [Organização de rotas com APIRouter](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [Hashes de senha e JWT com pwdlib e PyJWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [Executor de testes do Node.js](https://nodejs.org/api/test.html)
- [Validação com navegadores no Playwright](https://playwright.dev/docs/browsers)
- [WebSockets no FastAPI](https://fastapi.tiangolo.com/advanced/websockets/)
- [Configuração de WebSocket no Uvicorn](https://www.uvicorn.org/settings/)
