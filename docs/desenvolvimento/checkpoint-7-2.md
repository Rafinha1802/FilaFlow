# Checkpoint 7.2

API /api/v2: cadastro verificado, login com contexto, recuperação com revogação
de sessões e convites consumidos atomicamente. Contas existentes aceitam autenticadas
sem alterar senha. Plataforma provisiona empresa/owner; owners criam unidades e
administradores delegados somente gerem unidades autorizadas. Habilitações são
validadas na unidade e profissionais recebem recurso estruturado.

Links secretos ficam somente na outbox de e-mail, nunca nas respostas HTTP.
SMTP_HOST/PORT/FROM/TLS/USER/PASSWORD e PUBLIC_APP_URL configuram o transporte.
Sem SMTP_HOST a entrega permanece pendente. A outbox suporta retry com SKIP LOCKED;
se SMTP confirmar e o processo morrer antes do commit, um e-mail pode ser reenviado.
O link continua de uso único. bootstrap_platform.py pede senha sem eco.
