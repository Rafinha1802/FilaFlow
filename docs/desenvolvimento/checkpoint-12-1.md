# Checkpoint 12.1 — processos, I/O e limites

O pool SQL é local a cada processo: máximo padrão 8, espera de 5 segundos e
até 64 solicitações aguardando conexão. O orçamento deve somar todos os
workers HTTP e conexões do worker de cálculo; aumentar processos não aumenta
a capacidade do PostgreSQL. Consultas e locks possuem timeout. Produção sem
DATABASE_URL é recusada, em vez de selecionar armazenamento em memória.

ThreadPoolExecutor sobrepõe envios SMTP independentes, com duas threads por
padrão e máximo quatro. O outbox reclama registros de forma transacional.
ProcessPoolExecutor fica no worker CPU, com spawn e limite conjunto de
processos/threads nativas. As operações de fila conservam locks e restrições
SQL; não são distribuídas a threads para contornar a exclusividade.

A distribuição WebSocket consulta outbox durável e revalida a autorização.
NOTIFY é apenas sinalização complementar: a recuperação independe de ter
recebido um sinal ou de estar no processo que executou a escrita.

## Medição de laboratório

20 lotes independentes, 60 senhas por lote, simulação de 128 amostras,
dois processos e uma thread nativa. Valores em milissegundos:

| Ambiente | Referência p50 / p95 / p99 | Simulação CPU p50 / p95 / p99 |
| --- | --- | --- |
| Windows | 0,67 / 0,80 / 0,96 | 26,45 / 41,04 / 43,19 |
| Linux Docker | 0,64 / 0,89 / 1,08 | 21,96 / 28,73 / 29,08 |

Incluindo criação e encerramento por spawn: 1,12 s no Windows e 0,77 s no
Linux para os 20 lotes. Dois PIDs distintos executaram trabalho em cada
ambiente. Os dois algoritmos têm custos diferentes; a tabela não demonstra
ganho por paralelismo, latência de produção nem capacidade contratável.
É uma referência reproduzível com python -m ml.benchmark.

As imagens API e ML foram construídas; a API Linux iniciou dois workers.
O teste Playwright runtime.spec.js enviou a alteração pela API Windows e
observou o mesmo evento por WebSocket Linux, com cliente fictício exclusivo.
Os testes de concorrência SQL e recuperação de jobs também passaram.

O ambiente Docker de teste usa portas locais e volumes próprios. Não é um
deploy pronto de produção: TLS, transporte de e-mail, backup, monitoramento,
dimensionamento e política de retenção dependem do ambiente escolhido.
Nenhuma configuração privada, dataset ou modelo binário entra nos commits.
