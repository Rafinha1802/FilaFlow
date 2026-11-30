# Execução do update de jornadas e previsão

Em 30 de novembro de 2026, o responsável aprovou o plano integral e mudou
o rito de entrega: testes automatizados por checkpoint, commit ao concluir
cada checkpoint e testes físicos concentrados no final, com manual consolidado.
Essa instrução substitui a espera por aprovação manual antes de cada commit.

## Estado dos checkpoints

| Checkpoint | Estado | Evidência |
| --- | --- | --- |
| 7.0 | Concluído automaticamente | Base 33bc734 alinhada; 71 testes Python/PostgreSQL, 69 JavaScript e build aprovados; runner de regressão criado. |
| 7.1–12.3 | Pendentes | Implementação e verificações ainda não concluídas. |

Homolog e main permanecem no estado anterior. O aceite manual final está
pendente e não deve ser confundido com a aprovação de implementação.
