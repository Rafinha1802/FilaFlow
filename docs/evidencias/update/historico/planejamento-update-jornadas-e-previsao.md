# Planejamento do update de jornadas e previsão

Em 30 de novembro de 2026, a revisão do TemFyla passou da reorganização
estrutural para a ampliação das jornadas de cadastro e atendimento. O
responsável identificou uma diferença entre a experiência apresentada na
landing page e a interface integrada do cliente: embora a senha já fosse
persistida e compartilhada com a operação, seu acesso público e sua
apresentação ainda não expressavam a proposta do produto.

A análise separou essa observação em dois problemas complementares. O
primeiro é de descoberta e interface: oferecer entrada clara para o cliente
e uma apresentação adequada a múltiplas senhas, também em telas pequenas.
O segundo é de domínio: a apresentação desejada depende de cadastros,
serviços, recursos, acesso por unidade, histórico e previsão que ainda
precisam de contratos e estado persistido. Reutilizar somente o desenho
do preview não resolveria a ausência dessas fontes oficiais.

O cadastro empresarial foi reformulado como provisionamento da plataforma.
Os criadores vinculam empresa e responsável principal; este administra as
unidades e delega permissões. Durante a discussão, a sugestão inicial de
senha igual para os administradores foi substituída, com aceite do
responsável, por convite de uso único para definição da senha.

A entrada por código e QR foi esclarecida como uma única credencial da
unidade, com validade de 24 horas a partir da emissão. A interpretação
operacional proposta reutiliza a emissão durante sua janela e evita
credenciais sobrepostas ao mudar de dia. O cliente continua a aguardar
a confirmação da recepção. Também foi confirmado que esta entrega
continua baseada em fila e previsão, sem agendamento com horários reservados.

Na discussão das alterações de atendimento, foi estabelecido que o cliente
pode cancelar quando o estado permitir, enquanto o adiamento depende da
recepção. Essa decisão preserva a coordenação operacional e exige registrar
solicitação e aprovação separadamente. A previsão informa essas escolhas,
mas não deve modificar automaticamente a ordem ou cancelar uma senha.

A consulta ao banco foi exclusivamente agregada e não exportou dados de
identificação. O volume e a natureza dos registros de teste indicam que a
primeira entrega de previsão deve incluir uma referência estatística,
instrumentação e um laboratório reproduzível. A pesquisa em documentação
oficial selecionou CatBoost, LightGBM e XGBoost AFT para comparação. A
recomendação inicial é experimental e não afirma uma precisão demonstrada.

Na continuidade da revisão, o responsável escolheu CatBoost para a
implementação. O plano foi ajustado para comparar suas previsões com a
referência estatística, mantendo as outras bibliotecas como pesquisa
documentada. Na sequência, o responsável confirmou o compartilhamento
da fila entre profissionais, preservando a especialização do serviço.
A capacidade passa a ser considerada por profissional habilitado, exigindo
que contratos e previsões representem múltiplos atendimentos ativos na
mesma fila sem permitir dois atendimentos simultâneos para a mesma pessoa.
Essa mudança acrescentou os recortes 8.3 e 8.4 para revisar a operação e
seus consumidores antes de habilitar a capacidade paralela. A transição
precisa reconciliar atendimentos legados e garantir que concluir um
atendimento preserve os outros profissionais que continuam atendendo.

Também foi confirmado o adiamento de uma posição por vez, com preservação
da prioridade. O plano explicita a interpretação de que cada novo movimento
depende de nova solicitação e aprovação, sem presumir um limite único por
senha. As notificações serão internas, persistidas e recuperadas ao reabrir
o aplicativo, deixando a entrega com o app fechado para uma etapa futura.

O treinamento semanal foi descrito como produção de uma versão candidata,
com avaliação temporal, promoção controlada e possibilidade de recuperação
da versão anterior. Dados fictícios permitem verificar o pipeline e
cenários operacionais, mas precisam permanecer identificados e separados
da evidência usada para medir desempenho real.

A discussão de paralelismo também foi vinculada às responsabilidades do
código. A proposta prioriza conexões limitadas, execução de I/O sem bloquear
o servidor, tarefas de CPU em workers separados e preservação das transações
da fila. O crescimento para múltiplos processos depende de distribuição
compartilhada dos eventos, além da criação de executores.

O [plano detalhado arquivado](../../../legacy/plano-update-jornadas-e-previsao.md)
organiza essas mudanças nos checkpoints 7 a 12, com tarefas separadas entre
DEVBackEnd e DEVFrontEnd. A consulta confirmou que Homolog e DEVFrontEnd
já contêm a integração anterior em 33bc734. Esta revisão não promoveu
novas alterações à Homolog ou à main.

O registro descreve decisões e propostas de planejamento. As respostas
de produto e a escolha de CatBoost foram confirmadas; o início da
implementação e os parâmetros operacionais ainda propostos permanecem
sujeitos ao aval do responsável. Cada commit funcional continuará condicionado aos testes
automatizados e ao aceite manual específico do checkpoint.
