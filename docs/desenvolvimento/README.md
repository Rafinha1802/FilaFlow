# Guia do desenvolvedor

Comece pela [instalação do zero](instalacao-do-zero.md) para preparar o monorepo, Docker, frontend, backend, Swagger e DBeaver em Windows ou Linux. Use o [manual de validação atual](manual-validacao-update.md) para os resultados esperados por jornada.

## Desenvolvimento ativo

- [Arquitetura atual](../arquitetura/arquitetura-atual.md): páginas, serviços, contratos, fonte de estado e divisões de responsabilidade.
- [Jornadas e estado atual](../produto/jornadas-e-status.md): identidade, unidade, senha, atendimento, previsão e limitações conhecidas.
- [Manual de testes atual](manual-validacao-update.md): comandos automatizados, testes E2E com cleanup, cenários manuais e seus outcomes.
- [Evidências visuais](../evidencias/update/README.md): capturas do navegador de teste; não equivalem a aceite físico.
- [Histórico do update](../evidencias/update/historico/planejamento-checkpoints-finalizacao.md): decisões, checkpoints, testes e commits desta rodada.

## Como manter esta documentação

- Atualize jornadas quando uma mudança altera o que a pessoa usuária pode fazer ou observar.
- Atualize arquitetura quando mudam contratos, fontes de estado, dependências ou limites de processos.
- Atualize o manual quando mudam passos, permissões ou resultados esperados; inclua teste negativo e recuperação quando forem parte da regra.
- Registre em histórico a motivação e a decisão, resultados automatizados, aceite manual quando recebido e hash do commit. Não misture essas evidências.
- Atualize os READMEs de apresentação para resumir o produto e apontar aos guias detalhados; deixe passos completos nos documentos vinculados.
- Use somente dados de teste fictícios. Revise diffs e anexos antes de commit para não incluir `.env`, token, e-mail real, dump, dataset ou artefato local.

## Referências históricas

Os roteiros da API e do banco anteriores aos updates atuais foram movidos para [docs/legacy](../legacy/README.md). Consulte essa área para reconstruir decisões antigas, não como instruções da versão integrada atual.
