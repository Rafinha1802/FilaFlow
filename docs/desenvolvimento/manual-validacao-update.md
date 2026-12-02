# Manual de validação — cadastros, jornadas e previsão

2 de dezembro de 2026. Release candidata integrada localmente em Homolog;
aceite físico pendente. Use somente dados fictícios. Esta branch ainda não foi
publicada nem promovida para main.

Validação automatizada: 76 testes JavaScript aprovados; build concluído; suíte
Python com 78 aprovados e 26 testes que precisam de PostgreSQL pulados, pois a
validação local foi executada sem configurar conexão de banco; 11 cenários
Playwright foram coletados. O aviso remanescente é a depreciação conhecida do
cliente de testes Starlette. Os cenários Playwright não foram executados porque
sua preparação reinicializa o banco de laboratório. Este documento orienta o
aceite físico; nenhum teste manual abaixo está presumido como aprovado.

## 1. Iniciar o laboratório integrado

Execute na raiz do clone integrado de `Homolog`, com Docker Desktop/Docker
Engine iniciado. Em worktrees separados, o inicializador localiza o checkout
`DEVBackEnd` e usa o frontend da `DEVFrontEnd`; encerre serviços antigos que
ocupem as portas 5174 ou 8001.

```powershell
git status --short --branch
git worktree list
npm ci
& './backend/.venv/Scripts/python.exe' scripts/iniciar_update.py --prepare --ml
```

Neste ambiente, as duas venvs já foram preparadas e testadas. Para reinstalar
o ambiente ML, em outro terminal na raiz:

```powershell
$ApiPython = Join-Path (Get-Location) 'backend/.venv/Scripts/python.exe'
$BackRoot = & $ApiPython -c "from scripts.iniciar_update import backend_checkout; print(backend_checkout())"
$MlPython = Join-Path $BackRoot 'backend/.venv-ml/Scripts/python.exe'
& $MlPython -m pip install -r (Join-Path $BackRoot 'backend/requirements-ml.txt')
```

Se a venv ML não existir, crie-a antes: `py -3.11 -m venv` seguido do caminho
`backend/.venv-ml` dentro de `$BackRoot`. A venv da API precisa dos requisitos
`backend/requirements.txt` do checkout atualizado. Não instale CatBoost na
venv da API para corrigir um erro do worker.

O script `--prepare` cria arquivos privados somente se estiverem ausentes,
inicia o laboratório, aplica as migrações numeradas e prepara/atualiza as
doze contas fictícias. A opção preserva dados e senhas já definidos. `--ml`
inicia também o worker com duas tarefas CPU e uma thread nativa por tarefa,
dentro do orçamento da máquina. Ctrl+C encerra os processos filhos; o volume
do banco permanece. O comando `--smoke-test` verifica a inicialização e encerra
sozinho.

Para remover registros acumulados no laboratório antes do aceite manual, rode
`npm run test:e2e` depois de iniciar o backend. O global setup e o teardown da
suíte limpam as tabelas de aplicação e recompõem as doze contas; a execução
Playwright precisa terminar normalmente para a limpeza final. Se foi
interrompida, a próxima execução começa limpando novamente. Nunca execute esse
comando enquanto estiver preservando dados manuais do laboratório.

| Serviço | Endereço local |
| --- | --- |
| Aplicação | http://localhost:5174 |
| Swagger da API nova | http://127.0.0.1:8001/docs, seção /api/v2 |
| Caixa de e-mails Mailpit | http://localhost:8025 |
| PostgreSQL de laboratório | 127.0.0.1:5434, database temfyla_update, usuário temfyla |

A senha do banco e as credenciais das contas demonstrativas estão no arquivo
privado `.env.update` do checkout backend. `PLATFORM_EMAIL` e
`PLATFORM_PASSWORD` identificam a conta da plataforma; `DEMO_ACCOUNTS_PASSWORD`
é usada pelas outras onze contas. Abra o arquivo apenas localmente; não copie
seu conteúdo em prints, commits ou mensagens. Os `.env` anteriores e o banco
da porta 5433 continuam separados. O laboratório já contém cadastros
fictícios seedados; os testes E2E removem os dados temporários ao concluir.
O reset do laboratório apaga os registros de aplicação mas conserva o volume
e o histórico de migrações.

### Contas permanentes da demonstração

| Papel | Conta(s) | Acesso esperado |
| --- | --- | --- |
| Plataforma | `PLATFORM_EMAIL` do arquivo local | Provisiona empresas fictícias; somente contexto `platform` |
| Responsável | `responsavel@clinica-vida.example.invalid` | Gerencia a Clínica Vida e suas unidades |
| Recepção · Centro | `recepcao.centro.01@clinica-vida.example.invalid`, `recepcao.centro.02@clinica-vida.example.invalid` | Emite e confirma no Centro |
| Profissional · Centro | `profissional.centro.01@clinica-vida.example.invalid`, `profissional.centro.02@clinica-vida.example.invalid` | Atende serviços atribuídos no Centro |
| Recepção · Norte | `recepcao.norte.01@clinica-vida.example.invalid`, `recepcao.norte.02@clinica-vida.example.invalid` | Emite e confirma no Norte |
| Profissional · Norte | `profissional.norte.01@clinica-vida.example.invalid`, `profissional.norte.02@clinica-vida.example.invalid` | Atende serviços atribuídos no Norte |
| Cliente | `cliente01@example.invalid`, `cliente02@example.invalid` | Cria e acompanha somente suas senhas |

Faça login empresarial com contexto `operator` e cliente com `client`. O
backend calcula as unidades e ações a partir dos vínculos; não há seletor de
papel confiado ao navegador. Os domínios são reservados e não correspondem a
e-mails reais.

### Testes automatizados atuais

Na raiz, `npm test` deve terminar com zero falhas; `npm run build` deve concluir
a compilação. Dentro de `backend/`, execute `..\.venv\Scripts\python.exe -m pytest tests -q`
(Windows) ou `../.venv/bin/python -m pytest tests -q` (Linux); os testes devem
terminar sem falhas. `npm run test:e2e` cobre navegação, registros reais de
API, mensagens capturadas no Mailpit, persistência, autorizações, jornadas e
layout responsivo; seu setup/teardown limpa o banco isolado e devolve as doze
contas. Em qualquer comando, sucesso significa código de saída zero e nenhuma
falha; teste automatizado não substitui o aceite físico deste manual.

### Regressão das entradas e das contas seedadas

1. Na landing, **Área do cliente** deve abrir `/app`. Os botões promocionais e
   “Como funciona” devem permanecer no site. **Acesso da equipe** abre
   `/empresa/login`; a entrada profissional continua separada em
   `/profissional`.
2. Entre no Swagger com o e-mail `PLATFORM_EMAIL`, contexto `platform` e
   senha `PLATFORM_PASSWORD`. A conta recebe apenas capacidades de plataforma.
   Com `responsavel@clinica-vida.example.invalid` e contexto `operator`,
   `/api/v2/management` mostra a Clínica Vida e as duas unidades.
3. Entre como recepção do Centro e depois do Norte. A gestão deve mostrar
   apenas a unidade vinculada àquela conta; emissão e confirmação funcionam
   somente na mesma unidade. A recepção do Norte não pode operar o Centro.
4. Entre com um profissional de cada unidade. A fila e o serviço disponíveis
   correspondem às atribuições do profissional. Chamada e conclusão têm
   sucesso só na unidade autorizada; acesso cruzado recebe `403`.
5. Entre como `cliente01@example.invalid` e consulte `/api/v2/client/tickets`.
   O histórico contém somente suas senhas. Um cliente não consegue consultar
   os dados privados da senha de outra conta.
6. No DBeaver, as contas e vínculos devem persistir depois de reiniciar API.
   Após uma suíte Playwright concluída, a tabela `accounts` volta a conter as
   doze contas da demonstração e nenhuma conta E2E criada temporariamente.

## 2. Empresa, responsável e delegação — checkpoints 7.1–7.4

1. Abra /plataforma. Entre com PLATFORM_EMAIL e PLATFORM_PASSWORD do arquivo
   local. Uma conta de cliente ou de empresa deve receber acesso negado.
2. Crie uma empresa fictícia e informe o tipo de documento correspondente.
   Para este ensaio, o CNPJ de fixture `11222333000181` passa a validação
   de dígitos; não representa verificação cadastral oficial. Use responsável
   e e-mail de teste. Não use CPF/CNPJ de pessoas reais.
3. No Mailpit, abra o convite enviado ao responsável. Abra o link em outra
   sessão do navegador e defina sua senha com pelo menos 10 caracteres.
   Reabrir um convite já aceito deve apresentar erro, sem novo vínculo.
4. Entre em /empresa/gestao como responsável. Crie Centro e Norte, e pelo
   menos um serviço em cada unidade. Configure a duração de referência.
5. Convide uma recepção e dois profissionais para o mesmo serviço no Centro.
   Habilite cada profissional no serviço correto. Aceite cada convite pelo
   Mailpit. Convide uma recepção e um profissional para o Norte.
6. Convide um administrador secundário para apenas uma unidade. Ele deve
   gerir essa unidade, sem criar outras empresas ou ampliar seu próprio
   acesso. O responsável principal mantém a gestão da empresa inteira.
7. Para a mesma pessoa operar outra unidade, envie novo convite ao mesmo
   e-mail. Escolha Já tenho conta, autentique o destinatário e aceite. Sua
   senha e identidade devem ser preservadas; não crie uma segunda conta.
8. Repita o cadastro de empresa com outro responsável. Cada responsável
   deve enxergar somente suas empresas/unidades. Para explorar a escala,
   crie três empresas com duas unidades cada; nomes iguais de unidade não
   unem empresas automaticamente.
9. Revogue uma habilitação sem atendimento ativo e recarregue a sessão do
   profissional. O serviço revogado deve desaparecer. Alterar um vínculo
   com atendimento ativo deve ser bloqueado até encerrar esse atendimento.

Use perfis de navegador diferentes para cliente, recepção, profissional e
plataforma. Todas as abas anônimas da mesma janela podem compartilhar
armazenamento; elas não equivalem necessariamente a sessões independentes.

## 3. Cadastro e recuperação do cliente

1. Na landing, clique Área do cliente; no celular, confira também o menu.
2. Escolha Criar minha conta. Informe nome completo, e-mail fictício e senha.
3. Antes de confirmar o e-mail, o login não deve liberar a jornada.
4. Abra o link recebido no Mailpit e confirme. Entre em /app e confira seu
   nome e o perfil; recarregue a página e confirme a restauração da sessão.
5. Saia e entre novamente. O logout de cliente não deve apagar a sessão
   operacional de outro contexto do mesmo navegador.
6. Teste Esqueci minha senha. O e-mail traz um link de uso único. Após a
   redefinição, a senha antiga e as sessões antigas devem deixar de valer.
   As respostas de solicitação não revelam se um endereço está cadastrado.

## 4. Código, QR e a mesma senha — checkpoints 8.1–8.2

1. Como recepção/admin, selecione a unidade e consulte Código e QR em gestão
   ou no painel. Anote apenas para uso local a credencial e a expiração.
2. Consulte novamente: código, QR e vencimento devem ser os mesmos. O prazo
   é de 24 horas desde a geração, não até a meia-noite e nem renovado por clique.
3. Como cliente, entre em /app, digite esse código e consulte a unidade.
   Selecione um serviço e gere sua senha. Confira Aguardando recepção e o
   nome do perfil. Repetir o pedido não deve criar outra senha aberta do
   mesmo cliente/serviço.
4. Na recepção, confirme esse pedido, escolhendo prioridade quando aplicável.
   No cliente deve aparecer Na fila de espera, com o mesmo número.
5. Para outro cliente cadastrado e confirmado, emita pelo e-mail na recepção.
   O nome deve vir da conta; a senha deve aparecer no app daquele cliente.
   Se ele já possuir pedido pendente desse serviço, a emissão reutiliza-o.
6. O atendimento Sem conta aceita nome fictício, mas não cria uma conta de
   cliente automaticamente e não aparece em um perfil de outra pessoa.
7. Use um código incorreto e confira mensagem de erro. Após expirar, uma
   credencial não autoriza novo pedido; as senhas existentes continuam suas.
   Expiração e fronteiras temporais também possuem testes automatizados;
   não altere o relógio do computador ou o banco original para simular isso.
8. Abra o QR antes de autenticar. Após entrar, o destino deve permanecer
   disponível e a validade ser novamente conferida pelo servidor.

## 5. Fila compartilhada — checkpoints 8.3–8.4

1. Emita três senhas no mesmo serviço, incluindo uma prioritária. Abra duas
   sessões profissionais habilitadas. Cada profissional chama uma senha:
   devem existir dois ativos diferentes na mesma fila.
2. O mesmo profissional não pode abrir um segundo atendimento, mesmo tendo
   outro serviço ou unidade. Confira o aviso de conflito de estado.
3. Conclua uma senha. A outra deve continuar ativa, sem troca de número ou
   encerramento indevido. O cliente correspondente observa a conclusão.
4. Um profissional sem habilitação não deve ver ou operar o serviço. A
   recepção emite/confirma, mas não conclui o atendimento do profissional.
5. Pause um profissional e confira o bloqueio de novas chamadas para ele.
   Seu atendimento já ativo continua existindo. Retome quando apropriado.
6. Abra /empresa/totem com sessão autorizada. O telão mostra os números
   ativos e os profissionais, sem nome dos clientes.

Não confunda “duas pessoas trabalhando na fila” com “a mesma pessoa
atendendo duas senhas”. A exclusividade é global por pessoa.

## 6. Cancelamento, adiamento, histórico e estrelas — checkpoints 9.1–9.2

1. Cancele uma senha pending ou waiting no app e confirme a intenção.
   Ela sai da fila e passa ao histórico. Tentar cancelar active deve falhar.
2. Com duas senhas em espera da mesma prioridade, o primeiro cliente pede
   para ceder uma posição. Antes da decisão, a ordem não pode mudar.
3. A recepção aprova. O cliente deve ceder exatamente uma posição da mesma
   prioridade. Repetir a decisão não move a senha novamente. Um novo pedido
   exige outra decisão; também teste a recusa.
4. Se não existir próxima posição elegível, deve surgir aviso e a ordem
   permanecer. Um pedido não passa um prioritário para trás de um comum.
5. Conclua uma senha vinculada e consulte Histórico. Aplique 1 a 5 estrelas,
   recarregue e confira persistência. Outra pessoa não pode avaliá-la.
   Edição é permitida por 24 horas após a primeira avaliação.
6. Com mais de dez registros, use Anterior/Próxima no histórico. O total e
   a paginação devem corresponder ao banco, sem duplicar registros.

## 7. Previsão e avisos — checkpoints 10.1–10.2

1. Confira uma senha confirmada em espera. A previsão identifica duração
   configurada ou histórico. Sem capacidade habilitada, apresenta
   indisponibilidade; não inventa um profissional nem um horário reservado.
2. Gere uma senha para o mesmo cliente em outra unidade, com profissional
   habilitado disponível. Se as janelas se sobrepuserem, confira o aviso.
   A regra considera duração e margem de deslocamento; não calcula trajeto.
3. Abra Avisos no cliente e na equipe das unidades. O cliente reconhece as
   próprias senhas. A equipe não deve receber detalhes da outra empresa,
   especialidade ou atendimento. Marque um aviso como lido e recarregue.
4. Encerre/reabra o app e confira recuperação dos avisos e estados. Avisos
   deste update são internos; não há promessa de push com navegador fechado.
5. Chame, conclua, pause ou aprove cessão e observe a atualização. O worker
   também recalcula pela passagem do tempo. Se a estimativa envelhecer,
   deve aparecer Atualização pendente, sem apresentar precisão garantida.
6. Nenhum alerta cancela ou muda a fila sozinho. O cliente cancela quando
   permitido ou solicita cessão; a recepção decide cada cessão.

## 8. CatBoost experimental — checkpoints 11.1–11.2

O modelo de laboratório já foi treinado e sua inferência foi comprovada.
Para aplicar o modelo à empresa fictícia criada na sua rodada, deixe o
inicializador com --ml aberto. No terminal auxiliar, defina `$BackRoot` e
`$MlPython` como na seção 1, entre no backend e rode:

```powershell
Push-Location (Join-Path $BackRoot 'backend')
& $MlPython -m ml.laboratory --rows 1200 --threads 1
& $MlPython -m ml.control activate-laboratory --env-file .env.update --company-id 'SUBSTITUA_PELO_ID_DA_EMPRESA_DE_TESTE' --artifact ml/artifacts/laboratory/model.cbm --laboratory
Pop-Location
```

Obtenha o ID da empresa no DBeaver de laboratório ou em /api/v2/management
com sua sessão; é o ID persistido, não o nome de apresentação. Não altere
o arquivo binário ou a base de produção para fazê-lo passar na validação.
Gere/confirme uma nova senha ou aguarde o ciclo do worker. O app deve mostrar
Modelo experimental e a origem correspondente, sem porcentagem fixa.

O treino original usou 1.200 linhas sintéticas informadas por estatísticas
agregadas do banco anterior, lidas sem exportar dados pessoais. Seu teste
temporal teve 180 exemplos: MAE 4,83 min contra 4,84 min da referência e
cobertura P10–P90 de 81,1%. Isso descreve o cenário sintético, não valida
precisão real e não demonstra superioridade material sobre a referência.

Jobs semanais são candidatos por empresa/semana ISO. A falta de dados
observados suficientes termina sem substituir pesos. A plataforma consulta
/api/v2/ml/jobs e /models; promoção e rollback exigem motivo e aprovação.
O modelo sintético não passa na promoção operacional. As rejeições e o
rollback de modelos aprováveis foram verificados em schemas descartáveis.
Para desativar somente o modelo de laboratório, use a ação
deactivate-laboratory com os mesmos --env-file, --company-id e --laboratory.

## 9. Persistência, celular e processos — checkpoints 12.1–12.2

1. No DBeaver, use Host 127.0.0.1, porta 5434, database temfyla_update e
   usuário temfyla. Informe a senha em campo próprio. A URI da aplicação
   não é uma URL JDBC. Confira empresas, unidades, vínculos, serviços,
   recursos, tickets, avaliações e notificações; não exporte dumps com contas.
2. Encerre o inicializador e abra-o novamente. Senhas, histórico e avaliações
   devem permanecer. Voltar/avançar e recarregar preservam a rota.
3. Desconecte a rede por um instante: a tela informa erro/recuperação, sem
   sucesso simulado. Reconecte e confira o estado oficial. Não reenvie uma
   emissão incerta com um identificador novo; a repetição idempotente é segura.
4. Teste 320/360/390 px, tablet e desktop, orientação, zoom e teclado. Confira
   cadastro, plataforma, gestão, fila, consultório, app, histórico e telão.
   As [capturas automatizadas](../evidencias/update/README.md) são referências,
   não substituem seu teste físico.
5. Na máquina, localhost permite câmera. Em telefone, IP da rede por HTTP
   geralmente não permite getUserMedia. Use HTTPS local com certificado
   confiável e proxy HTTP/WS para a mesma API; configure PUBLIC_APP_URL para
   esse endereço. O inicializador aceita --host 0.0.0.0 para acesso na rede,
   mas isso sozinho não fornece HTTPS. Digitação e câmera nativa do telefone
   continuam alternativas. Teste também permissão recusada.
6. Os testes já executaram spawn Windows/Linux e API Linux com dois workers.
   Caso deseje repeti-los, o perfil linux do compose.update.yaml publica a
   API na porta 8002. O teste runtime.spec.js acompanha um evento escrito
   no Windows pelo WebSocket Linux, sem depender da memória de um processo.

## 10. Registrar seu aceite

Marque cada seção com resultado, data, cenário e observação. Registre falhas
com comportamento esperado/observado e número fictício da senha, sem tokens,
senhas, links de convite ou dados pessoais. Prints devem conter somente o
laboratório. Persistência e teste visual podem ser aprovados separadamente.

Registre o resultado por seção, incluindo data, papel usado e expectativa
observada. Nas capturas, oculte tokens, senhas, links de convite e dados
pessoais. Se um cenário falhar, preserve o banco e anote o identificador
fictício; não execute o reset E2E antes de coletarmos a evidência necessária.

Este roteiro é para a versão integrada em `Homolog`. O aceite físico é uma
evidência distinta dos testes automatizados e não promove `Homolog` para
`main`; essa promoção requer uma etapa e revisão próprias.
