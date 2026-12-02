# Evolução do projeto

## Update de jornadas e previsão — 30/11/2026

A [execução dos checkpoints 7–12](execucao-update-jornadas.md) registra as
decisões, implementações, testes e commits desta rodada. O
[manual consolidado](../../../desenvolvimento/manual-validacao-update.md) reúne o
aceite físico pendente. A rodada está apenas nas branches DEV.

- [Análise inicial](analise-inicial-legado.md)
- [Análise pós-merge](analise-pos-merge-main-backend.md)

A série inicial de backend adicionou saúde, catálogo, autenticação e operação de senhas. O merge c76d2b0 trouxe identidade visual e telas da main preservando a integração do painel empresarial. O commit 93d6291 atualizou dependências do frontend após a auditoria.

## Validação do checkpoint 1

Antes do commit, o teste manual confirmou a abertura da aplicação, a resposta de saúde da API e a emissão e chamada de senha. O build com Vite 6.4.6 passou, assim como 38 testes JavaScript e 61 testes Python. A saída registrou avisos de tamanho do bundle e de depreciação no ambiente de testes. O registro preserva os resultados e omite capturas, endereços de rede e logs brutos.

## Validação do checkpoint 2

O PostgreSQL local ficou saudável após o reinício. A fila de teste permaneceu
no volume e foi consultada pelo Psycopg a partir do Windows.

## Validação do checkpoint 3

A fila empresarial passou a persistir no PostgreSQL. No teste manual, o painel
emitiu, chamou e concluiu senhas na ordem de prioridade e chegada. O DBeaver
confirmou a persistência e os estados ativo e concluído com seus horários.

Com um atendimento ativo, a API bloqueou a chamada seguinte com HTTP 409.
Após o ajuste do painel, o operador confirmou que o aviso de conclusão
obrigatória ficou visível e que pôde chamar a próxima senha após concluir.

O build passou com Vite 6.4.6. Passaram 38 testes JavaScript e 61 testes Python,
incluindo o teste em PostgreSQL com schema descartável.

## Planejamento da próxima fase

Consulte o [registro de planejamento dos checkpoints 4 a 6](planejamento-checkpoints-4-a-6.md) para as decisões de identidade, integração e organização das páginas.

## Validação do checkpoint 4.1

A revisão do modelo e dos papéis por unidade está no
[registro do checkpoint 4.1](checkpoint-4-1-modelo-de-unidades.md).

## Validação do checkpoint 4.2

O responsável concluiu e aprovou o teste manual das permissões por unidade.
O [registro do checkpoint 4.2](checkpoint-4-2-autorizacao-por-unidade.md)
descreve as evidências e a interpretação das respostas da API.

## Validação do checkpoint 4.3

O responsável aprovou a seleção operacional e a visibilidade das ações.
O [registro do checkpoint 4.3](checkpoint-4-3-selecao-operacional.md)
descreve a evolução e as verificações realizadas.

## Integração dos checkpoints 4.1 a 4.3 na Homolog

A integração reuniu a identidade e as permissões por unidade, a recepção
fictícia do Norte e a seleção operacional no painel. O guia local recebeu
os roteiros das duas branches. O build e os 42 testes JavaScript passaram,
assim como os 65 testes Python com PostgreSQL em schemas descartáveis.
O teste manual do conjunto na Homolog é a verificação seguinte, antes
da promoção para main.

## Desenvolvimento do checkpoint 5.1

O [registro do pré-check-in persistido](checkpoint-5-1-precheckin.md)
descreve a decisão sobre confirmação, ordem de espera e repetição de pedidos.
O roteiro manual está no guia de ambiente local.


## Aceite do checkpoint 5.1

Em 20 de novembro de 2026, o responsável aprovou os oito cenários manuais
do pré-check-in e da confirmação pela recepção. O
[histórico do checkpoint 5.1](checkpoint-5-1-precheckin.md) reúne o aceite
e o resultado dos 68 testes Python com PostgreSQL.
O próximo checkpoint é o 5.2 na DEVBackEnd.

## Desenvolvimento do checkpoint 5.2

O [registro do acompanhamento individual](checkpoint-5-2-acompanhamento.md)
descreve a atribuição profissional por fila e a recuperação do estado
persistido após reconectar.


## Aceite do checkpoint 5.2

Em 24 de novembro de 2026, o responsável aprovou os oito pontos de
validação de operação profissional e acompanhamento individual.
O [histórico do checkpoint 5.2](checkpoint-5-2-acompanhamento.md)
registra o aceite, os 71 testes Python e o ajuste da exibição dos horários.


## Desenvolvimento do checkpoint 5.3

A [integração das interfaces de cliente e recepção](checkpoint-5-3-interfaces-precheckin.md)
foi testada e aprovada pelo responsável. O build e os 49 testes JavaScript
passaram na DEVFrontEnd com a base de backend do checkpoint 5.2.


## Desenvolvimento do checkpoint 5.4

O [consultório integrado](checkpoint-5-4-consultorio-integrado.md) está
testado e aprovado pelo responsável. A implementação conecta a operação
profissional e o acompanhamento do cliente ao estado persistido.
O build e os 51 testes JavaScript passaram.


## Desenvolvimento do checkpoint 6.1

A [extração do painel e das rotas](checkpoint-6-1-painel-e-rotas.md)
inicia a organização de páginas e componentes por público e uso.
O build e os 61 testes JavaScript passaram. Em 24 de novembro de 2026,
o responsável aprovou todos os pontos do roteiro manual na DEVFrontEnd.
O próximo checkpoint é o 6.2, antes da validação integrada na Homolog.


## Desenvolvimento do checkpoint 6.2

A [organização das páginas da jornada](checkpoint-6-2-paginas-da-jornada.md)
completa a distribuição das entradas por público e dos componentes por
uso. Os componentes demonstrativos preservados foram identificados em
subpastas próprias. O build e os 69 testes JavaScript passaram. Em 24 de
novembro de 2026, o responsável aprovou o roteiro manual na DEVFrontEnd.
O próximo passo é reunir as etapas 5 e 6 e validar o conjunto na Homolog.

## Planejamento do update de jornadas e previsão

Em 30 de novembro de 2026, a revisão confirmou que a integração anterior
já estava publicada na Homolog em 33bc734. A nova rodada se concentra em
cadastros, acesso por unidade, experiência do cliente, previsão e capacidade
de execução. O [histórico do planejamento](planejamento-update-jornadas-e-previsao.md)
registra a análise e as decisões confirmadas. O plano permanece em revisão;
nenhuma implementação funcional deste update foi iniciada.

## Início da implementação dos checkpoints 7 a 12

O responsável aprovou a execução integral e os commits por checkpoint após
testes automatizados, concentrando os testes físicos no final. O
[registro de execução](execucao-update-jornadas.md) acompanha entregas
concluídas, evidências e pendências, sem antecipar o aceite manual.
