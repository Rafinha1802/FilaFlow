# Checkpoint 4 — documentação operacional do backend

A atualização do README do backend foi motivada pela distância entre os
contratos de API v2 atualmente usados e as instruções antigas, que descreviam
principalmente a API em memória e as filas legadas. O novo texto conserva a
identidade visual do produto e apresenta, em linguagem de operação, as
responsabilidades da API, os serviços Docker, a conexão do DBeaver, o Swagger,
o seed de contas e os limites da demonstração.

A documentação distingue o banco novo `temfyla_update` do banco legado,
descreve a instalação Linux/Windows e aponta para os testes e jornadas atuais.
O seed agora também tem a opção não destrutiva `--seed-demo`, que deixa a
preparação normal do projeto segura para reexecução; `--reset-lab` permanece
reservado ao banco de teste local e é explicitamente destrutivo.

Não houve alteração de schema nesta documentação. Os testes automatizados do
seed e do guard de banco seguem cobrindo inventário, endereços e restrição do
reset ao laboratório. Esta seção registra documentação e comportamento
observável; não constitui validação de conformidade legal ou aceite físico.
