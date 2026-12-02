# Contratos de implementação do update

Base: checkpoints 7 a 12, aprovados em 30/11/2026. Os contratos novos usam
/api/v2, com Bearer e nomes snake_case. O contrato legado permanece durante
a transição. As verificações de empresa, unidade, serviço e titularidade
pertencem ao backend, independentemente da apresentação ou contexto de login.

## Autenticação

- POST /auth/register: name, email, password. Resposta genérica de confirmação.
- POST /auth/verify: token recebido por e-mail. Ativa a conta correspondente.
- POST /auth/login: email, password, context (client/operator/platform).
  Retorna access_token e user (id, email, name, contexts).
- GET /auth/me: perfil e contextos autorizados.
- POST /auth/forgot e /auth/reset: recuperação por token de uso único.
- POST /auth/invitations/accept: token, password para conta nova; uma conta
  existente aceita autenticada, preservando sua senha e identidade.

Em teste, e-mails e links são recuperados do Mailpit ou helper de fixture.
Respostas HTTP públicas não expõem tokens de verificação ou de convite.

## Plataforma e administração

- GET/POST /platform/companies: lista/provisiona empresa e convite de owner.
  POST: name, document, owner_name, owner_email, owner_document opcionais
  conforme o tipo de identificação informado.
- GET /management: companies, units, services, members autorizados.
- POST /companies/{company_id}/units: name, timezone.
- POST /units/{unit_id}/services: name, default_duration_minutes.
- POST /units/{unit_id}/members: name, email, role e service_ids.
- POST /units/{unit_id}/access-code: code, qr_url, expires_at; reutiliza a
  credencial vigente, sem renovar sua validade por clique.

## Cliente e operação

- POST /entry/resolve: code. Retorna unit e services; grava acesso temporário.
- GET /client/services: serviços das unidades acessadas com credencial válida.
- GET /client/tickets: tickets paginados e estado persistido, ativo/histórico.
- POST /client/tickets: service_id, request_id. Cria o mesmo ticket pending
  idempotentemente; nome vem do perfil e validade é conferida no servidor.
- GET /operations/units: unidades/serviços e permissões do operador.
- GET /operations/state?service_id=: pending, waiting, active e permissions.
- POST /operations/tickets: service_id, customer_email ou customer_name,
  is_priority e request_id. Reutiliza pedido pendente vinculado quando houver.
- POST /operations/tickets/{id}/confirm: is_priority.
- POST /operations/next: service_id e resource_id quando coordenado por admin.
- POST /operations/tickets/{id}/finish: conclui somente o atendimento indicado.
- POST /client/tickets/{id}/cancel e /postpone: transições autorizadas.
- POST /operations/postponements/{id}/approve e /deny: uma decisão idempotente.
- PUT /client/tickets/{id}/rating: stars entre 1 e 5, titular de concluído.
- GET /client/notifications e POST /notifications/{id}/read: caixa persistida.
- GET /client/forecasts: previsões e conflitos das próprias senhas.

Ticket: id, ticket_number, client_account_id (somente quando autorizado),
company_id/name, unit_id/name, service_id/name, status, is_priority,
issued_at, confirmed_at, waiting_since, called_at, finished_at, cancelled_at,
resource_id/name, position, people_ahead, rating, postpone_request e forecast.
Listas não autorizadas não retornam informações de outra unidade/cliente.
O frontend deve tolerar campos ainda indisponíveis e apresentar estados vazios.

Forecast: lower_minutes, median_minutes, upper_minutes, generated_at,
method (configured/historical/catboost), model_version e stale. Conflitos
contêm IDs das próprias senhas e uma descrição; operadores recebem apenas
o aviso da operação à qual têm acesso. Tempos não são compromisso de agenda.

## Composição de desenvolvimento

Frontend na DEVFrontEnd; backend na DEVBackEnd em worktree separado. Testes
combinados apontam o frontend para a API desse checkout. Contratos podem ser
refinados com compatibilidade e atualização deste documento. Scripts de
bootstrap e migração não alteram o banco de trabalho implicitamente.
