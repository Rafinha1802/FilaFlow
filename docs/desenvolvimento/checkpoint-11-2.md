# Checkpoint 11.2 — execução durável de previsão e treino

O worker separado reclama jobs PostgreSQL com lease, token de tentativa,
heartbeat e recuperação após queda. Treino semanal é único por empresa e
semana ISO; previsão é agrupada por versão e atualizada também pela passagem
do tempo. A publicação recusa contexto que mudou durante o cálculo.
ProcessPoolExecutor com spawn recebe apenas valores serializáveis. As
conexões ficam no processo coordenador. Processos e threads nativas dividem
um orçamento limitado, reservando capacidade para API e banco.

O CatBoost estima quantis de duração, que alimentam simulação da fila;
não se somam quantis como se isso fornecesse o quantil da espera total.
CatBoost ausente ou artefato inválido conserva a referência estatística.
O processo HTTP permanece sem importar o modelo nativo.

O registro guarda versão, corte, features, checksum, métricas e aprovação.
Rotas de revisão são restritas à plataforma. A primeira promoção e o
rollback são manuais. Dados insuficientes ou regressão conservam o estado
anterior. Um modelo sintético só pode ser ativado explicitamente com
APP_ENV=lab no banco temfyla_update; nunca é promovido como operacional.

Foram aprovados 15 testes nativos: treino temporal, artefato CatBoost real,
simulação, registro, rejeição, rollback, duas tarefas spawn, recuperação de
lease e isolamento. No laboratório, o modelo treinado foi ativado e o
worker publicou dois snapshots com origem catboost. Os demais usaram a
referência configurada. O job semanal sem amostra observada suficiente
terminou sem promover ou substituir pesos.

Alertas de conflito são persistidos e deduplicados por par de senhas durante
20 minutos. O cliente recebe os próprios avisos; a equipe vê somente a sua
unidade. Um teste PostgreSQL específico validou essa separação. A API possui
executor limitado de I/O para envio de e-mails e verificação desses avisos;
as medições entre processos e containers integram o checkpoint 12.1.
