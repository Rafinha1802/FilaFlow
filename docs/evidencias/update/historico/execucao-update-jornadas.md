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
| 11.1 | Implementado na DEVBackEnd | CatBoost nativo treinado com 1.200 registros sintéticos, informados por agregados do banco original em modo somente leitura. Avaliação temporal e comparação com referência, sem alegação de precisão real. |
| 11.2 | Implementado na DEVBackEnd | Jobs com lease, recuperação, candidatos semanais e promoção/rollback controlados. 15 testes ML aprovados; inferência experimental publicada no laboratório. |
| 12.1 | Implementado na DEVBackEnd | API com dois workers Linux, eventos cruzando Windows/Linux e benchmark spawn em ambos; treino e jobs executados também no container. |
| 12.2 | Concluído automaticamente | Dez cenários E2E completos aprovados. Todos os portais entre 320 e 1440 px; teclado e câmera recusada; capturas anexadas em docs/evidencias/update. Um socket por contexto e replay agrupado, com teste específico contra tempestade de consultas. |
| 12.3 | Implementação e fechamento automatizado concluídos; aceite físico pendente | Inicializador completo com API/frontend/ML verificado, migrações 001–013, atualização de documentação e manual consolidado. Não houve promoção de branches. |

Homolog e main permanecem no estado anterior. O aceite manual final está
pendente e não deve ser confundido com a aprovação de implementação.

## Desenvolvimento e interpretação dos resultados

A rodada iniciou-se com a necessidade de transformar a apresentação visual
em jornadas operacionais completas. O diálogo não se limitou à aparência do
aplicativo: a criação de empresas, a delegação de responsabilidade e a entrada
do cliente passaram a exigir identidades e relações persistidas. A escolha
de convites pessoais substituiu a senha inicial compartilhada, preservando
a autoria do primeiro acesso. A distinção entre empresa, unidade e serviço
permaneceu necessária para que uma conta pudesse atuar em vários locais
sem adquirir, por consequência, poderes sobre todos eles.

Na definição de capacidade, a decisão de compartilhar a fila não eliminou
a especialização profissional. O atendimento foi modelado por pessoa
habilitada em um serviço, e a regra de exclusividade deixou de pressupor um
único atendimento para a fila inteira. Os testes com dois profissionais
evidenciaram essa diferença: concluir uma senha preservou a outra ativa.
O teste de atualização de banco legado, por sua vez, conservou os números
anteriores e marcou atendimentos sem recurso para conciliação explícita,
sem atribuir profissionais a partir de nomes livres.

O código e o QR passaram a representar uma credencial única por unidade,
com janela móvel de 24 horas. Essa opção liga a entrada digital ao serviço
real sem presumir presença física. Por esse motivo, a confirmação da
recepção continuou integrando o ciclo. A emissão pelo e-mail também foi
ligada à identidade confirmada do cliente e ao pedido já existente; não se
criou uma segunda fonte de senhas para o balcão.

A autonomia do cliente foi estabelecida com limites de domínio: cancelar
pendência ou espera é diferente de encerrar um atendimento ativo. Pedir
adiamento não altera posição. Cada decisão da recepção aprova uma cessão
da mesma prioridade, registrada separadamente da chegada original. Esses
limites foram exercitados da interface ao PostgreSQL, incluindo avaliação,
histórico e recuperação de notificações após recarga. As capturas da rodada
são automatizadas e usam exclusivamente cadastros fictícios do laboratório.

A escolha de CatBoost resultou em um experimento verificável, acompanhado
de uma referência estatística. O resultado de 4,83 minutos de erro absoluto
médio, diante de 4,84 da referência, não justifica afirmar ganho relevante
ou precisão em atendimento real. O valor do experimento foi demonstrar
extração restrita, divisão temporal, treino nativo e publicação controlada.
A revisão final acrescentou o registro da duração de referência conhecida
no início do atendimento: mudar o catálogo no futuro não deve reescrever
uma feature histórica. Dados sintéticos continuam identificados, e a rotina
semanal produz candidatos sem substituir modelos por mera passagem do tempo.

O paralelismo foi introduzido conforme a natureza do trabalho. Esperas SMTP
independentes usam executor de I/O limitado; simulação e treino usam worker
CPU separado, com spawn. As transições de fila continuam transacionais.
A medição com dois processos em Windows e Linux registrou custos locais,
sem convertê-los em promessa de escala de produção. A entrega de um evento
escrito no Windows a um WebSocket Linux demonstrou independência da memória
de um processo. No navegador, um transporte por contexto e agrupamento de
replay evitam multiplicar conexões e consultas por cartão.

Por decisão expressa do responsável, os commits foram registrados após
testes automatizados, e o aceite físico foi concentrado no final. O
[manual de validação](../../../desenvolvimento/manual-validacao-update.md)
materializa essa mudança de rito. A distinção é mantida neste histórico:
aprovação de implementação, execução automatizada e aceite do usuário são
evidências diferentes. Homolog e main permanecem fora da rodada de alterações.

## Mapa de commits da rodada

| Checkpoint | Branch | Commit de implementação |
| --- | --- | --- |
| 7.0 | DEVFrontEnd / DEVBackEnd | b9c7cb8 / fdf42db |
| 7.1 | DEVBackEnd | a66976c |
| 7.2 | DEVBackEnd | b4e556b |
| 7.3 | DEVFrontEnd | b6af9ca |
| 7.4 | DEVFrontEnd | 90b17ae |
| 8.1 | DEVBackEnd | ffca97d |
| 8.2 | DEVFrontEnd | 56d3752 |
| 8.3 | DEVBackEnd | 5bb8afd |
| 8.4 | DEVFrontEnd | 692fb14 |
| 9.1 | DEVBackEnd | 3090d53 |
| 9.2 | DEVFrontEnd | e439f55 |
| 10.1 | DEVBackEnd | e501006 |
| 10.2 | DEVFrontEnd | 6aedf6b |
| 11.1 | DEVBackEnd | cfcdf75 |
| 11.2 | DEVBackEnd | 08b27d2 |
| 12.1 | DEVBackEnd | 3fe4b7c |
| 12.2 | DEVFrontEnd | 14253da |
| 12.3 | Ambas DEV | Commit de fechamento identificado pelo log de cada branch |

Os commits não substituem o relato de testes, nem representam aceite manual.
Os artefatos privados de treino, arquivos de ambiente e caixa de e-mails não
fazem parte do histórico versionado. Evidências públicas são resumidas ou
produzidas com dados fictícios, sem tokens, senhas ou links de convite.

## Verificação final consolidada

- Backend: 93 testes aprovados; três casos de ML opt-in separados do ambiente
  HTTP. O aviso remanescente de Starlette/TestClient refere-se à dependência
  de teste legada e não provocou falhas.
- Ambiente ML: 15 testes aprovados, incluindo CatBoost nativo, promoção,
  rollback e dois processos spawn.
- Frontend: 75 testes JavaScript e build aprovados. Dez cenários Playwright
  completos passaram; após o último ajuste de domínio, ciclo, paralelismo
  profissional e evento Windows/Linux passaram novamente.
- Inicializador: API, frontend e worker iniciados pelo script e encerrados
  por ele; migrações e bootstrap repetidos preservaram configurações/dados.
- Revisão de versionamento: nenhum arquivo privado de ambiente, dataset ou
  artefato de modelo foi incluído. A procura por valores secretos locais nos
  arquivos versionados não encontrou correspondência; isso não substitui
  uma auditoria de segurança antes de operar com dados reais.

O [manual](../../../desenvolvimento/manual-validacao-update.md) apresenta os comandos
e resultados esperados para o aceite físico, inclusive câmera de telefone,
reconexão e cenários de várias empresas. O estado final continua restrito às
branches DEV e ao laboratório separado.
