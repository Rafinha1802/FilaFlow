# Checkpoint 7.1

Migração 006 adiciona empresas sem unir nomes iguais, serviços por unidade,
recursos e habilitações. IDs e histórico permanecem. Administradores legados
continuam limitados à unidade: um responsável deve ser conciliado explicitamente.
O pool síncrono tem limite por processo; DB_POOL_MAX multiplica pelo total de workers.
A migração não é aplicada automaticamente na inicialização da API.
