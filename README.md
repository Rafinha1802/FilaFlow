<p align="center">
  <img src="public/temfyla-logo.png" alt="TemFyla" width="240">
</p>

# 🚀 TemFyla · Gestão de filas e atendimento

**Uma experiência para quem espera e para quem atende.** O TemFyla reúne o app web do cliente, o painel da empresa e o consultório digital num monorepo React/Vite + FastAPI.

[Visão do produto](docs/produto/visao-e-modelo-de-negocio.md) · [Jornadas](docs/produto/jornadas-e-status.md) · [Ambiente local](docs/desenvolvimento/ambiente-local.md) · [Documentação](docs/README.md)

## ✨ Explore o ecossistema

| Área | O que você encontra | Estado atual |
| --- | --- | --- |
| Site · `/` | Segmentos e prévia interativa | Apresentação; prévia ilustrativa |
| Cliente · `/app` | Cadastro, código/QR, senhas, histórico, estrelas e avisos | API e PostgreSQL reais no laboratório |
| Plataforma · `/plataforma` | Provisionamento restrito de empresas e responsáveis | Convites pessoais de uso único |
| Gestão · `/empresa/gestao` | Unidades, serviços, equipe e permissões | Gestão real por empresa/unidade |
| Painel/recepção · `/empresa/dashboard` | Emissão por e-mail, confirmação, prioridade e adiamento | Operação persistida e atualizações ao vivo |
| Profissional · `/profissional` | Fila especializada compartilhada e conclusão do próprio atendimento | Um ativo por pessoa, vários profissionais por serviço |
| Telão · `/empresa/totem` | Números chamados e profissionais | Sem nome dos clientes |
| Checkout · `/checkout` | Orientação para acesso por convite | Contratação retirada do protótipo |

## ⚡ Da emissão à chamada

A mesma senha passa do pedido do cliente à confirmação da recepção, chamada e conclusão profissional. Contas, empresas, unidades, habilitações e estados persistem no PostgreSQL. Avisos são internos ao app e recuperados ao reabrir. A previsão distingue duração configurada, histórico e CatBoost experimental; seu treino sintético não demonstra precisão real.

O update está nas branches de desenvolvimento, com aceite manual pendente. Comece pelo [manual consolidado de validação](docs/desenvolvimento/manual-validacao-update.md) e veja as [evidências visuais](docs/evidencias/update/README.md). Homolog e main só receberão esta entrega após a validação combinada.

## 🛠️ Rode o projeto

Na raiz, instale as dependências com `npm ci`. Para este update, o [manual](docs/desenvolvimento/manual-validacao-update.md) inicia os checkouts DEV juntos, PostgreSQL e Mailpit isolados, sem alterar o banco anterior. O frontend abre em `http://localhost:5174/`. Use `npm run build` para gerar `dist/`. O [guia Windows anterior](docs/desenvolvimento/ambiente-local.md) continua como referência da jornada legada.

O [README do backend](backend/README.md) apresenta a API e os contratos implementados. O [guia do desenvolvedor](docs/desenvolvimento/README.md) explica como atualizar as docs.

## 💳 Planos apresentados na interface

| Plano | Mensal | Equivalente mensal no anual | Público proposto |
| --- | ---: | ---: | --- |
| Starter | R$ 89 | R$ 69 | Consultórios e autônomos |
| Profissional | R$ 189 | R$ 149 | Clínicas e equipes |
| Enterprise | R$ 499 | R$ 399 | Redes e operações multiunidade |

Os valores preservam a proposta comercial histórica. Planos e cobrança ficam fora das jornadas ativas deste protótipo. Veja a [visão de produto](docs/produto/visao-e-modelo-de-negocio.md) para o escopo de validação.
