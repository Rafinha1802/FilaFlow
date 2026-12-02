# Proposta de update: cadastros, jornadas, acesso por unidade e previsão

Data: 30 de novembro de 2026. Estado: aprovado para implementação.
O responsável autorizou executar todos os checkpoints e criar um commit
por checkpoint concluído após os testes automatizados. O aceite manual
será realizado ao final, com roteiro consolidado. A aprovação não autoriza
promover o update para Homolog ou main antes desse aceite final.

## 1. Base examinada e limites da análise

As referências remotas foram atualizadas. DEVFrontEnd e Homolog apontam
para 33bc734; DEVBackEnd aponta para 170ea39, já contido nessa base.
O backend das duas bases é equivalente. A sincronização da DEVBackEnd
deve integrar o primeiro checkpoint, para alinhar também contratos e docs.
Homolog e main permanecem congeladas durante este update de desenvolvimento.

A análise de código e a consulta agregada ao PostgreSQL foram somente de
leitura. Não foram executados treino, seeds, migrações ou alterações de
dados. Não foram exportados nomes, e-mails, documentos ou credenciais.
O conjunto local é pequeno e contém tempos de testes não representativos.
Não permite demonstrar precisão clínica ou operacional de um modelo.

O fluxo integrado existente deve ser preservado: a mesma senha passa por
pendência, confirmação, espera, chamada e conclusão. Existem autorização
por unidade/fila, vínculo com cliente, idempotência do pré-check-in e
acompanhamento por eventos. Faltam os cadastros reais, empresa normalizada,
serviços e recursos estruturados, entrada por código, alterações de fila,
avaliações e previsão baseada em dados operacionais.

O acesso de cliente está disponível em /app, mas falta uma entrada clara
na navegação pública. O preview da landing não é uma fonte de dados para
a nova interface. Seus padrões visuais poderão ser extraídos sem herdar
identidades, histórico ou previsões demonstrativas.

## 2. Decisões confirmadas

| Assunto | Decisão |
| --- | --- |
| Primeiro acesso administrativo | Convite de uso único para definir senha; substitui a senha inicial fixa sugerida. |
| Código e QR | Duas representações da mesma credencial da unidade, válida por 24 horas desde a geração. |
| Entrada na fila | Cliente seleciona serviço e gera pedido que aguarda confirmação da recepção. |
| Cancelamento | Cliente pode cancelar sua senha pendente ou em espera. Atendimento ativo exige tratamento operacional. |
| Adiamento | Cliente solicita; cada aprovação da recepção cede uma posição dentro da mesma prioridade. |
| Modelo de atendimento | Fila por prioridade e chegada, com previsão de chamada; sem reserva de horário neste recorte. |
| Capacidade por serviço | Fila compartilhada entre profissionais habilitados naquele serviço, com um atendimento ativo por profissional. |
| Notificações | Internas ao aplicativo, persistidas e recuperadas ao reabrir ou reconectar. |
| Assinaturas | Retirar planos e checkout das jornadas ativas do protótipo. |
| Biblioteca de ML | CatBoost, escolhido pelo responsável após a pesquisa; comparar com a referência estatística. |
| Fluxo de entrega | Implementar apenas nas branches DEVBackEnd e DEVFrontEnd; Homolog somente após todos os aceites do update. |

Interpretar a emissão diária como uma janela móvel: antes de expirar a
credencial atual, uma nova solicitação retorna a mesma emissão. Depois de
24 horas, pode ser criada a próxima. Assim não surgem duas credenciais
ativas ao atravessar a meia-noite. A geração é sob demanda, não obrigatória
em unidades que não a utilizem naquele período. Código e QR têm a mesma
expiração; não são gerados separadamente. O tempo de validade é decidido
pelo servidor. Revogar uma emissão bloqueia seu uso sem criar uma segunda
dentro da janela; o balcão autorizado continua sendo uma alternativa.

O QR identifica uma unidade para entrada no fluxo. Não autentica o cliente
e não comprova presença física, pois pode ser compartilhado. A confirmação
pela recepção permanece a verificação operacional de chegada.

## 3. Jornadas e permissões propostas

### Plataforma e empresa

A plataforma provisiona a empresa e vincula o administrador principal em
uma transação. CPF do responsável e CNPJ/identificação da empresa devem
ter campos separados, validação e apresentação restrita. Esses dados não
serão identificadores públicos, dados de treinamento ou segredos de login.
A forma de identificar pessoa física ou jurídica será explícita no cadastro.

O convite é entregue por e-mail. Uma conta nova define sua senha; uma conta
existente autentica e aceita o novo vínculo, sem trocar a senha nem duplicar
a identidade. Conferir o e-mail destinatário e consumir o convite junto da
criação do vínculo em uma transação, inclusive sob aceitações simultâneas.
O convite não é uma sessão operacional: antes da ativação/aceitação, só
permite concluir aquela etapa. Convites expiram e são consumidos uma vez.
Recuperação de senha, verificação
do e-mail e revogação de sessões integram o ciclo de conta, não uma tela
isolada de cadastro. Mailpit no Docker atende aos testes locais de e-mail;
produção usa transporte configurável, sem credenciais no repositório.

O portal de plataforma exige autorização no backend em cada operação.
Uma URL reservada ou um botão escondido não substituem essa autorização.
Os criadores são provisionados por bootstrap controlado, sem cadastro público
de administrador da plataforma. Esse papel não será uma opção no cadastro
de cliente ou no convite de funcionários.

| Perfil | Escopo proposto |
| --- | --- |
| Administrador da plataforma | Provisionar/suspender empresas e vincular seu responsável principal. |
| Administrador principal | Gerir sua empresa, unidades, serviços, recursos, funcionários e administradores secundários. |
| Administrador secundário | Gerir somente unidades e permissões delegadas; não transferir propriedade ou ampliar seus próprios poderes. |
| Recepção | Emitir/confirmar senhas, gerar ou consultar o acesso da unidade e decidir pedidos de adiamento nas unidades autorizadas. |
| Profissional | Chamar/concluir nas filas atribuídas e consultar conflitos relacionados à sua operação. |
| Cliente | Gerir seu perfil e suas senhas, cancelar quando permitido, solicitar adiamento, consultar histórico e avaliar atendimentos concluídos. |

A delegação administrativa precisa de permissões explícitas e de preservação
do último responsável principal. Funcionários e profissionais são convidados
por e-mail; a mesma pessoa pode ter vínculos distintos em várias unidades.
Uma conta poderá acumular capacidades de cliente e operador, com contexto de
acesso escolhido e validado. Possuir um perfil de cliente não deve apagar
suas permissões operacionais, nem conceder acesso operacional automaticamente.

### Cliente, código e atendimento

O menu público terá Área do cliente e acesso ao cadastro/login, disponíveis
também no menu de celular. O cadastro coleta nome completo, e-mail e senha.
Verificar o e-mail é uma etapa de confirmação, sem exigir novos dados pessoais.

Após autenticar, o cliente digita o código ou lê o QR. Ambos resolvem a mesma
unidade e seus serviços ativos. Ele escolhe o serviço e envia o pré-check-in.
O nome vem do perfil confirmado. O servidor verifica unidade, validade,
serviço e duplicidade na mesma transação. O destino de um QR aberto antes do
login é preservado, mas a validade é novamente verificada ao emitir.

A expiração do código impede novas entradas por aquela credencial; não apaga
senhas, avaliações ou histórico já pertencentes ao cliente. Permitir senhas
simultâneas em unidades diferentes. Proposta para a chave de duplicação:
um pedido aberto por cliente e serviço daquela unidade, mesmo que futuramente
o serviço tenha mais de uma fila. Serviços diferentes não são bloqueados
por essa regra. O backend escolhe a fila, e o cliente não precisa conhecer
seu identificador operacional. No piloto, cada serviço terá uma fila ativa;
filas históricas não devem permitir contornar a regra. Uma restrição adicional
de apenas uma senha por unidade seria uma decisão de produto própria.

A recepção pode informar o e-mail de uma conta verificada. O backend recupera
o nome, vincula a emissão ao cliente e publica a atualização da mesma senha.
Se já existe um pedido pendente para aquele serviço da unidade, a operação reutiliza e
confirma esse registro. Não cria uma segunda senha. Se não houver conta,
orienta o autocadastro/convite; não cria uma conta com senha compartilhada
nem revela uma lista pesquisável de clientes fora da operação autorizada.
O fluxo presencial sem conta pode continuar existindo, claramente separado.

### Cancelamento, adiamento, histórico e avaliações

Cancelamento de pendente/em espera é atômico e registrado com autoria e
horário. Uma corrida com chamada precisa de resposta consistente e recarga
do estado oficial. A mesma senha não pode ficar cancelada e ativa.

Solicitar adiamento não muda a posição. Cada aprovação da recepção cede
uma posição dentro da mesma classe de prioridade, preservando chegada
original e registrando a nova ordem separadamente. A interpretação de
"uma posição por vez" permite nova solicitação após decidir a anterior;
cada movimento exige nova aprovação, sem presumir um limite vitalício
de uma aprovação por senha. Uma solicitação não pode ser aprovada duas
vezes nem haver pedidos pendentes concorrentes para a mesma senha.
Se não houver outro cliente elegível da mesma prioridade para passar à
frente, a operação informa que não há posição a ceder e preserva a ordem.
A aprovação recalcula as previsões de todos os afetados. Não representa
reserva de horário nem bloqueio de chamada até um instante escolhido.

Histórico deve ser paginado e derivado do banco. Uma avaliação de 1 a 5
estrelas pertence a uma senha concluída e ao seu cliente. Proposta inicial:
uma avaliação por senha, editável nas primeiras 24 horas, sem texto livre.
Notas não serão entradas do modelo inicial de duração de atendimento.

## 4. Interface com dados reais e responsividade

Reaproveitar a linguagem visual do preview: cabeçalho de perfil, seleção
por chips de senhas/unidades, cartão principal, etapas de progresso,
posição/pessoas à frente, janela de chamada e navegação inferior no celular.
Não transportar para /app a moldura de celular, valores fixos ou a lógica
demonstrativa de autenticação.

Separar Início, Senhas ativas, Histórico e Perfil em rotas reais. Incluir
entrada por código/câmera e painel de notificações. A API deverá fornecer:

- Identificadores e nomes de empresa, unidade, serviço e recurso quando
  autorizado; estado e versão da senha; origem da emissão.
- Posição e pessoas à frente conforme a política atual de prioridades.
- Horários persistidos, previsão inferior/central/superior, origem da
  estimativa, versão do modelo e instante de atualização.
- Indicadores de possível conflito, pedidos de adiamento e notificações.
- Histórico paginado e avaliação pertencente à senha.

Sem previsão disponível, exibir estado de indisponibilidade ou duração
configurada identificada como tal. Não mostrar percentuais fixos de acurácia.
Dados gerados para testes permanecem no backend de teste; a UI nunca usa
arrays fictícios como substitutos de uma falha do servidor.

Aplicar o mesmo cuidado aos portais de empresa, plataforma, recepção e
profissional: navegação mobile, formulários fluidos, tabelas adaptáveis,
contraste, teclado, foco, estados de erro/carregamento e alvos de toque.
Validar 320/360/390/768/1024/1440 px, zoom e orientação. Isolar estilos por
área para evitar que o CSS do preview controle as páginas operacionais.

Leitura real da câmera exige permissão e contexto seguro. No celular,
acessar um IP local por HTTP não equivale a localhost: preparar HTTPS local
para esse roteiro. Manter digitação de código e leitura pela câmera nativa
do aparelho como alternativas. Testar permissões negadas e câmera ausente.

## 5. Modelo de dados e arquitetura

Manter o backend como monólito modular em camadas: api, schemas, services e
repositories. Adicionar módulos por domínio, evitando concentrar cadastros,
fila e previsão num único script. Workers de tarefas e ML usam contratos
próprios; não é necessário separar as regras de fila em microserviços.

```mermaid
erDiagram
    COMPANIES ||--o{ UNITS : possui
    ACCOUNTS ||--o{ COMPANY_MEMBERSHIPS : administra
    COMPANIES ||--o{ COMPANY_MEMBERSHIPS : autoriza
    ACCOUNTS ||--o{ UNIT_MEMBERSHIPS : opera
    UNITS ||--o{ UNIT_MEMBERSHIPS : recebe
    ACCOUNTS ||--o| CLIENT_PROFILES : identifica
    UNITS ||--o{ UNIT_SERVICES : oferece
    UNITS ||--o{ UNIT_ACCESS_CODES : emite
    UNIT_SERVICES ||--o{ QUEUES : organiza
    QUEUES ||--o{ TICKETS : recebe
    ACCOUNTS ||--o{ TICKETS : acompanha
    TICKETS ||--o{ TICKET_EVENTS : registra
    TICKETS ||--o| TICKET_RATINGS : avalia
    TICKETS ||--o{ FORECAST_SNAPSHOTS : estima
```

O diagrama mostra o núcleo proposto; vínculos de cliente em tickets são
opcionais para atendimento presencial sem conta. Recursos/profissionais,
convites, pedidos de adiamento, notificações, outbox, jobs e registro de
modelos completam o domínio nos checkpoints correspondentes.

Normalizar companies e units.company_id; não inferir que nomes iguais
representam a mesma empresa. Migrar com mapeamento explícito. Preservar
IDs e histórico e usar migrações novas após 005, sem reescrever as antigas.
Substituir nomes livres de atendimento por serviços persistidos, com nome
histórico preservado no ticket quando houver edição de catálogo.

Registrar início/fim, operador/recurso, pausas e capacidade de atendimento.
Cada serviço da unidade possui uma fila compartilhada pelos profissionais
habilitados a executá-lo. Profissionais de especialidades diferentes não
compartilham indiscriminadamente as mesmas senhas. A habilitação é uma
relação persistida entre profissional, unidade e serviço, validada no servidor.

A fila pode ter vários atendimentos ativos, cada um associado a um
profissional/recurso distinto. Uma pessoa não pode atender simultaneamente
em duas filas por possuir várias habilitações. Capacidade considera
profissionais habilitados e disponíveis, não o total de contas cadastradas.
A recepção/administração pode coordenar a chamada conforme permissão,
mas deve associá-la a um recurso habilitado e disponível. Evitar
atribuições cruzadas entre empresas.

O contrato atual contém active_ticket singular. A migração precisa oferecer
a coleção de atendimentos ativos da fila e o atendimento do profissional
atual, preservando as proteções durante a transição dos consumidores.
Cada atendimento terá identificador estável de ticket, serviço e recurso;
o resultado de uma chamada continua identificando somente a senha chamada
naquela operação. Concluir deve afetar o próprio atendimento ou um atendimento
sob coordenação explicitamente autorizada, preservando os demais ativos.
Revisar a exclusividade atual por fila para exclusividade por recurso,
com chamada concorrente transacional: a mesma senha não pode ser entregue
a dois profissionais. Atualizar frontend, WebSocket, migração e testes
antes de habilitar capacidade maior que um. A previsão considera servidores
paralelos e as habilitações compartilhadas entre serviços, sem duplicar
a disponibilidade de um mesmo profissional.

Na migração dos atendimentos legados ainda ativos, reconciliar seus recursos
com mapeamento validado; não deduzir a identidade do profissional de um nome
livre. A mudança das restrições precisa conservar a exclusividade durante
toda a implantação. Definir no contrato posição como ordem na classe de
prioridade e pessoas à frente como senhas elegíveis em espera anteriores;
com capacidade paralela, esse número não representa quantidade de chamadas
que todos os profissionais ainda precisam executar antes da vez do cliente.

Contratos candidatos, sujeitos ao desenho do checkpoint: cadastro e
ativação de conta; provisionamento de empresa; CRUD de unidades/serviços;
convites e vínculos; criar/consultar emissão de acesso; resolver código;
emitir por e-mail; solicitar/aprovar adiamento; cancelar; histórico;
avaliar; obter previsões e notificações. Criar/renovar acesso será operação
de escrita explícita, não um GET com efeitos colaterais.

## 6. Previsão, dados e treinamento

### Pesquisa e escolha confirmada

Em 30 de novembro de 2026, o responsável escolheu CatBoost. A implementação
planejada começa com MultiQuantile e avaliação contra a referência
estatística. LightGBM e XGBoost permanecem no registro da pesquisa, sem
obrigação de instalação ou implementação neste update. A escolha da
biblioteca não antecipa o resultado da avaliação nem a promoção do modelo.

| Candidato | Benefício para avaliação | Limite |
| --- | --- | --- |
| CatBoost MultiQuantile | Categorias como serviço, unidade e recurso; vários quantis no mesmo objetivo. Escolha confirmada para implementação. | Poucos dados continuam causando sobreajuste; MultiQuantile usa CPU. |
| LightGBM Quantile | Concorrente para comparar erro, custo e latência; suporte a categorias e controles de regularização. | Ajuste por quantil e controle rigoroso para categorias raras; quantile comum não trata censura. |
| XGBoost Survival AFT | Permite modelar tempos com observações concluídas e censuradas, como atendimento ainda aberto no corte. | Exige definir corretamente evento, censura e distribuição; não é automaticamente mais preciso. |

CatBoost também possui SurvivalAft, que poderá ser avaliado dentro da
biblioteca escolhida se o tratamento de censura justificar esse objetivo.
A promoção da versão treinada depende de avaliação temporal no problema
real e comparação com a referência estatística.

Separar duração do serviço, espera até chamada e tempo restante de um
atendimento ativo. A duração prevista alimenta um motor de fila que
considera prioridade, chegada, capacidade, recursos compartilhados,
pausas, funcionamento e adiamentos aprovados. Para intervalos agregados,
usar simulação/amostragem de distribuições quando houver suporte de dados;
somar os limites superiores de várias durações não calcula corretamente
o quantil superior da espera total.

Começar com baseline de duração configurada e estatística histórica por
serviço/unidade/recurso, com fallback dentro da empresa. Sempre informar
a origem e a atualização da estimativa. Não chamar toda estimativa de IA.
Nos atendimentos ativos, considerar o tempo já decorrido; estimar restante
sem produzir valores negativos ou pressupor que ultrapassar a mediana
significa conclusão imediata.

O conflito é uma regra sobre as janelas previstas de um mesmo cliente.
Proposta inicial: considerar tempo previsto de atendimento e margem fixa
de deslocamento configurável, começando com 15 minutos em dados de teste.
Isso não é cálculo de trajeto. A unidade só vê o aviso ligado à sua operação;
o cliente vê o detalhe das próprias senhas. Não revelar a outra empresa,
especialidade ou histórico ao operador sem necessidade/autorização.

Alertas não cancelam nem mudam a fila automaticamente. Notificar cliente
e equipe autorizada, evitando repetição excessiva quando as previsões
oscilarem. Criar caixa persistida de notificações, com eventos em tempo
real e recuperação após reconectar ou reabrir o aplicativo. A entrega com
app fechado por Web Push e os canais WhatsApp/SMS ficam para outro update.

### Dados atuais e dados sintéticos

Criar um extrator somente de features necessárias: tempos, política de
prioridade, contexto operacional e identificadores internos controlados.
Excluir nomes, e-mails, CPF/CNPJ, credenciais e textos clínicos. Não usar
informação futura como feature de uma previsão anterior. Conservar o dado
original e registrar decisões de qualidade, sem descartar automaticamente
um atendimento apenas porque é longo.

Separar dados observados, testes legados e dados sintéticos em manifests
versionados. O subconjunto local permite validar o extrator; ainda não é
referência de desempenho. Gerar uma base fictícia reproduzível de cenário,
por exemplo três empresas com duas unidades, serviços, profissionais,
prioridades, pausas, cancelamentos e dias de pico. Manter essa base e os
artefatos em ambiente próprio, fora do versionamento de dados privados.
Não semear dados sintéticos no banco de trabalho sem uma escolha explícita.

Treinar um modelo experimental com esses dados de laboratório é viável.
Sua avaliação deve identificar a origem sintética e não sustentar uma
promessa de precisão real. A avaliação final precisa de períodos reais
posteriores, não de uma divisão aleatória da mesma simulação.

### Semanal e avaliação

O job semanal gera uma versão candidata, não altera pesos em produção
incondicionalmente. Registrar corte dos dados, features, configuração,
versões, seed, métricas, artefato e modelo anterior. Um único agendador
durável deve reclamar cada execução; reiniciar a API não deve perder ou
duplicar o treinamento. O horário semanal será configurável.

Usar cortes de calendário treino/calibração/teste futuro e várias janelas,
sem pôr snapshots do mesmo ticket em lados incompatíveis. Dados abertos
no corte podem ser censurados; cancelamento/abandono não será tratado
automaticamente como atendimento normal concluído ou censura inocente.

Medir MAE da previsão central, pinball loss por quantil, cobertura e largura
do intervalo e resultados por serviço/unidade. P10–P90 tem cobertura nominal
de 80%, que precisa ser medida, não é acurácia garantida. Para AFT, avaliar
também métricas apropriadas à censura e calibração; ranking sozinho não basta.

Primeira promoção é manual. Depois, critérios aprovados podem automatizar
a promoção: comparação com baseline e versão vigente, dados suficientes,
calibração e ausência de regressões materiais. Se o candidato piorar ou
faltarem dados, manter a versão anterior/baseline. Implementar rollback.

## 7. Paralelismo e crescimento

| Ponto | Técnica proposta | Motivo e limite |
| --- | --- | --- |
| Repositórios SQL | Pool de conexões limitado no lifespan. | Reutiliza conexões antes de adicionar threads; considerar todos os processos no orçamento do PostgreSQL. |
| HTTP com SQL síncrono | Manter execução em threads do framework. | FastAPI/Starlette já oferecem esse caminho; não aninhar um executor por requisição. |
| Notificações e provedores bloqueantes | ThreadPoolExecutor limitado em worker de I/O, quando não existir cliente assíncrono adequado. | Sobrepor esperas independentes; timeout, retry e deduplicação; conexão própria por tarefa. |
| Treino, simulação e features pesadas | Worker separado e ProcessPoolExecutor para lotes CPU medidos. | Evitar bloquear a API; funções importáveis e dados serializáveis; não transportar conexões/sockets. |
| Inferência/previsões | Lotes pequenos e jobs por versão de fila, agrupando eventos repetidos. | Não treinar por requisição; descartar resultados de contexto antigo antes de publicá-los. |
| Chamar, confirmar, cancelar e adiar | Transação e controle de concorrência no PostgreSQL. | Preservar ordem e exclusividade; paralelizar unidades independentes, não transições conflitantes. |
| WebSockets entre workers | Outbox transacional e distribuição compartilhada de eventos. | Memória local não é barramento; cada processo precisa receber os eventos autorizados. |

Para o primeiro desenho, avaliar PostgreSQL outbox + LISTEN/NOTIFY como
transporte de despertar. NOTIFY sozinho não é armazenamento durável;
replay e recuperação dependem do outbox/consulta oficial. Introduzir Redis
somente se medição e operação justificarem. Publicar depois da confirmação
da transação, com consumidores idempotentes e filas limitadas por socket.

Treinamento nativo já pode usar threads. Limitar processos simultâneos
multiplicados por threads internas às CPUs reservadas, com margem para API
e banco. Medir consumo de memória, p50/p95/p99, throughput, espera do pool,
reconexão e latência de eventos antes e depois. Não prometer ganho sem benchmark.

Criar/fechar executores no ciclo de vida do worker, não a cada requisição.
No Windows, exercitar spawn e proteção do ponto de entrada. Não usar APIs
novas de Python 3.14 como requisito: a venv analisada usa Python 3.11.9.
Validar a mesma política em Windows local e containers Linux. Dependências
de ML ficam em imagem/extra próprio para não pesar na instalação da API.

## 8. Checkpoints, commits e aceites

Cada linha é um recorte de revisão; pode ser dividida em commits menores
se isso melhorar o teste manual. Código do backend nasce na DEVBackEnd e
do frontend na DEVFrontEnd. O conjunto de dois checkouts pode ser testado
localmente sem promover mudanças à Homolog. Definir base de contratos e
sincronizar somente commits aprovados quando uma interface depender deles.

| Checkpoint | Branch | Entrega | Verificação automatizada e manual obrigatória |
| --- | --- | --- | --- |
| 7.0 | Ambas DEV | Alinhar base, congelar contratos e criar roteiro de regressão, banco de teste e bootstrap local. | Reexecutar a jornada atual com API/DB; conferir diferenças de branches e preservação de dados. |
| 7.1 | DEVBackEnd | Empresas, unidades, serviços, recursos, habilitações e migração aditiva; contratos de fila compartilhada e pool SQL inicial. | Migrar banco vazio e legado; concorrência, habilitação por serviço e isolamento. Conferir empresas/unidades no DBeaver. |
| 7.2 | DEVBackEnd | Provisionamento restrito, convites, cadastro cliente, confirmação de e-mail e recuperação de conta. | Convite expirado/reutilizado, corrida de e-mail e papéis. Simular os acessos via API/Mailpit. |
| 7.3 | DEVFrontEnd | Portal da plataforma e gestão real da empresa/unidades/serviços/equipe. Remover planos do caminho ativo. | E2E de provisionamento e delegação; operar empresas diferentes no desktop e celular. |
| 7.4 | DEVFrontEnd | Menu cliente, rotas, cadastro/login, ativação e perfil responsivos. | Cadastro e convite reais, destino após login, erros e sessões. Validar por perfis separados. |
| 8.1 | DEVBackEnd | Código/QR 24h, resolução de unidade, idempotência de emissão por e-mail e eventos persistidos. | Relógio controlado, geração concorrente, fronteira de expiração, ticket da unidade correta e sem duplicação. |
| 8.2 | DEVFrontEnd | QR/código real, unidade → serviço → pré-check-in e balcão vinculado ao e-mail. | Leitura de câmera/entrada manual, HTTPS em celular, cadastro após QR e atualização no app do cliente. |
| 8.3 | DEVBackEnd | Chamada por recurso habilitado, múltiplos ativos e migração/compatibilidade dos contratos. | Duas chamadas simultâneas recebem senhas diferentes; recurso já ativo e serviço incompatível são negados; concluir um atendimento preserva os demais. Reconciliar ativos legados. |
| 8.4 | DEVFrontEnd | Painel, recepção, consultório e telão consomem os múltiplos atendimentos ativos. | Dois profissionais atendem o mesmo serviço em sessões separadas; conferir identificação do próprio atendimento, atualização no cliente e preservação dos outros ativos após conclusão. |
| 9.1 | DEVBackEnd | Cancelamento, cessão de uma posição por aprovação, histórico, avaliações e notificações persistidas. | Corridas de chamada com cancelamento/cessão, aprovação repetida idempotente, prioridade, autoria, paginação e avaliação somente do titular. |
| 9.2 | DEVFrontEnd | App semelhante ao preview com cartões reais, múltiplas unidades, histórico, estrelas e ações. | E2E sem fallback fictício; recarga, reconexão, erros e sessões independentes; aprovação visual em celular. |
| 10.1 | DEVBackEnd | Instrumentação e baseline de previsão, capacidade, recursos e conflito de janelas. | Casos de fila conhecidos, sem tempos negativos, isolamento entre empresas e rastreio da origem da estimativa. |
| 10.2 | DEVFrontEnd | Intervalos de previsão e avisos para cliente e equipe, com tratamento de indisponibilidade. | Alterar fila/atraso e conferir atualização; solicitar adiamento sem mudar a fila até aprovação. |
| 11.1 | DEVBackEnd | Extrator de features, fábrica sintética e treino experimental CatBoost comparado à referência estatística. | Reprodutibilidade, ausência de dados pessoais, teste temporal e relatório separado real/sintético. Inspecionar previsões de laboratório. |
| 11.2 | DEVBackEnd | Worker de previsão/treino, agendamento semanal, registro de modelos e promoção controlada. | Disparar job de teste sem esperar uma semana, repetir/reiniciar, rejeitar regressão e testar rollback. |
| 12.1 | DEVBackEnd | Ajustar pools, executores e distribuição entre processos com testes de carga. | Dois workers e clientes em processos distintos; medir limites e falhas. Conferir a jornada sob carga controlada. |
| 12.2 | DEVFrontEnd | Auditoria responsiva/acessível de todos os portais e estados de conexão/notificação. | Navegadores móveis, teclado, zoom, câmera recusada, textos longos e regressão visual. |
| 12.3 | Ambas DEV | Regressão completa, documentação operacional, migração/recuperação e fechamento do update. | Testes Python/JS/E2E com PostgreSQL; jornada de ponta a ponta aprovada pelo responsável antes da integração. |

Para cada commit: preparar diff e documentação, executar os testes relevantes
e criar o commit do checkpoint concluído. Por instrução posterior do
responsável, os testes físicos foram concentrados no final do update.
Manter evidências de execução e um manual consolidado; não registrar
aprovação manual antes de ela ocorrer. O aceite final antecede a integração.
Não juntar uma migração destrutiva e uma reescrita visual numa única revisão.

E2E usará backend e PostgreSQL de teste reais. Manter testes unitários de
contrato, mas não tratar fetch simulado ou SSR como demonstração suficiente
da jornada. Cobrir duas empresas, duas unidades por empresa e uma conta com
mais de um vínculo; não expor dados de outra empresa ao operador.

Propostas de mensagens: feat(identity), feat(organizations), feat(unit-access),
feat(tickets), feat(client), feat(forecast), perf(workers). O corpo registra
a regra implementada, migração/compatibilidade, testes e aceite correspondente.

Ao encerrar o update, abrir PRs para Homolog e validar em banco separado.
Somente após o aceite integrado será proposto PR para main. Novas dúvidas
de produto ou limites de dados devem atualizar esta proposta e seu histórico.

## 9. Consolidação das decisões adicionais

Em 30 de novembro de 2026, o responsável confirmou fila compartilhada
preservando o serviço especializado do profissional, adiamento de uma
posição por vez sem alterar prioridade e notificações internas com
recuperação ao reabrir. Essas decisões estão incorporadas nas seções
de jornada, dados, previsão e checkpoints.

Detalhes de política descritos como propostas, incluindo margem de conflito
e janela de edição da avaliação, continuam ajustáveis. A interpretação de
novas cessões mediante novas aprovações está explícita para revisão.
Não restam as três dúvidas de negócio apresentadas. O responsável aprovou
a implementação integral e os commits por checkpoint, com testes manuais
ao final. O progresso real e as pendências serão registrados no histórico.

## 10. Fontes primárias consultadas

- [OWASP: recuperação e convites de acesso](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)
- [MDN: câmera e contexto seguro](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)
- [CatBoost: objetivos de regressão e quantis](https://catboost.ai/docs/en/concepts/loss-functions-regression)
- [CatBoost: categorias](https://catboost.ai/docs/en/features/categorical-features)
- [LightGBM: parâmetros e objetivo quantile](https://lightgbm.readthedocs.io/en/stable/Parameters.html)
- [XGBoost: sobrevivência AFT](https://xgboost.readthedocs.io/en/stable/tutorials/aft_survival_analysis.html)
- [scikit-learn: intervalos quantílicos](https://scikit-learn.org/stable/auto_examples/ensemble/plot_gradient_boosting_quantile.html)
- [Python: executores na versão 3.11](https://docs.python.org/3.11/library/concurrent.futures.html)
- [FastAPI: concorrência](https://fastapi.tiangolo.com/async/)
- [Psycopg: pools](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)
- [PostgreSQL: NOTIFY](https://www.postgresql.org/docs/current/sql-notify.html)

As fontes descrevem capacidades e restrições técnicas. A escolha do primeiro
modelo, o desenho do produto e as políticas de promoção são recomendações
de engenharia deste plano e permanecem sujeitos à avaliação local.
