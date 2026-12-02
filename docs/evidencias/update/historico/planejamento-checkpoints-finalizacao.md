# Registro do update final e preparação de Homolog

## Escopo aprovado

Depois da validação do update de jornadas, a revisão da página pública mostrou que vários atalhos apontavam para o portal do cliente, inclusive ações relacionadas a preços ou assinatura que não fazem parte do protótipo operacional. Também foi identificada a acumulação de registros E2E no PostgreSQL separado. O responsável aprovou cinco checkpoints antes da rodada final de testes físicos, mantendo as alterações nas branches `DEVBackEnd` e `DEVFrontEnd` até a integração em `Homolog`.

As decisões confirmadas são: manter doze identidades fictícias persistentes — um criador de plataforma, um responsável pela Clínica Vida, duas pessoas de recepção e dois profissionais em cada uma das unidades Centro e Norte, além de dois clientes —; adotar endereços de e-mail demonstrativos novos e coerentes; e trocar o rótulo ambíguo “Entrar” por “Acesso da equipe”. O protótipo não receberá nomes, credenciais ou documentos de pessoas reais.

Antes da implementação, as pontas atuais das branches de desenvolvimento foram reunidas em `DEVsBACKUP` e publicadas como ponto de restauração. `Homolog` e `main` não foram alteradas nesta preparação.

## Checkpoint 1 — inventário demonstrativo

Na `DEVBackEnd`, foi criado um seed idempotente para a Clínica Vida fictícia, com duas unidades, um serviço/fila por unidade e recursos para os profissionais. O reset só aceita `temfyla_update` em `127.0.0.1:5434`, conserva a tabela de migrações e repõe as doze contas. Senhas são lidas dos arquivos locais ignorados e não são impressas.

Os sete testes focados de inventário e isolamento passaram. O script não foi executado contra o PostgreSQL ativo nesta etapa; o reset permanece reservado ao laboratório.

## Checkpoint 2 — ciclo de vida dos dados E2E

Na `DEVFrontEnd`, a suíte Playwright passa a pedir uma reinicialização controlada do laboratório antes do primeiro cenário e depois do último. Essa rotina trunca apenas tabelas de aplicação no banco de teste permitido e recria o inventário demonstrativo; assim, resultados parciais de uma execução interrompida são removidos na execução seguinte, e dados dos testes não permanecem após a conclusão normal da suíte.

O helper agora valida host local, porta 5434 e nome `temfyla_update`. A rotina também falha de forma explícita se Python, ambiente ou backend esperado não estiverem disponíveis. Nenhum registro de banco foi apagado nesta etapa.

## Checkpoint 3 — entradas da página pública

A revisão de navegação removeu “Aplicativo” do menu principal como atalho para
o portal do cliente. Os botões promocionais que antes levavam a `/app` agora
permanecem na página e conduzem à explicação do produto. O rodapé faz o mesmo
com “Como funciona”; a entrada do cliente no rodapé foi retirada para não
duplicar a ação operacional no conteúdo promocional. A ação destacada “Área do
cliente” continua levando ao portal, e “Acesso da equipe” identifica a rota
operacional que aceita os diferentes papéis autorizados.

Foi acrescentado um cenário Playwright que verifica os dois destinos a partir
da landing page. Ele depende da execução integrada com o laboratório, descrita
no checkpoint 2.

## Checkpoint 4 — documentação de operação e integração

Os READMEs da raiz e do backend foram atualizados como páginas de apresentação:
mantêm o resumo do produto e da API, e encaminham os detalhes para os guias de
instalação, arquitetura, testes e histórico. O manual atual reúne os doze
usuários fictícios, serviços locais, passos de Swagger e DBeaver e resultados
esperados; roteiros que descreviam contratos antigos foram movidos para
docs/legacy/ e marcados como históricos.

O seed ganhou uma preparação não destrutiva para criar ou atualizar as contas
sem apagar registros do laboratório. O reset, que remove dados temporários,
continua isolado em temfyla_update na porta 5434. O inicializador passa a
usar os arquivos e serviços do checkout integrado quando executado em
Homolog, em vez de preferir um worktree DEVBackEnd que ainda exista.

Os testes automatizados deste checkpoint verificam o seed, os limites do reset,
a suíte JavaScript, a compilação do frontend e a sintaxe dos helpers Python. A
execução de E2E com banco real depende de validar o serviço Docker do laboratório;
não se deve inferir que o banco foi limpo ou reinicializado sem essa execução.

## Checkpoint 5 — integração local na Homolog

As pontas locais DEVBackEnd (7ef04cd) e DEVFrontEnd (96f7ba9) foram
integradas em Homolog, preservando os commits de cada trilha e criando merges
separados. O conflito em .gitignore foi resolvido pela união das regras de
cache e artefatos. Os dois registros novos de checkpoint acompanharam a
reorganização aprovada de docs/historico/ para
docs/evidencias/update/historico/. A integração permaneceu local: não houve
push, PR nem promoção para main.

Validação automatizada na composição integrada: npm test — 76 passaram;
npm run build — compilação concluída; suíte Python — 78 passaram e 26 testes
que exigem PostgreSQL foram pulados após desabilitar explicitamente as URLs de
banco. O aviso remanescente é a depreciação conhecida do cliente HTTP do
Starlette. npm run test:e2e -- --list encontrou 11 cenários em 9 arquivos.
A execução dos cenários não foi feita porque a rotina inicializa e limpa o
banco de laboratório, que pode conter dados manuais do responsável.

O roteiro físico permanece pendente. O aceite pertence ao responsável e será
registrado após simular cliente, recepção, profissional e plataforma em sessões
separadas. A integração não implica que essas jornadas já foram aprovadas
manualmente.

## Aprovação e evidências

O responsável decidiu executar os testes automatizados e registrar um commit ao fim de cada checkpoint, concentrando a validação física no fim da rodada. Os commits técnicos ficam nas branches correspondentes; somente após concluídos e validados serão integrados em `Homolog`. A aceitação manual continua pertencendo ao responsável e não será indicada como concluída por evidências de build ou Playwright.
