# Laboratório isolado do update

O compose.update.yaml usa um projeto Docker próprio, PostgreSQL na porta
5434 e database temfyla_update. O banco original de desenvolvimento não é
alterado. Mailpit captura e-mails localmente: interface em 8025 e SMTP1025.
Suas portas são vinculadas a 127.0.0.1. A imagem Mailpit está fixada em
v1.34.0, versão verificada no projeto oficial ao preparar o ambiente.

Usando a venv da API, execute no checkout do backend:

```powershell
python scripts/preparar_update.py --start --migrate --platform
```

O script cria .env.update e backend/.env.update, ignorados pelo Git, sem
sobrescrever arquivos existentes. Gera senhas aleatórias e chave de sessão.
A conta criador@example.invalid usa a senha privada de PLATFORM_PASSWORD.
Consulte esse valor somente no arquivo local; não copie-o para logs ou docs.
O bootstrap não transforma uma conta comum existente em plataforma.

Migrações têm ledger com checksum e lock transacional. Uma aplicação repetida
preserva o estado; alterar uma migração já aplicada é rejeitado. --through N
limita temporariamente a versão em desenvolvimento. O estado final deve
usar todas as migrações entregues. Não use esse script no banco original:
o destino é validado explicitamente como 127.0.0.1:5434/temfyla_update.

```powershell
python -m uvicorn app.main:app --app-dir backend --env-file backend/.env.update --host 127.0.0.1 --port 8001
```

O frontend de desenvolvimento deve encaminhar /api para essa porta. SMTP e
PUBLIC_APP_URL permanecem configuráveis. Os e-mails contêm links de teste
reais de uso único; a API não devolve esses tokens nas respostas públicas.
Para expor o frontend em um telefone da rede local, configure o endereço
público do frontend corretamente. A câmera do navegador exige HTTPS ou
localhost; a alternativa de digitação do código continua disponível.

Validação de infraestrutura: projeto e healthchecks concluídos; migrações
001–013 aplicadas com ledger; bootstrap repetido preservou a conta. API
Windows e Linux responderam e compartilharam eventos. O teste físico final
permanece pendente; o frontend fornece o manual consolidado na sua branch.

O perfil linux constrói a API com dois workers na porta 8002; o perfil ml
constrói worker_linux com dependências nativas separadas e volume de modelos.
Esses perfis não são iniciados por padrão. A inicialização Windows pode
usar scripts/iniciar_update.py da DEVFrontEnd, que encontra este worktree,
incluindo --prepare e --ml. Não é necessário mesclar as branches para testar.

As configurações locais privadas pertencem ao laboratório. O exemplo
backend/.env.example lista as variáveis de operação sem segredos. A API
permanece sem CatBoost; backend/requirements-ml.txt pertence à venv/imagem
do worker. Produção exige banco explícito e configurações próprias.
