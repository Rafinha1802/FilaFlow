# Checkpoint 1 — Contas fictícias do laboratório

Este checkpoint substitui a dependência de múltiplos seeds manuais por um inventário reproduzível para o laboratório isolado. A seleção do conjunto foi feita com base na jornada que a aplicação precisa demonstrar: uma organização, duas unidades, recepção e profissionais em cada unidade, dois clientes e uma identidade de plataforma.

O inventário persistente contém doze contas: uma de plataforma; uma responsável pela Clínica Vida; quatro de recepção, duas por unidade; quatro profissionais, dois por unidade; e dois clientes. Todas usam identificadores estáveis e endereços reservados sob `.invalid`. Os nomes, filas, unidades, vínculos e senhas são dados de demonstração, sem associação com pessoas ou organizações reais.

O comando `scripts/preparar_update.py --reset-lab` foi acrescentado para limpar exclusivamente o banco `temfyla_update` publicado em `127.0.0.1:5434` e repor esse conjunto. A função recusa outros hosts, portas e nomes de banco; preserva o controle de migrações e não imprime segredos. Uma senha local gerada é compartilhada pelas contas de demonstração; a conta de plataforma conserva sua própria senha local. Os valores permanecem nos arquivos ignorados `.env.update` e `backend/.env.update`.

O reset do laboratório foi separado das migrações e dos dados do banco de desenvolvimento antigo. O código não executou o reset em nenhum banco nesta etapa. A validação automatizada cobre as doze identidades únicas, a distribuição das funções e a recusa de destinos fora do laboratório: sete testes focados passaram em 2 de dezembro de 2026. A compilação dos módulos Python também passou. A validação contra o PostgreSQL ativo permanece para a execução manual final do laboratório.
