# Checkpoint 9.1

Cancelar pendente/em espera exige titularidade e lock da fila, concorrendo com
chamada. Adiamento é solicitação sem mudança de posição; a recepção aprova uma
troca com o próximo da mesma prioridade, preservando chegada original. Repetir
a decisão é idempotente; nova cessão exige novo pedido/aprovação, sem limite
global presumido. A operação atualiza versões dos dois tickets afetados.

Histórico e notificações são paginados e persistidos; reabrir recupera a caixa.
Notificações internas não dependem de Web Push. Avaliação pertence ao titular
de atendimento concluído, uma por ticket, nota 1–5 e edição durante 24 horas.
