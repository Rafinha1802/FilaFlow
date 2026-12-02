<p align="center">
  <img src="public/temfyla-logo.png" alt="TemFyla" width="230">
</p>

# TemFyla · Filas e atendimento

**Uma experiência conectada para quem espera e para quem atende.** O TemFyla reúne um portal web de cliente, gestão da empresa, recepção e consultório profissional em um monorepo React/Vite e FastAPI.

[Visão de produto](docs/produto/visao-e-modelo-de-negocio.md) · [Jornadas atuais](docs/produto/jornadas-e-status.md) · [Instalação do zero](docs/desenvolvimento/instalacao-do-zero.md) · [Documentação](docs/README.md)

## O produto

| Área | Jornada demonstrada |
| --- | --- |
| Site público | Apresenta segmentos e explica o fluxo; a prévia interativa da landing é ilustrativa. |
| Cliente · `/app` | Cria conta, acessa unidades, solicita e acompanha senhas, recebe avisos e consulta histórico/avaliações pela API. |
| Gestão · `/empresa/gestao` | Responsável administra unidades, serviços, recepção, profissionais e vínculos. |
| Recepção · `/empresa` | Confirma pré-check-in, emite senha, organiza prioridade e trata pedidos de adiamento. |
| Profissional · `/profissional` | Compartilha fila por serviço com outros profissionais e conclui seus próprios atendimentos. |
| Plataforma · `/plataforma` | Provisiona empresas de demonstração por convite pessoal. |
| Telão · `/empresa/totem` | Exibe chamadas da fila sem identificar clientes pelo nome. |

O PostgreSQL é a fonte persistente para contas, organizações, permissões, senhas, eventos e notificações. Uma senha conserva seu identificador do pedido do cliente à confirmação da recepção, chamada e conclusão profissional. O servidor aplica as permissões por empresa, unidade, função e serviço.

O CatBoost é um experimento local de previsão, não uma alegação de precisão em operação real. Planos, cobrança, push quando o app está fechado, agendas reservadas e integrações externas estão fora deste protótipo.

## Iniciar o ambiente local

Use Docker Desktop no Windows ou Docker Engine no Linux, Node.js 20+, Python 3.11 e o inicializador do projeto. A primeira inicialização cria configuração local ignorada pelo Git, sobe PostgreSQL e Mailpit, aplica migrações e prepara as contas demonstrativas.

```powershell
npm ci
python -m venv backend/.venv
& .\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
& .\backend\.venv\Scripts\python.exe scripts/iniciar_update.py --prepare
```

No Linux, substitua o executável do virtualenv por `./backend/.venv/bin/python`. O [guia completo](docs/desenvolvimento/instalacao-do-zero.md) descreve clonar `Homolog`, iniciar do zero, usar o worker experimental, conectar pelo DBeaver e validar rotas no Swagger.

| Serviço local | Endereço |
| --- | --- |
| Frontend | <http://localhost:5174> |
| Swagger · API v2 | <http://127.0.0.1:8001/docs> |
| PostgreSQL de laboratório | `127.0.0.1:5434`, database `temfyla_update` |
| Caixa de e-mails de teste | <http://127.0.0.1:8025> |

O arquivo `compose.yaml` também mantém o banco de desenvolvimento legado na porta `5433`; o fluxo integrado usa `compose.update.yaml` e o volume `update_postgres_data`. O [README do backend](backend/README.md) explica os containers, os contratos API e os limites da demonstração.

## Contas, testes e privacidade

O seed de demonstração mantém doze contas fictícias: uma plataforma, um responsável, duas recepcionistas e dois profissionais em cada unidade Centro/Norte, e dois clientes. Os e-mails usam domínios reservados; senhas locais são geradas e ficam nos arquivos `.env.update` ignorados pelo Git. A lista de contas, papéis e variáveis está no [manual atual](docs/desenvolvimento/manual-validacao-update.md).

`npm test` executa os testes JavaScript, `npm run build` valida a compilação e `pytest` cobre a API. `npm run test:e2e` verifica os fluxos com API/PostgreSQL reais no laboratório: limpa os registros de aplicação antes e depois e repõe as doze contas. Não execute os E2E enquanto estiver guardando dados manuais nesse banco.

Todos os nomes, contas e senhas versionados são dados de teste, sem relação com pessoas ou ambientes reais. O uso de `.invalid` não configura nem certifica conformidade com a LGPD. Antes de qualquer dado pessoal real, faça uma avaliação específica de segurança, privacidade, retenção e obrigações legais.

## Documentação

- [Manual de testes atuais e outcomes](docs/desenvolvimento/manual-validacao-update.md)
- [Arquitetura](docs/arquitetura/arquitetura-atual.md)
- [Evolução e checkpoints](docs/evidencias/update/historico/planejamento-checkpoints-finalizacao.md)
- [Evidências visuais automatizadas](docs/evidencias/update/README.md)
- [Testes e planos legados](docs/legacy/README.md)
