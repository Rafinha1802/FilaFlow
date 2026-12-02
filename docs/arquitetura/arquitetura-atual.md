# Arquitetura atual

O monorepo mantém React/Vite na raiz e FastAPI em backend/. A aplicação é um
monólito modular, com PostgreSQL como fonte oficial e worker separado para
cálculo/treino. Camadas lógicas não equivalem a três implantações obrigatórias:
HTTP, domínio e infraestrutura se organizam dentro da API; banco e worker
possuem processos próprios. É uma organização em camadas e módulos, sem
pretensão de uma arquitetura N-Tier distribuída para cada responsabilidade.

## Frontend

App.jsx compõe rotas. pages/ contém entradas por público; componentes
exclusivos ficam em components/exclusivos e apresentações reutilizadas em
components/compartilhados/produto. OperationsPage reúne o fluxo de recepção e
consultório por serviço; ClientJourney compõe entrada, cartões e histórico.
TicketCard, ForecastCard, Inbox e UnitAccess têm responsabilidades próprias.
O telão usa a coleção oficial de ativos sem apresentar nomes dos clientes.

useV2Session valida o contexto client/operator/platform. v2Api centraliza HTTP,
revisões de sessão e identificadores idempotentes. useV2Data reconcilia dados
com a API; v2Events compartilha um socket por contexto, mantém cursor e agrupa
rajadas de replay. Polling recupera o estado se o transporte de eventos cair.
Não há fallback de dados demonstrativos nas jornadas operacionais novas.

O roteamento continua na History API, por routes.js/historyRouter.js e
useAppRouter; uma biblioteca externa não foi necessária. Na implantação,
o servidor deve encaminhar URLs de páginas para index.html. A demonstração
pública permanece separada em useLandingDemo e componentes exclusivos da
landing; seus dados não autenticam nem geram senhas reais.

## Backend e transações

/api/v2 recebe e valida os contratos novos. app/v2 distribui identidade,
organizações, acesso à unidade, tickets, atendimento, ciclo e eventos em
módulos de domínio. As consultas SQL parametrizadas e as transações permanecem
próximas da regra, usando a infraestrutura de conexão de core/database.py.
A API legada conserva seus schemas/services/repositories para a transição.
Não existe uma camada de repositório artificial envolvendo cada consulta nova.

Empresa possui unidades; unidade oferece serviços; cada serviço possui uma
fila compartilhada. Profissionais têm recursos e habilitações explícitas.
Restrições e locks SQL garantem uma senha por chamada e um ativo global por
pessoa. Convites não transferem propriedade por nome; empresas legadas exigem
reconciliação explícita e ativos antigos sem recurso são sinalizados.

Migrações 006–013 são aditivas sobre a jornada anterior. A referência de duração
conhecida ao iniciar o atendimento é preservada para não usar alterações
futuras de catálogo como feature histórica. O ledger recusa alterar scripts
já aplicados. O laboratório tem database/volume/configuração próprios.

## Previsão e execução

A referência configurada/histórica persiste snapshots e enfileira trabalho por
versão. O worker usa ProcessPoolExecutor com spawn para simulação e CatBoost;
conexões não atravessam processos. Jobs têm lease, heartbeat e token de
reclamação. Publicação velha é descartada. Treino semanal produz candidato,
não promoção automática. Artefatos ficam em diretório confiável e fora do Git.

O executor I/O limitado sobrepõe SMTP independente. A API utiliza pool SQL
local ao processo; o dimensionamento soma todos os workers. WebSockets
revalidam autorização e consultam outbox persistido, funcionando entre
processos Windows/Linux. NOTIFY é complementar; perder um sinal não perde o
estado oficial. Avisos de conflito se limitam à unidade autorizada.

Este desenho foi verificado no laboratório. TLS, deploy, backup, retenção,
monitoramento e limites de capacidade precisam da configuração do ambiente
real. O [manual do update](../desenvolvimento/manual-validacao-update.md)
separa verificações automatizadas do aceite físico ainda pendente.
