# Checkpoint 8.3

Fila compartilhada mantém serviço especializado e múltiplos ativos por recursos.
Chamada trava pessoa, recurso e fila; índices exclusivos por pessoa e recurso
garantem um ativo global por profissional, mesmo com recursos em várias unidades.
Uma conclusão afeta só seu ticket; profissional não conclui o de outro operador.
Administração pode coordenar chamadas para recurso explicitamente habilitado.

Migração 009 não adivinha profissional de tickets legados ativos: marca conciliação
pendente. A plataforma atribui recurso em POST /platform/legacy-tickets/{id}/resource,
ou administrador conclui o atendimento conforme verificação operacional. Novas chamadas
desse serviço aguardam conciliação. O contrato retorna active como coleção; o legado
singular foi bloqueado após migração, evitando ocultar atendimentos concorrentes.
