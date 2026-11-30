# Checkpoint 12.3 — fechamento de desenvolvimento

Os checkpoints 7–12 foram implementados nas duas branches DEV. O aceite
físico permanece pendente e não houve promoção para Homolog ou main.
O manual consolidado está na documentação da DEVFrontEnd.

A regressão final da API aprovou 93 testes com três casos ML opt-in separados,
incluindo atualização de legado não vazio. Os 15 testes do
ambiente ML passaram com treinamento CatBoost nativo e dois processos spawn.
No frontend, 75 testes JavaScript, build e dez cenários Playwright reais
validaram cadastro, convites, código, fila compartilhada, ciclo da senha,
avaliação, avisos, responsividade e evento Windows/Linux.
Após a migração 013, os três cenários afetados (ciclo, fila compartilhada e
evento entre sistemas) foram repetidos e aprovados. A inicialização conjunta
API/frontend/worker também foi executada e encerrou apenas seus filhos.

As migrações 001–013 foram aplicadas no laboratório. Uma atualização de
schema legado com senhas preservou IDs/estados e marcou ativo sem recurso
para conciliação. Empresas não foram unificadas por nome nem contas antigas
receberam propriedade automaticamente. O banco anterior não foi migrado.

A migração 013 guarda a duração configurada no início do atendimento.
A extração histórica usa esse snapshot, com referência neutra identificada
para registros antigos, e não a configuração que venha a existir no futuro.
Um teste altera o catálogo depois e confirma a preservação da feature.

## Operação e recuperação

O bootstrap do laboratório cria configuração privada sem sobrescrever. Seu
ledger verifica checksum e aplica cada migração em transação. Não editar
migrações aplicadas. Uma correção posterior deve criar outra migração.
Backup lógico e restauração devem ser ensaiados em destino separado antes
de qualquer atualização de um ambiente com dados reais. Não há downgrade
automático destrutivo. Congelar escritas, registrar versão e preservar backup
são pré-condições da migração de um ambiente real, fora desta rodada.

Workers retomam jobs cujo lease expirou e recusam publicação atrasada.
No SMTP, falha mantém tentativa futura; entrega é pelo menos uma vez, não
uma garantia de e-mail exatamente único sob queda após o aceite do provedor.
No app, eventos invalidam a visão e a leitura oficial recupera o estado.
O usuário pode repetir uma emissão com o mesmo identificador idempotente.

Na operação real, escolher limites globais de pool/CPU, retenção dos eventos,
expiração das mensagens com links, proteção do transporte e política de
backup. Horários reservados, turnos automáticos, pagamento, convênio e push
com navegador fechado continuam fora deste protótipo. A capacidade desta
versão é governada por habilitação e pausa explícita do profissional.

O treinamento de laboratório permaneceu sintético, com estatísticas
agregadas lidas do banco anterior. Não foram versionados dados pessoais,
credenciais ou modelos binários. O resultado experimental não demonstra
precisão real nem superioridade material sobre a referência.
