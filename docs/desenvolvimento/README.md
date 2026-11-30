# Guia do desenvolvedor

Comece pelo [ambiente local](ambiente-local.md) e pelas [jornadas](../produto/jornadas-e-status.md). Consulte [arquitetura](../arquitetura/arquitetura-atual.md) para localizar responsabilidades e [histórico](../historico/evolucao-do-projeto.md) para entender mudanças de escopo.

A [organização do frontend](organizacao-do-frontend.md) explica os diretórios de páginas, componentes exclusivos e compartilhados, hooks e rotas introduzidos nos checkpoints 6.1 e 6.2, incluindo a localização dos componentes demonstrativos preservados.

A [proposta de update de jornadas e previsão](plano-update-jornadas-e-previsao.md) reúne os checkpoints 7 a 12, as decisões de produto já confirmadas e os critérios de teste. O plano foi aprovado para execução com commits e testes automatizados por checkpoint; os testes manuais serão realizados ao final.

- Atualize a jornada quando mudar o comportamento percebido pelo usuário.
- Atualize a arquitetura quando mudar um contrato, dependência ou fonte de estado.
- Registre decisões duráveis com contexto, decisão e consequências. Registre no histórico os marcos verificados e a referência do commit.
- Use dados fictícios. Antes de versionar, revise diffs e anexos para excluir segredos, dados pessoais, dumps e detalhes de incidentes ainda abertos.
- Neste update, execute os testes automatizados e registre cada checkpoint em commit; o [teste manual consolidado](manual-validacao-update.md) ocorre no final, por decisão expressa do responsável. Não registre aceite físico antes de recebê-lo.
