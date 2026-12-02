# Jornadas e integrações

| Área | Estado atual |
| --- | --- |
| Plataforma/empresa | Plataforma provisiona empresa e responsável por convite. Responsável administra unidades, serviços e equipe; administração delegada tem escopo de unidade. |
| Telão e painel | Múltiplos ativos por serviço, números sem nomes no telão, estado recuperado via API e outbox durável. |
| Recepção | Emissão por e-mail ou presencial sem conta, confirmação da mesma senha, prioridade e decisão de cada cessão. |
| Cliente | Cadastro e verificação, entrada por código/QR, senhas em várias unidades, cancelamento permitido, pedido de cessão, histórico paginado e estrelas. |
| Profissional | Habilitação por serviço, um atendimento ativo global por pessoa, pausa e conclusão preservando os demais profissionais. |
| Checkout | Fora do protótipo; acesso empresarial por convite, sem confirmação de pagamento simulada. |
| Previsão e avisos | Referência configurada/histórica e worker CatBoost experimental. Conflito não muda a fila sozinho; avisos internos persistidos. |

A operação nova exige FastAPI e PostgreSQL. O treino de laboratório usa dados sintéticos e não sustenta promessa de precisão real. Push com app fechado, cobrança, convênio, agendas reservadas e integração de ausências permanecem fora deste recorte. A capacidade acompanha recursos habilitados e pausas; não há escala automática de turnos neste update.

Este estado corresponde às branches DEV e aos testes automatizados de 30/11/2026; o aceite físico final está pendente no [manual](../desenvolvimento/manual-validacao-update.md).
