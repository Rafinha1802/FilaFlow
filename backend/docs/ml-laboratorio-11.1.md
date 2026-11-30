# CatBoost: laboratório do checkpoint 11.1

Python 3.11; dependências fixadas em `requirements-ml.txt`, instaladas numa
`.venv-ml` separada. A API não precisa dessas dependências. Não comitar venv,
datasets, modelos nem manifests locais em `ml/artifacts/`.

Na pasta `backend`, executar:

```powershell
python -m venv .venv-ml
.venv-ml\Scripts\python -m pip install -r requirements-ml.txt
.venv-ml\Scripts\python -m ml.laboratory --rows 1200 --threads 1
$env:RUN_ML_TRAINING='1'
.venv-ml\Scripts\python -m pytest tests/test_ml_training.py -q
```

Para contextualizar a fábrica com estatísticas existentes, fornecer a URL
em `ML_SOURCE_DATABASE_URL` e acrescentar `--aggregate-database`. Essa conexão
é somente leitura. A consulta retorna contagens, quantidade de filas e mediana
de duração; não seleciona nomes, documentos, e-mails ou identificadores de
clientes. Os dados produzidos continuam sintéticos. Os tempos muito pequenos
de testes existentes não representam atendimentos clínicos e a fábrica usa uma
escala própria quando há menos de 100 observações concluídas.

O extrator operacional separado usa somente categorias pseudonimizadas de
empresa, unidade, serviço e recurso, horário UTC, dia da semana, prioridade
e duração configurada. Não inclui avaliações ou atributos do paciente. IDs
de recurso pseudonimizados continuam categorias operacionais, sem promessa
de anonimização. Uma observação cujo fim não era conhecido no corte mantém
`censored=true` e não entra como alvo completo do MultiQuantile.

O treino utiliza `MultiQuantile:alpha=0.1,0.5,0.9`, CPU e semente 42. Divide
os exemplos cronologicamente em aproximadamente 70% treino, 15% validação
para parada antecipada e 15% teste futuro. Remove dos cortes de treino e
validação labels que ainda não haviam terminado naquele momento. O conjunto
de teste não escolhe hiperparâmetros. O baseline compara quantis históricos
de serviço/recurso, serviço e empresa, com duração configurada se insuficiente.

Execução realizada em 30/11/2026: 1.200 exemplos sintéticos, cinco censurados;
836 de treino, 179 de validação e 180 de teste. Modelo com 78 árvores,
treino em 1,18 s e lote de teste em 1,89 ms, uma thread. MAE de 4,835 min
(referência: 4,843), pinball médio 1,503 (referência: 1,507), cobertura
P10–P90 de 81,1% (referência: 82,8%). Estes números medem apenas o laboratório;
não demonstram precisão clínica ou operacional. O ganho foi pequeno.

O diretório de saída contém modelo nativo `.cbm`, dataset allowlist,
manifest com hash/origens separadas e avaliação temporal. Artefatos locais
são privados. A ativação operacional dependerá de dados observados e revisão
manual no checkpoint 11.2; um modelo sintético não passa por essa promoção.
