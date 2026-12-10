# Desafio 2 — monitoramento de um modelo com desfechos atrasados

Um modelo atribui uma probabilidade de evento adverso a cada transação. As previsões são imediatas; a confirmação de cada desfecho chega **14 dias depois**. A equipe quer saber quando o modelo precisa de investigação, sem tratar toda mudança no perfil das transações como perda de qualidade.

Os dados são inteiramente sintéticos. Não há pessoas, estabelecimentos ou transações reais. O modelo já está fixo e seus escores são fornecidos: o desafio é monitorá-lo, sem retreiná-lo.

Dedicação sugerida: **4 a 6 horas após preparar o ambiente**; a instalação inicial fica fora desse período. O relatório pode ter até **2 páginas**, além de gráficos e código. Priorize o escopo essencial; extensões são opcionais.

Conhecimentos esperados: **Python, manipulação básica de tabelas com pandas e noções de probabilidade**, como médias, proporções e variabilidade amostral. Não é necessário conhecer técnicas específicas de detecção de mudanças.

## Escopo essencial

1. Implemente uma referência simples que monitore desempenho usando apenas os desfechos já disponíveis. Escolha e justifique uma métrica, a janela de observação e uma regra de alerta.
2. Proponha um sinal que possa reagir antes da chegada desses desfechos. Ele pode usar características, escores, diferenças em relação ao histórico ou outra ideia explicável. Compare-o à referência e discuta situações em que esse sinal dispara sem perda de desempenho.
3. Simule a passagem do tempo. Em cada instante, consulte somente o que era conhecido naquele momento, atualize o estado do monitor e registre sua decisão. Escolha previamente a cadência, um mínimo de amostras e o tratamento de alertas repetidos.
4. Separe o desenho da estratégia de sua avaliação posterior. Congele as escolhas antes de consultar o período de avaliação. **Congelar significa salvar os parâmetros e as regras escolhidas e não alterá-los depois de iniciar a avaliação; não é necessário implementar hashes.** Relate limitações, custo de processamento e os sinais que justificariam uma investigação humana.

Uma referência possível é o **Brier**, `média((desfecho − probabilidade)²)`, calculado apenas nos registros com desfecho disponível; menor é melhor. Para o sinal sem desfechos, você pode comparar uma média ou proporção atual com o histórico. São exemplos, não escolhas obrigatórias. Basta uma métrica rotulada e um sinal sem rótulos; não é necessário monitorar todas as variáveis.

Não existe obrigação de usar um teste estatístico específico, nem de obter alertas perfeitos. Uma regra simples bem avaliada é suficiente. `P(X)` representa a distribuição das características; `P(Y|X)`, a distribuição do desfecho para um dado conjunto de características. Mudança em `P(X)` não implica necessariamente mudança em `P(Y|X)`; estabilidade nas características observadas também não garante estabilidade do modelo.

## Extensões opcionais

Depois de concluir o essencial, você pode explorar múltiplos sinais, testes estatísticos mais elaborados, atualização da referência, otimização do processamento ou análise detalhada da recuperação. Essas extensões não são necessárias para uma boa entrega dentro das 4–6 horas.

Se optar por analisar recuperação, defina também quando um episódio permanece ativo e quando termina; inclua `instante_encerramento` e a indicação de episódio ainda aberto na tabela de episódios. Um alerta encerrado não comprova, por si só, recuperação do desempenho.

## Arquivos

| Arquivo | Conteúdo e uso |
| --- | --- |
| `dados/historico.csv` | 9.000 observações históricas com escores e desfechos, todos disponíveis antes do início do fluxo. Pode ser usado como referência inicial. |
| `dados/previsoes.csv` | 78.000 previsões em ordem cronológica, com características disponíveis no instante da decisão. Sem desfechos. |
| `dados/desfechos.csv` | Um desfecho por ID e o instante em que passa a estar disponível. É um arquivo retrospectivamente completo. |
| `dados/metadados.json` | Datas, tamanho, convenções e SHA-256 dos arquivos. |
| `replay.py` | Leitor que fornece recortes de dados disponíveis em um instante. Não contém um detector. |
| `DICIONARIO.md` | Tipos, unidades, domínios e regras de disponibilidade. |
| [`DATASETS_PUBLICOS.md`](DATASETS_PUBLICOS.md) | Referências de bases públicas para extensões; não é necessário baixá-las para realizar o exercício. |

**Não faça um join completo de `desfechos.csv` ao fluxo para tomar decisões.** O fato de o arquivo conter todos os desfechos não os torna conhecidos no passado. Para decidir em `t`, são permitidas somente previsões com `timestamp <= t` e desfechos com `available_at <= t`, unidos por `id`.

## Separação temporal

Todos os instantes são UTC. Os intervalos abaixo incluem o início e excluem o fim.

| Finalidade | Intervalo das transações |
| --- | --- |
| Histórico inicial | `[2022-09-26T00:00:00Z, 2022-12-19T00:00:00Z)` |
| Desenvolvimento da estratégia | `[2023-01-02T00:00:00Z, 2024-01-01T00:00:00Z)` — 52 semanas |
| Avaliação final | `[2024-01-01T00:00:00Z, 2024-12-30T00:00:00Z)` — 52 semanas |

O histórico tem um intervalo de 14 dias até o fluxo, de modo que todos os seus desfechos já chegaram. Há cenários de mudança e estabilidade nas duas partes do fluxo; as datas e os tipos de cada episódio ficam reservados à avaliação da equipe.

Ao encerrar o desenvolvimento, use somente a informação disponível **estritamente antes de `2024-01-01T00:00:00Z`**. Isso deixa os desfechos das duas últimas semanas de desenvolvimento ainda parcialmente indisponíveis. Não use esses desfechos para escolher retrospectivamente os parâmetros. É permitido que cheguem normalmente durante a avaliação, alimentando uma regra de atualização já definida. Não ajuste a estratégia com base nos resultados dessa avaliação.

Depois do fim das previsões, continue a simulação até `2025-01-13T00:00:00Z` para receber os desfechos pendentes. Esse trecho é apenas a entrega dos desfechos restantes; reporte seus alertas separadamente dos alertas emitidos durante o fluxo. As janelas de desempenho devem deixar explícito se agrupam transações por `timestamp` ou rótulos por `available_at`.

## Primeiro contato

Execute os comandos na **raiz do pacote**, que contém `pyproject.toml` e a pasta `02-monitoramento`, após preparar o ambiente conforme o README geral. O recorte abaixo apenas inspeciona uma data; não escolhe limiares nem produz alertas.

```bash
uv run --frozen python 02-monitoramento/replay.py --ate 2023-06-01T00:00:00Z
```

No código do seu monitor, a interface é a seguinte. Salve seu script ao lado de `replay.py` e execute-o a partir da raiz com `uv run --frozen python 02-monitoramento/seu_script.py`; `Replay()` localiza os dados ao lado do leitor, independentemente do diretório de execução.

```python
from replay import Replay

replay = Replay()
snapshot = replay.snapshot("2023-06-01T00:00:00Z")
previsoes_ja_vistas = snapshot.previsoes
previsoes_com_desfecho_disponivel = snapshot.rotuladas
```

`previsoes` não contém a coluna `desfecho`. `rotuladas` contém apenas a interseção entre previsões já observadas e desfechos disponíveis. O recorte é cumulativo; ao iterar, você precisa evitar contar novamente os mesmos IDs se sua implementação for incremental. O leitor exige um fuso explícito e aceita instantes equivalentes com outros offsets.

O histórico inicial é uma referência independente, disponível desde o começo, e não é incluído nos snapshots. Decida como usá-lo e evite contar seu desempenho como parte da avaliação. O leitor não impede que alguém abra os CSVs diretamente; respeitar a ordem temporal faz parte do exercício.

## Entrega esperada

- Código executável com um comando documentado, dependências e semente quando houver aleatoriedade.
- Relatório de até duas páginas com as duas estratégias, os parâmetros escolhidos e o motivo de cada escolha; gráficos podem ficar em anexo.
- Uma tabela de decisões por instante, incluindo `instante_decisao`, `estrategia`, `estatistica`, `limiar`, `n_observacoes` e `alerta`; registre explicitamente quando não há informação suficiente. Documente se `alerta` significa um novo disparo naquele instante ou o estado de um episódio ainda ativo.
- Uma tabela de episódios de alerta, após o tratamento de repetições, com pelo menos `estrategia` e `instante_alerta`.
- Um ou mais gráficos que distingam o instante da transação, a chegada dos desfechos e o instante do alerta. Qualquer curva retrospectiva com todos os desfechos deve estar identificada como análise posterior, sem uso nas decisões.
- Comparação das estratégias no desenvolvimento e uma execução única na avaliação, com quantidade de alertas, cobertura, limitações e custo de execução. Descreva como medir falsos alertas e atraso de detecção.

A equipe calculará falsos alertas e atraso de detecção usando os episódios reservados, a partir dos arquivos de alerta entregues. Você não precisa adivinhar datas verdadeiras de mudança para entregar o exercício. Separe a falta de alerta de um atraso medido: um episódio não detectado não tem atraso zero.

## Como a entrega será avaliada

Serão considerados o respeito à disponibilidade temporal, a clareza da hipótese, a simplicidade da implementação, a comparação com a referência e a análise de falsos alertas. A avaliação também distingue alertas durante mudança sem perda, detecções de perda efetiva e episódios não detectados. A análise detalhada de recuperação será considerada apenas se apresentada como extensão opcional. Mudanças no perfil podem ser informativas, mas um alerta de investigação não comprova, sozinho, que o modelo piorou.

Não use o ID, a posição da linha ou datas fixas como um detector de episódios. Se receber o kit completo da organização, não consulte `instrutor/`, o gerador ou seus testes ao desenvolver a solução: esses arquivos contêm a verdade usada na avaliação. O pacote do candidato inclui somente o enunciado, o dicionário, os dados, o leitor e as dependências.
