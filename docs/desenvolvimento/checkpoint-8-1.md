# Checkpoint 8.1

Código com 80 bits derivados por HMAC de emissão imprevisível; apenas hash é
armazenado. Código e QR reaproveitam a emissão protegida por lock da unidade
durante 24h corridas. Resolver exige cliente autenticado e registra grant vinculado
à emissão. Cada nova senha revalida grant/expiração, unidade e serviço no servidor.
Expiração não remove tickets existentes. Escritas legadas são bloqueadas quando
a migração v2 existe, para não permitir contornar a credencial ou os recursos.

Balcão por e-mail verificado reutiliza pré-check-in pendente; nome/identidade vêm
do perfil. Emissão é idempotente por operador/request_id. Catálogo, estado e
histórico usam IDs estruturados. A outbox registra eventos na transação; /events
e /api/v2/ws consultam o mesmo armazenamento entre processos. O cursor tem uma
curta barreira de ordem de commit; consumidores devem recarregar o estado oficial.

Hardening: limite por IP em cadastro/recuperação, reenvio de verificação para
conta ainda não ativada e validação dos dígitos CPF/CNPJ em campos separados.
