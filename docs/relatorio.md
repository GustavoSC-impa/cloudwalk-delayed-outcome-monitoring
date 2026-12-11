# Relatório — monitoramento de um modelo com desfechos atrasados


## 1. Problema

O modelo é fixo e dá uma probabilidade a cada transação na hora; o desfecho chega 14 dias depois. O monitor decide **toda segunda-feira 00:00 UTC**, usando só `replay.snapshot(t)` (previsões com `timestamp ≤ t` e desfechos com `available_at ≤ t`). Uma análise inicial mostrou que havia um comportamento anômalo no Brier das semanas de outubro a dezembro, isso guiou toda a análise e construção posterior.

## 2. Monitor de referência (com desfecho)

| Parâmetro | Escolha | Motivo |
|---|---|---|
| Métrica | Brier = média de (desfecho − probabilidade)² | Sugerida no enunciado; mede o erro das probabilidades.  |
| Janela | Desfechos que chegaram na semana anterior (`t − 7 dias < available_at ≤ t`) | Agrupa por chegada do desfecho: são as 750 transações da semana que terminou 2 semanas antes da decisão |
| Limiar | Brier ≥ 0,20 | Em 2022 + 2023 as semanas normais ficam até 0,134 e as ruins a partir de 0,326; o limiar está no meio do vão, ~10 desvios acima da média do histórico |
| Mínimo de amostras | 600 | Folga abaixo das 750 por semana; abaixo disso, "informação insuficiente" |

## 3. Sinal antecipado (sem desfecho)

| Parâmetro | Escolha | Motivo |
|---|---|---|
| Estatística | Média prevista das transações da semana anterior − referência | A probabilidade prevista é conhecida na hora; não espera desfecho |
| Referência | Média das médias semanais do histórico (12 semanas de 2022) e das semanas anteriores do fluxo **sem alerta**; acumulada, sem recomeçar a cada ano | Entre três referências comparadas (fixa de 2022, média móvel de 12 semanas e acumulada), a fixa e a acumulada separaram bem as semanas anômalas; a acumulada foi escolhida por se atualizar automaticamente. As semanas em alerta ficam fora para um episódio não contaminar a referência |
| Limiar | Diferença ≥ 0,02 (só com a previsão acima da referência) | Em 2023 as semanas normais ficam até 0,0171 e as anômalas a partir de 0,0230 (desvio semanal da média prevista no histórico ≈ 0,005) |
| Mínimo de amostras | 600 | Igual ao monitor |

**Atualização da referência:** numa aplicação real, incluir ou não as semanas em alerta na referência deveria depender do parecer de quem analisou o alerta. Aqui, sem essa análise, as semanas em alerta são descartadas.

## 4. Alertas e episódios

`alerta` é o **estado**: verdadeiro em toda decisão com estatística ≥ limiar. Um **episódio** é uma sequência de decisões consecutivas com alerta; começa no primeiro alerta (`instante_alerta`) e termina na primeira decisão sem alerta. A coluna `periodo` separa `desenvolvimento` (2023), `avaliacao` (2024) e `pos_fluxo` (06/01 e 13/01/2025, só chegada dos desfechos pendentes).

## 5. Resultados

| Estratégia | Período | Decisões | Com informação suficiente | Em alerta | Episódios (primeiro alerta) |
|---|---|---|---|---|---|
| Monitor de referência | desenvolvimento | 51 | 49 | 12 | 1 (24/07/2023) |
| Monitor de referência | avaliação | 53 | 53 | 12 | 1 (05/08/2024) |
| Monitor de referência | pós-fluxo | 2 | 2 | 0 | 0 |
| Sinal antecipado | desenvolvimento | 51 | 51 | 12 | 1 (10/07/2023) |
| Sinal antecipado | avaliação | 53 | 53 | 12 | 1 (22/07/2024) |
| Sinal antecipado | pós-fluxo | 2 | 0 | 0 | 0 |

- **Desenvolvimento:** o sinal alertou 2 semanas antes, como era esperado, do monitor de referência; nenhum episódio de uma estratégia ficou sem episódio correspondente na outra.
- **Avaliação (execução única):** os dois tiveram 1 episódio de 12 semanas; o sinal alertou **2 semanas antes** (22/07 × 05/08/2024).
- **Atraso estrutural:** o monitor de referência alerta 3 semanas depois do início da semana de transação (14 dias de espera + até 7 até a decisão); o sinal, 1 semana depois.


## 7. Limitações

- **Folga pequena do sinal:** ~0,003 de cada lado do limiar 0,02 em 2023, bem menor que a do Brier.
- **Referência do sinal:** descartar as semanas em alerta assume que todo alerta é problema; uma mudança legítima e permanente manteria o sinal em alerta.
- **Transparência:** gráficos de 2024 foram vistos nas análises auxiliares (escala dos eixos e comparação de referências), como análise posterior. Os parâmetros foram justificados só com 2022 + 2023.

## 8. Custo de processamento

Laptop, Docker (Linux), Python 3.12. Carga dos dados (`Replay`): ~0,8 s, uma vez. Loop de 51 decisões em 2023 (mediana de 5 execuções): monitor de referência 2,1 s (~41 ms/decisão); sinal 2,3 s (~44 ms/decisão). Comando completo (2 × 106 decisões, 2023 a 13/01/2025): ~16 s. O custo está em montar o `snapshot` cumulativo a cada semana; as estatísticas em si são instantâneas.
