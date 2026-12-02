# Checkpoint 10.1 — referência de previsão

O servidor estima a duração por serviço e recurso a partir do histórico
recente, quando há amostra suficiente; caso contrário, identifica a duração
configurada. A capacidade é por pessoa habilitada, inclusive quando ela
compartilha serviços e unidades. Pausas não acrescentam capacidade. O tempo
decorrido de atendimento ativo não produz restante negativo.

Snapshots registram origem, instante e versão de contexto. O recálculo da
referência acompanha as transições, sem importar CatBoost na API. Falha
opcional de previsão preserva a transação de atendimento. O worker poderá
substituir o snapshot somente se a versão continuar válida.

O cliente consulta somente previsões próprias. A regra de conflito compara
janelas de chamada, duração do atendimento e margem de deslocamento
configurável em CONFLICT_TRAVEL_MARGIN_MINUTES (padrão 15, máximo 120).
Estimativas antigas são marcadas e não geram novos conflitos.

A faixa da referência é um envelope de cenários, sem alegação de cobertura
calibrada. A medição de cobertura pertence ao modelo e ao conjunto avaliado.
Cinco testes verificam recursos compartilhados, pausas, ocupação externa,
tempo restante e independência da biblioteca nativa.
