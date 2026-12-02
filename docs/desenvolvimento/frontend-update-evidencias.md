# Evidências do frontend do update

Implementação na DEVFrontEnd. API v2 na DEVBackEnd em checkout separado;
nenhuma integração em Homolog ou main. O aceite manual permanece pendente
até o roteiro consolidado ao final do update.

## Checkpoint 7.3

- Portal `/plataforma` autenticado no contexto platform; provisionamento,
  convite de responsável e suspensão de empresas pela API real.
- Gestão `/empresa/gestao`: unidades, serviços, convites de recepção,
  profissionais e administradores de unidade; edição e revogação de vínculos.
- Sessões independentes client/operator/platform, restauração no servidor,
  erros sem substituição por dados fictícios e proteções contra respostas
  atrasadas depois de encerrar a sessão.
- Planos e checkout retirados do caminho ativo. URLs antigas de pagamento
  exibem uma explicação e retorno ao site.
- Estilos novos isolados, navegação adaptável e formulários com rótulos.
- Build de produção e 74 testes JS aprovados. Playwright Chromium real com
  API em 8001, PostgreSQL isolado em 5434 e e-mails entregues no Mailpit:
  provisionamento → aceite de convite → criação de unidade/serviço; acesso
  de cliente à plataforma rejeitado. Sem interceptação ou mock de API.

Execução E2E: configurar `E2E_BACKEND_DIR` para o diretório backend do
checkout auxiliar e `E2E_ENV_FILE` para seu `.env.update`, então executar
`npm run test:e2e`. A suíte recusa banco diferente de `temfyla_update` em
`127.0.0.1:5434`, limpa os registros do laboratório antes e depois da execução
e restaura as doze contas demonstrativas. O helper usa o transportador SMTP
real e lê o e-mail recebido no Mailpit. Não execute essa rotina em outro banco.
Tokens de ativação não são retornados pelas APIs públicas nem exibidos na UI.

O aceite físico de câmera, zoom, leitores de tela e aparelhos permanece
para o roteiro manual final; os testes automáticos não o substituem.

## Checkpoint 7.4

Cadastro de cliente, confirmação de e-mail, convite de uso único, recuperação
e perfil utilizam API v2 e e-mails reais do Mailpit. Dois cenários Playwright
passaram, incluindo recarga da sessão e reutilização de convite rejeitada.
A validação automatizada complementa os 74 testes JavaScript e o build.
