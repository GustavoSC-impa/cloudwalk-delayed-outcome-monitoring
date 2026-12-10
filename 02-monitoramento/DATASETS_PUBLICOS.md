# Datasets e geradores clássicos para monitoramento e concept drift

Fontes consultadas em **17 de novembro de 2026**. Há bases reais clássicas e
geradores sintéticos conhecidos. Para medir atraso de detecção e falsos alarmes
com uma referência controlada, o sintético é particularmente útil: sabemos
quando a relação entre entradas e desfechos muda.

## Bases reais

| Dataset | Dimensão | Uso possível | Limitações para este desafio |
|---|---|---|---|
| [Electricity / ELEC2 — OpenML 151](https://www.openml.org/d/151) | 45.312 observações, 8 preditores, alvo binário | Benchmark clássico de classificação em fluxo. Dados de eletricidade de New South Wales, também disponíveis em [River Elec2](https://riverml.xyz/latest/api/datasets/Elec2/). | Não fornece uma lista verdadeira de episódios de degradação. Preserve a ordem temporal e considere a dependência entre observações. |
| [Airlines — OpenML 1169](https://www.openml.org/d/1169) | 539.383 observações, 7 preditores, alvo binário `Delay` | Benchmark de classificação de atrasos de voos, útil para avaliação sequencial em escala maior. | A versão publicada tem atributos de horário/dia da semana, mas não um timestamp absoluto completo de cada voo. Preserve a ordem fornecida; não invente uma cronologia de semanas reais. |
| [Gas Sensor Array Drift — UCI 224](https://archive.ics.uci.edu/dataset/224/gas+sensor+array+drift+dataset) | 13.910 observações, 128 atributos derivados de 16 sensores, 6 classes, 10 lotes | Estudo de envelhecimento de sensores e perda de desempenho ao longo dos lotes de coleta. | Multiclasse e domínio diferente de crédito. Os lotes agregam meses e têm tamanhos distintos. Existe uma divergência de termos de uso na página, descrita abaixo. |

Em ELEC2, o alvo `UP/DOWN` compara o preço de New South Wales com uma média móvel
de 24 horas; não equivale simplesmente ao sinal do próximo retorno. Os exemplos
representam intervalos de meia hora, e a descrição original informa o período
de maio de 1996 a dezembro de 1998. Datas e preços vêm normalizados na versão
OpenML; a presença de uma coluna de data não significa que ela seja um timestamp
diretamente utilizável.

Para adaptar uma base real, treine o modelo somente no prefixo temporal,
congele-o e avalie o restante em ordem. Defina uma medida de desempenho e uma
referência de degradação antes de examinar o trecho reservado à avaliação.
Nos datasets acima, **o atraso de 14 dias seria uma simulação adicionada pelo
experimento**, não uma propriedade garantida da base original. Airlines permite
um atraso em número de eventos; associá-lo a dias exige reconstruir a cronologia
a partir de uma fonte com datas completas.

## Geradores sintéticos clássicos

| Gerador | Estrutura | Como produzir drift | Adequação |
|---|---|---|---|
| [SEA](https://github.com/online-ml/river/blob/main/river/datasets/synth/sea.py) | 3 atributos numéricos, alvo binário; 2 atributos determinam o alvo | Alterar o limiar aplicado à soma dos dois atributos relevantes | Caso mínimo, fácil de interpretar e com instante de mudança conhecido. |
| [STAGGER](https://github.com/online-ml/river/blob/main/river/datasets/synth/stagger.py) | 3 atributos categóricos: tamanho, forma e cor | Trocar a função lógica de classificação | Teste compacto para mudanças abruptas e recorrência de conceitos. |
| [AGRAWAL](https://github.com/online-ml/river/blob/main/river/datasets/synth/agrawal.py) | 9 atributos, 6 numéricos e 3 categóricos, 10 funções de classificação | Trocar a função que relaciona perfil e classe | Contexto semelhante à decisão de crédito, com salário, idade e empréstimo. É uma regra artificial de classificação, não uma medida real de inadimplência. |

Os geradores constam da implementação pública do **River** e têm referências aos
artigos originais. `SEA`, `STAGGER` e `Agrawal` com uma única função fixa não
introduzem drift automaticamente: é preciso alternar as funções/variantes ou
combinar dois fluxos. O
[ConceptDriftStream](https://github.com/online-ml/river/blob/main/river/datasets/synth/concept_drift_stream.py)
permite combinar fluxos com uma transição controlada por posição e largura.

O gerador deste pacote é próprio e utiliza probabilidades de eventos adversos,
desfechos Bernoulli e atraso de observação. Ele não é uma implementação de SEA,
STAGGER ou AGRAWAL. O River é uma alternativa de pesquisa e não precisa ser
instalado para realizar o desafio.

## Recomendação

Mantenha o **sintético fornecido** como desafio principal: permite verificar
falsos alarmes, mudanças inofensivas e degradação efetiva com condições conhecidas.
Use **ELEC2** como extensão com dados reais e **SEA ou AGRAWAL** para comparar o
método com benchmarks sintéticos publicados.

Drift em `P(X)` não implica necessariamente piora do modelo. Mudanças em `P(y|X)`
podem ocorrer sem qualquer mudança detectável nas entradas. Por isso, em uma
base real, mudanças de distribuição não são uma referência suficiente para
rotular automaticamente todos os alertas como corretos ou falsos.

## Fontes e termos de uso observados

Os downloads foram verificados **sem autenticação**, com HTTP 200, em 17/11/2026:

| Dataset | Download | Facilidade de preparação |
|---|---|---|
| ELEC2 | [ARFF do OpenML](https://openml.org/data/v1/download/2419/electricity.arff), cerca de 3,09 MB; [ZIP usado pelo River](https://maxhalford.github.io/files/datasets/electricity.zip), cerca de 714 KB | Pequeno e acessível. ARFF é um formato de tabela com descrição das colunas; a leitura exige um leitor como `scipy.io.arff`. |
| Airlines | [ARFF do OpenML](https://openml.org/data/v1/download/66526/airlines.arff), cerca de 19,17 MB | Download simples; a ausência de datas absolutas limita a adaptação de atrasos em dias. |
| Gas Sensor Array Drift | [ZIP do UCI](https://archive.ics.uci.edu/static/public/224/gas+sensor+array+drift+dataset.zip), cerca de 9,99 MB | Dez arquivos `.dat` no formato LibSVM: classe seguida de pares `indice:valor`. Requer leitura por lote e tratamento multiclasse. |

Os tamanhos de ARFF/ZIP do River vêm dos cabeçalhos HTTP, e os primeiros 2.048
bytes foram lidos. O ZIP do Gas Sensor foi baixado integralmente, aberto e teve
seu CRC conferido. [fontes-acesso.json](../docs/fontes-acesso.json) registra essas
verificações. Acesso ao arquivo não resolve as limitações de cronologia, rótulos
de mudança ou termos de uso descritas neste catálogo.

Para a edição de 4–6 horas, a equipe deve entregar o recorte já preparado e o
modelo/escore pronto se optar por uma base real. Baixar e adaptar outro dataset
é uma extensão, não parte da entrega essencial do candidato.

- [Metadados oficiais de ELEC2](https://www.openml.org/api/v1/json/data/151) e
  [Airlines](https://www.openml.org/api/v1/json/data/1169): o campo de licença
  informa `Public`, sem identificar uma licença padronizada. Isso confirma
  disponibilidade pública, mas não deve ser reescrito como CC BY ou domínio
  público. Consulte a origem antes de redistribuir esses arquivos.
- UCI Gas Sensor Drift: a descrição diz “exclusively for research purposes” e
  exclui uso comercial, enquanto o rodapé exibe CC BY 4.0. A divergência é real
  na fonte consultada; não o escolhemos para distribuição neste material.
  DOI [10.24432/C5RP6W](https://doi.org/10.24432/C5RP6W).
- Registros das verificações: `../docs/fontes-verificadas.json` e
  `../docs/fontes-openml.json`. Nenhuma base externa foi incorporada aos CSVs.
