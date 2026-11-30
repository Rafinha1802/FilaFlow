# Execução do update de jornadas e previsão

Em 30 de novembro de 2026, o responsável aprovou o plano integral e mudou
o rito de entrega: testes automatizados por checkpoint, commit ao concluir
cada checkpoint e testes físicos concentrados no final, com manual consolidado.
Essa instrução substitui a espera por aprovação manual antes de cada commit.

## Estado dos checkpoints

| Checkpoint | Estado | Evidência |
| --- | --- | --- |
| 7.0 | Concluído automaticamente | Base 33bc734 alinhada; 71 testes Python/PostgreSQL, 69 JavaScript e build aprovados; runner de regressão criado. |
| 7.1–7.2 | Implementados na DEVBackEnd | Empresas, recursos, cadastro e convites; testes PostgreSQL registrados nos commits correspondentes. |
| 7.3–7.4 | Concluídos automaticamente | Portais de gestão e contas reais; quatro cenários Playwright, 74 testes JavaScript e build. |
| 8.1 | Implementado na DEVBackEnd | Código único por janela móvel de 24 horas e emissão idempotente. |
| 8.2 | Concluído automaticamente | Código/QR, serviço e pedido no app; Playwright com API e PostgreSQL reais confirma a mesma senha pela recepção. Reconexão fecha o heartbeat anterior. |
| 8.3 | Implementado na DEVBackEnd | Atendimento ativo por profissional; duas pessoas compartilham a fila. |
| 8.4 | Concluído automaticamente | Painel e consultório usam coleção de ativos por serviço. Playwright abre duas sessões profissionais, chama duas senhas e conclui uma preservando a outra. |
| 9.1 | Implementado na DEVBackEnd | Cancelamento, adiamento por aprovação, histórico, avaliações e caixa de notificações persistidos. |
| 9.2 | Concluído automaticamente | Cartões reais, seleção de senhas, paginação, cancelamento, cessão e estrelas. Playwright percorre solicitação/aprovação, chamada, conclusão, avaliação e novo cancelamento; build aprovado. |
| 10.1 | Implementado na DEVBackEnd | Referência configurada/histórica e previsões próprias, com capacidade compartilhada e contexto versionado. |
| 10.2 | Concluído automaticamente | Previsões identificam origem e obsolescência; caixa persistida e alerta de conflito. Playwright valida duas unidades, seleção de senha e avisos recuperados após recarga; isolamento dos avisos testado no PostgreSQL. |
| 11.1–12.3 | Em execução | Evidências serão acrescentadas conforme os testes de cada recorte terminarem. |

Homolog e main permanecem no estado anterior. O aceite manual final está
pendente e não deve ser confundido com a aprovação de implementação.
