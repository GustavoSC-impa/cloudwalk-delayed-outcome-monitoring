"""Gráficos reutilizáveis (Altair)."""

import altair as alt
import pandas as pd

# Cores. Para trocar: edite aqui ou, no notebook, graficos.CORES["Brier"] = "red"
CORES = {
    "Brier": "#4c78a8",                # azul
    "Limiar": "#000000",               # preto (linha do limiar de alerta, tracejada)
    "Probabilidade média": "#f58518",  # laranja
    "Erro médio": "#54a24b",           # verde
    "Zero": "#000000",                 # preto (linha do zero)
    "Referência": "#6a3d9a",           # roxo (média acumulada até a semana anterior)
    "Base": "#000000",                 # preto (média fixa do histórico 2022, tracejada)
    "Referência (bolinha)": "#1f77b4", # azul (bolinha da referência no gráfico previsão x referência)
    "Anomalia": "#7f7f7f",             # cinza (faixa de fundo das semanas anômalas)
    # gráfico previsto x desfecho
    "Previsto": "#22b04b",             # verde (bolinha)
    "Desfecho": "#8b0018",             # vermelho escuro (bolinha)
    "Erro positivo": "#22b04b",        # verde (barra): desfecho > previsto
    "Erro negativo": "#8b0018",        # vermelho (barra): desfecho < previsto
    # linha do tempo (transação → chegada do desfecho → alerta)
    "Transação": "#f58518",            # laranja (bolinha)
    "Chegada do desfecho": "#e41a1c",  # vermelho (bolinha)
    "Alerta": "#67000d",               # rubro (bolinha): alerta do monitor de referência (Brier)
    "Alerta do sinal": "#7b3294",      # roxo (bolinha): alerta do sinal antecipado
    "Mesma semana": "#000000",         # preto (linha ligando as bolinhas da mesma semana)
    "Faixa transação": "#d9d9d9",      # cinza claro (fundo)
    "Faixa chegada": "#a6a6a6",        # cinza médio (fundo)
    "Faixa alerta": "#737373",         # cinza escuro (fundo)
    "Faixa alerta sinal": "#c4c4c4",   # cinza entre o claro e o médio (fundo)
}
CURVAS = ["Brier", "Probabilidade média"]  # curvas do gráfico de Brier

LIMIAR_ANOMALIA = 0.20              # semana anômala: Brier >= este valor
EIXO_MEDIA_PREVISTA = [0.18, 0.32]  # eixo y dos gráficos de média da previsão
EIXO_DIFERENCA_REFERENCIA = [0, 0.07]  # eixo das barras |previsão − referência| (igual nos 3 modelos)
ROTULO_ANOMALIA = f"Semana anômala (Brier ≥ {LIMIAR_ANOMALIA:.2f})"


def semana_da_transacao(ts):
    """Segunda-feira 00:00 da semana de cada instante."""
    return (ts - pd.to_timedelta(ts.dt.weekday, unit="D")).dt.normalize()


def brier_semanal(df):
    """Brier, erro médio e probabilidade média por semana da transação (agrupado por `timestamp`).

    `df` precisa das colunas: timestamp, desfecho, probabilidade.
    Devolve uma tabela com: semana (segunda-feira 00:00), brier, erro_medio, prob_media, taxa_real, n.
    erro_medio = média de (desfecho − probabilidade): > 0 o modelo subestima, < 0 superestima.
    taxa_real = média do desfecho (fração de transações com evento).
    """
    semana = semana_da_transacao(df["timestamp"])
    erro = df["desfecho"] - df["probabilidade"]

    tabela = pd.DataFrame({
        "semana": semana, "erro": erro, "erro2": erro**2,
        "probabilidade": df["probabilidade"], "desfecho": df["desfecho"],
    })
    return tabela.groupby("semana").agg(
        brier=("erro2", "mean"),
        erro_medio=("erro", "mean"),
        prob_media=("probabilidade", "mean"),
        taxa_real=("desfecho", "mean"),
        n=("erro2", "size"),
    ).reset_index()


def media_prevista_semanal(df):
    """Média da probabilidade prevista por semana. Não precisa de desfecho.

    Devolve: semana (segunda-feira 00:00), prob_media, n.
    """
    semana = semana_da_transacao(df["timestamp"]).rename("semana")
    return df.groupby(semana)["probabilidade"].agg(prob_media="mean", n="size").reset_index()


def media_com_referencia(df, base, janela=None):
    """Média prevista por semana de `df` + referência calculada só com semanas anteriores.

    Junta as médias semanais da `base` (ex.: 12 semanas de 2022) com as de `df`, em ordem, e:
    - janela=None: referência da semana k = média de TODAS as semanas anteriores (base + 1..k−1).
      Ex.: 1ª semana: média das 12 de 2022; 2ª: (12 de 2022 + 1ª) / 13; ...
    - janela=6: referência da semana k = média das 6 semanas anteriores (média móvel).
      Se houver menos semanas anteriores que a janela, usa as que existem.
    """
    tabela = media_prevista_semanal(df)
    medias = pd.concat([media_prevista_semanal(base)["prob_media"], tabela["prob_media"]], ignore_index=True)

    if janela is None:
        media_ate_k = medias.expanding().mean()                     # média de tudo até a semana k
    else:
        media_ate_k = medias.rolling(janela, min_periods=1).mean()  # média das últimas `janela` até k

    # shift(1): a referência da semana k usa só as semanas ANTES de k
    tabela["referencia"] = media_ate_k.shift(1).iloc[-len(tabela):].to_numpy()
    return tabela


def media_com_referencia_fixa(df, base):
    """Média prevista por semana de `df` + referência FIXA: a média das médias semanais da `base`.

    Mesmas colunas de `media_com_referencia`, mas a referência é igual em todas as semanas.
    """
    tabela = media_prevista_semanal(df)
    tabela["referencia"] = media_prevista_semanal(base)["prob_media"].mean()
    return tabela


def mascara_anomalas(df, limiar=LIMIAR_ANOMALIA):
    """Máscara das semanas anômalas: True se o Brier da semana >= `limiar`.

    Precisa de desfecho. Devolve uma série True/False com a semana (segunda-feira) como índice.
    """
    tabela = brier_semanal(df)
    return pd.Series((tabela["brier"] >= limiar).values, index=tabela["semana"], name="anomala")


# --- Legenda -------------------------------------------------------------------
# O Altair só desenha legenda quando a cor vem de um campo dos dados. Então cada
# camada ganha um campo `item` com um rótulo fixo, e todas usam a mesma escala de cor.

def _cor_legenda(itens):
    """Cor pelo campo `item`. `itens` = {rótulo na legenda: cor}.

    Símbolos da legenda como traços grossos e opacos, para a cor aparecer bem.
    """
    legenda = alt.Legend(symbolType="stroke", symbolStrokeWidth=4, symbolOpacity=1, labelLimit=300)
    return alt.Color("item:N", title=None, sort=list(itens), legend=legenda,
                     scale=alt.Scale(domain=list(itens), range=list(itens.values())))


def _rotular(grafico, rotulo):
    """Cria o campo `item` com um rótulo fixo para todas as linhas da camada."""
    return grafico.transform_calculate(item=f"'{rotulo}'")


# --- Peças comuns --------------------------------------------------------------

def _faixas_anomalas(mascara, semanas, cor):
    """Faixa de fundo cinza (de segunda a segunda) nas semanas True da máscara que aparecem em `semanas`."""
    marcadas = mascara[mascara].index.tz_localize(None)  # mesmas datas sem fuso, como nos gráficos
    marcadas = marcadas[marcadas.isin(semanas)]          # só as semanas que estão no gráfico
    faixas = pd.DataFrame({"semana": marcadas, "fim": marcadas + pd.Timedelta(days=7)})
    return _rotular(alt.Chart(faixas), ROTULO_ANOMALIA).mark_rect(opacity=0.15).encode(
        x="semana:T", x2="fim:T", color=cor
    )


def _linha_horizontal(valor, rotulo, cor, tracejada=True):
    """Linha horizontal em y = `valor` (ex.: média do período), com rótulo na legenda."""
    tabela = pd.DataFrame({"y": [valor]})
    marca = {"strokeDash": [6, 4]} if tracejada else {}
    return _rotular(alt.Chart(tabela), rotulo).mark_rule(**marca).encode(
        y="y:Q", color=cor, tooltip=[alt.Tooltip("y:Q", title=rotulo, format=".4f")]
    )


def _tabela_para_grafico(df):
    tabela = brier_semanal(df)
    tabela["semana"] = tabela["semana"].dt.tz_localize(None)  # evita o navegador converter UTC para hora local
    return tabela


# --- Gráficos ------------------------------------------------------------------

def grafico_brier_semanal(df, titulo="Brier por semana", limiar_anomalia=LIMIAR_ANOMALIA):
    """Brier semanal + probabilidade média semanal + linha tracejada com o Brier médio do período.

    Semanas com Brier >= `limiar_anomalia` ganham uma faixa cinza de fundo.
    """
    tabela = _tabela_para_grafico(df)
    rotulo_media = "Brier médio do período (tracejado)"
    cor = _cor_legenda({
        "Brier": CORES["Brier"],
        "Probabilidade média": CORES["Probabilidade média"],
        rotulo_media: CORES["Brier"],
        ROTULO_ANOMALIA: CORES["Anomalia"],
    })

    # Formato "longo" (uma linha por semana e curva); o nome da curva vai no campo `item`
    longo = tabela.rename(columns={"brier": "Brier", "prob_media": "Probabilidade média"}).melt(
        id_vars=["semana", "n"], value_vars=CURVAS, var_name="item", value_name="valor"
    )
    curvas = alt.Chart(longo).mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("valor:Q", title="Brier / probabilidade", scale=alt.Scale(domain=[0.085, 0.400], nice=False)),
        color=cor,
        tooltip=["semana:T", "item:N", alt.Tooltip("valor:Q", format=".4f"), "n:Q"],
    )

    media = _linha_horizontal(tabela["brier"].mean(), rotulo_media, cor)
    faixas = _faixas_anomalas(mascara_anomalas(df, limiar_anomalia), tabela["semana"], cor)
    return (faixas + curvas + media).properties(title=titulo, width=600, height=250)


def grafico_erro_semanal(df, titulo="Erro médio por semana", limiar_anomalia=LIMIAR_ANOMALIA):
    """Erro médio semanal: média de (desfecho − probabilidade), o "Brier sem o quadrado".

    Acima de 0: aconteceram mais eventos do que o modelo previa (subestima o risco).
    Abaixo de 0: aconteceram menos (superestima). A linha preta marca o zero.
    Semanas com Brier >= `limiar_anomalia` ganham uma faixa cinza de fundo.
    """
    tabela = _tabela_para_grafico(df)
    rotulo_curva = "Desfecho − probabilidade (média da semana)"
    cor = _cor_legenda({
        rotulo_curva: CORES["Erro médio"],
        "Zero": CORES["Zero"],
        ROTULO_ANOMALIA: CORES["Anomalia"],
    })

    curva = _rotular(alt.Chart(tabela), rotulo_curva).mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("erro_medio:Q", title="Desfecho − probabilidade (média)"),
        color=cor,
        tooltip=["semana:T", alt.Tooltip("erro_medio:Q", format="+.4f"), alt.Tooltip("brier:Q", format=".4f"), "n:Q"],
    )
    zero = _linha_horizontal(0, "Zero", cor, tracejada=False)
    faixas = _faixas_anomalas(mascara_anomalas(df, limiar_anomalia), tabela["semana"], cor)
    return (faixas + zero + curva).properties(title=titulo, width=600, height=250)


def _grafico_bolinhas_barras(tabela, col_a, col_b, rotulos, cores, titulo, titulo_y, titulo_barras, eixo_y=None,
                             eixo_barras=None, mascara=None, limiar=None):
    """Em cima: bolinhas de duas séries por semana (a e b). Embaixo: barra com |b − a|,
    na cor de "positivo" se b >= a e de "negativo" se b < a.

    `rotulos` e `cores`: dicionários com as chaves "a", "b", "positivo", "negativo".
    `tabela` precisa das colunas semana (sem fuso), n, `col_a` e `col_b`. `eixo_y` e `eixo_barras`: [mín, máx] fixos (opcionais).
    `mascara` (de `mascara_anomalas`, opcional): faixa cinza de fundo nas semanas anômalas, nas duas partes.
    `limiar` (opcional): linha tracejada nas barras, no valor do limiar de alerta.
    """
    tabela = tabela.copy()
    tabela["diferenca"] = tabela[col_b] - tabela[col_a]
    tabela["diferenca_abs"] = tabela["diferenca"].abs()
    tabela["sinal"] = tabela["diferenca"].ge(0).map({True: rotulos["positivo"], False: rotulos["negativo"]})
    tabela["ini"] = tabela["semana"] - pd.Timedelta(days=2)  # largura da barra: 2 dias para cada lado
    tabela["fim"] = tabela["semana"] + pd.Timedelta(days=2)

    x = alt.X("semana:T", title="Semana da transação")
    guias = alt.Chart(tabela).mark_rule(color="gray", opacity=0.4).encode(x=x)

    # Parte de cima: bolinhas
    pontos = tabela.rename(columns={col_a: rotulos["a"], col_b: rotulos["b"]}).melt(
        id_vars=["semana", "n"], value_vars=[rotulos["a"], rotulos["b"]], var_name="serie", value_name="valor"
    )
    bolinhas = alt.Chart(pontos).mark_circle(size=50, opacity=1).encode(
        x=alt.X("semana:T", axis=None),
        y=alt.Y("valor:Q", title=titulo_y,
                scale=alt.Scale(domain=eixo_y, nice=False) if eixo_y else alt.Scale(zero=False)),
        color=alt.Color("serie:N", title=None,
                        scale=alt.Scale(domain=[rotulos["a"], rotulos["b"]], range=[cores["a"], cores["b"]])),
        tooltip=["semana:T", "serie:N", alt.Tooltip("valor:Q", format=".4f"), "n:Q"],
    )
    cima = guias.encode(x=alt.X("semana:T", axis=None)) + bolinhas

    # Parte de baixo: barras penduradas (eixo invertido), cor pelo sinal da diferença
    barras = alt.Chart(tabela).mark_bar(filled=False, strokeWidth=1.5).encode(
        x="ini:T",
        x2="fim:T",
        y=alt.Y("diferenca_abs:Q", title=titulo_barras,
                scale=alt.Scale(domain=eixo_barras, nice=False, reverse=True) if eixo_barras else alt.Scale(reverse=True)),
        y2=alt.datum(0),  # a barra vai do zero até a diferença
        color=alt.Color("sinal:N", title=None,
                        scale=alt.Scale(domain=[rotulos["positivo"], rotulos["negativo"]],
                                        range=[cores["positivo"], cores["negativo"]])),
        tooltip=["semana:T", alt.Tooltip("diferenca:Q", title=titulo_barras, format="+.4f")],
    )
    baixo = guias + barras
    if limiar is not None:
        rotulo_limiar = f"Limiar de alerta ({limiar:.3f}, só acima da referência)"
        linha = _linha_horizontal(limiar, rotulo_limiar, _cor_legenda({rotulo_limiar: CORES["Limiar"]}))
        baixo = (baixo + linha).resolve_scale(color="independent")

    # Faixa cinza das semanas anômalas, atrás de tudo (legenda só na parte de cima)
    if mascara is not None:
        escala = alt.Scale(domain=[ROTULO_ANOMALIA], range=[CORES["Anomalia"]])
        legenda = alt.Legend(symbolType="square", symbolOpacity=1)  # quadrado: a faixa é preenchida, não é linha
        faixa_cima = _faixas_anomalas(mascara, tabela["semana"], alt.Color("item:N", title=None, scale=escala,
                                                                           legend=legenda))
        faixa_baixo = _faixas_anomalas(mascara, tabela["semana"], alt.Color("item:N", scale=escala, legend=None))
        cima = (faixa_cima.encode(x=alt.X("semana:T", axis=None)) + cima).resolve_scale(color="independent")
        baixo = (faixa_baixo.encode(x=x) + baixo).resolve_scale(color="independent")

    cima = cima.properties(title=titulo, width=600, height=220)
    baixo = baixo.properties(width=600, height=120)
    return alt.vconcat(cima, baixo, spacing=0).resolve_scale(x="shared", color="independent")


def grafico_previsto_vs_desfecho(df, titulo="Previsto x desfecho por semana"):
    """Em cima: bolinha verde = probabilidade média prevista; vermelha = taxa real (média do desfecho).
    Embaixo: barra com o tamanho do erro |desfecho − previsto| da semana,
    verde se o erro é positivo (modelo subestimou), vermelha se negativo (superestimou).
    """
    return _grafico_bolinhas_barras(
        _tabela_para_grafico(df), col_a="prob_media", col_b="taxa_real",
        rotulos={"a": "Previsto", "b": "Desfecho", "positivo": "Erro positivo", "negativo": "Erro negativo"},
        cores={"a": CORES["Previsto"], "b": CORES["Desfecho"],
               "positivo": CORES["Erro positivo"], "negativo": CORES["Erro negativo"]},
        titulo=titulo, titulo_y="Probabilidade / taxa real", titulo_barras="|desfecho − previsto|",
    )


def grafico_previsao_vs_referencia(tabela, titulo="Previsão x referência por semana", mascara=None, limiar=None):
    """Em cima: bolinha laranja = probabilidade média prevista; azul = referência da semana.
    Embaixo: barra com |previsão − referência|, verde se a previsão ficou acima da referência
    e vermelha se ficou abaixo.

    `tabela` vem de `media_com_referencia` ou `media_com_referencia_fixa` (colunas prob_media e referencia).
    Se `mascara` (de `mascara_anomalas`) for passada, as semanas anômalas ganham uma faixa cinza de fundo.
    Se `limiar` for passado, as barras ganham uma linha tracejada no limiar de alerta.
    """
    tabela = tabela.copy()
    tabela["semana"] = tabela["semana"].dt.tz_localize(None)  # evita o navegador converter UTC para hora local
    return _grafico_bolinhas_barras(
        tabela, col_a="referencia", col_b="prob_media",
        rotulos={"a": "Referência", "b": "Previsão (média da semana)",
                 "positivo": "Previsão acima da referência", "negativo": "Previsão abaixo da referência"},
        cores={"a": CORES["Referência (bolinha)"], "b": CORES["Probabilidade média"],
               "positivo": CORES["Erro positivo"], "negativo": CORES["Erro negativo"]},
        titulo=titulo, titulo_y="Probabilidade média", titulo_barras="|previsão − referência|",
        eixo_y=EIXO_MEDIA_PREVISTA, eixo_barras=EIXO_DIFERENCA_REFERENCIA, mascara=mascara, limiar=limiar,
    )


def grafico_media_prevista(df, titulo="Probabilidade média prevista por semana", mascara=None):
    """Média da probabilidade prevista por semana + tracejado com a média do período (ex.: do ano).

    Não precisa de desfecho. Se `mascara` (de `mascara_anomalas`) for passada,
    as semanas anômalas ganham uma faixa cinza de fundo.
    """
    tabela = media_prevista_semanal(df)
    tabela["semana"] = tabela["semana"].dt.tz_localize(None)  # evita o navegador converter UTC para hora local

    rotulo_curva = "Probabilidade média prevista"
    rotulo_media = "Média do período (tracejado)"
    itens = {rotulo_curva: CORES["Probabilidade média"], rotulo_media: CORES["Probabilidade média"]}
    if mascara is not None:
        itens[ROTULO_ANOMALIA] = CORES["Anomalia"]
    cor = _cor_legenda(itens)

    curva = _rotular(alt.Chart(tabela), rotulo_curva).mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("prob_media:Q", title="Probabilidade média prevista",
                scale=alt.Scale(domain=EIXO_MEDIA_PREVISTA, nice=False)),
        color=cor,
        tooltip=["semana:T", alt.Tooltip("prob_media:Q", format=".4f"), "n:Q"],
    )
    media = _linha_horizontal(tabela["prob_media"].mean(), rotulo_media, cor)

    camadas = curva + media
    if mascara is not None:
        camadas = _faixas_anomalas(mascara, tabela["semana"], cor) + camadas
    return camadas.properties(title=titulo, width=600, height=250)


def grafico_media_vs_referencia(df, base, titulo="Média prevista x referência", mascara=None, janela=None,
                                linha_base=False):
    """Média prevista por semana (laranja) x referência com semanas anteriores (roxo).

    A referência é calculada por `media_com_referencia(df, base, janela)`: janela=None usa todas as
    semanas anteriores; janela=6 usa só as últimas 6 (média móvel). Não precisa de desfecho.
    Se `mascara` (de `mascara_anomalas`) for passada, as semanas anômalas ganham uma faixa cinza de fundo.
    Se `linha_base=True`, desenha uma linha tracejada com a média fixa da `base` (média das médias semanais).
    """
    tabela = media_com_referencia(df, base, janela)
    tabela["semana"] = tabela["semana"].dt.tz_localize(None)  # evita o navegador converter UTC para hora local

    rotulo_media = "Probabilidade média prevista"
    if janela is None:
        rotulo_ref = "Referência: média de todas as semanas anteriores"
    else:
        rotulo_ref = f"Referência: média das {janela} semanas anteriores"
    rotulo_base = "Média fixa da base (histórico 2022, tracejado)"
    itens = {rotulo_media: CORES["Probabilidade média"], rotulo_ref: CORES["Referência"]}
    if linha_base:
        itens[rotulo_base] = CORES["Base"]
    if mascara is not None:
        itens[ROTULO_ANOMALIA] = CORES["Anomalia"]
    cor = _cor_legenda(itens)

    longo = tabela.rename(columns={"prob_media": rotulo_media, "referencia": rotulo_ref}).melt(
        id_vars=["semana", "n"], value_vars=[rotulo_media, rotulo_ref], var_name="item", value_name="valor"
    )
    curvas = alt.Chart(longo).mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("valor:Q", title="Probabilidade média prevista",
                scale=alt.Scale(domain=EIXO_MEDIA_PREVISTA, nice=False)),
        color=cor,
        tooltip=["semana:T", "item:N", alt.Tooltip("valor:Q", format=".4f"), "n:Q"],
    )

    camadas = curvas
    if linha_base:
        media_base = media_prevista_semanal(base)["prob_media"].mean()
        camadas = camadas + _linha_horizontal(media_base, rotulo_base, cor)
    if mascara is not None:
        camadas = _faixas_anomalas(mascara, tabela["semana"], cor) + camadas
    return camadas.properties(title=titulo, width=600, height=250)


def grafico_brier_limiar(df, limiar=LIMIAR_ANOMALIA, titulo="Brier por semana e limiar de alerta"):
    """Brier por semana da transação + linha horizontal no limiar de alerta.

    `df` precisa de desfecho (colunas timestamp, desfecho, probabilidade).
    """
    tabela = _tabela_para_grafico(df)
    rotulo_limiar = f"Limiar de alerta ({limiar:.2f})"
    cor = _cor_legenda({"Brier da semana": CORES["Brier"], rotulo_limiar: CORES["Limiar"]})

    curva = _rotular(alt.Chart(tabela), "Brier da semana").mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("brier:Q", title="Brier (menor é melhor)", scale=alt.Scale(domain=[0.085, 0.400], nice=False)),
        color=cor,
        tooltip=["semana:T", alt.Tooltip("brier:Q", format=".4f"), "n:Q"],
    )
    linha = _linha_horizontal(limiar, rotulo_limiar, cor)
    return (curva + linha).properties(title=titulo, width=700, height=250)


def grafico_decisoes(decisoes, titulo="Decisões do monitor"):
    """Estatística de cada decisão (por instante de decisão) + limiar + faixa cinza nas decisões com alerta.

    `decisoes` é a tabela de `monitor.rodar_monitor_referencia`. Decisões com informação insuficiente
    não têm estatística e ficam sem ponto.
    """
    tabela = decisoes.copy()
    tabela["instante_decisao"] = tabela["instante_decisao"].dt.tz_localize(None)  # evita conversão p/ hora local
    limiar = tabela["limiar"].iloc[0]

    rotulo_estat = "Brier dos desfechos da última semana"
    rotulo_limiar = f"Limiar de alerta ({limiar:.2f})"
    rotulo_alerta = "Decisão com alerta (até a próxima decisão)"
    cor = _cor_legenda({rotulo_estat: CORES["Brier"], rotulo_limiar: CORES["Limiar"],
                        rotulo_alerta: CORES["Anomalia"]})

    curva = _rotular(alt.Chart(tabela), rotulo_estat).mark_line(point=True).encode(
        x=alt.X("instante_decisao:T", title="Instante da decisão (segunda-feira)", axis=alt.Axis(format="%m/%Y")),
        y=alt.Y("estatistica:Q", title="Brier", scale=alt.Scale(domain=[0.085, 0.400], nice=False)),
        color=cor,
        tooltip=["instante_decisao:T", "decisao:N", alt.Tooltip("estatistica:Q", format=".4f"), "n_observacoes:Q"],
    )
    linha = _linha_horizontal(limiar, rotulo_limiar, cor)

    alertas = tabela[tabela["alerta"]].copy()
    alertas["fim"] = alertas["instante_decisao"] + pd.Timedelta(days=7)
    faixas = _rotular(alt.Chart(alertas), rotulo_alerta).mark_rect(opacity=0.15).encode(
        x="instante_decisao:T", x2="fim:T", color=cor
    )
    return (faixas + curva + linha).properties(title=titulo, width=700, height=250)


def grafico_linha_do_tempo(decisoes, decisoes_sinal=None,
                           titulo="Linha do tempo: transação → chegada do desfecho → alerta"):
    """Cada semana de transação vira um conjunto de bolinhas ligadas por uma linha, de baixo para cima:
    laranja = semana da transação;
    roxo = decisão com alerta do sinal antecipado (1 semana depois), se `decisoes_sinal` for passada e houve alerta;
    vermelha = semana em que os desfechos dela chegaram (14 dias depois);
    rubro = decisão com alerta do monitor de referência (Brier) que usou esses desfechos (3 semanas depois), se houve.

    `decisoes`: tabela de `monitor.rodar_monitor_referencia` (a decisão em t usa as transações da semana
    que começou em t − 21 dias). `decisoes_sinal`: tabela de `monitor.rodar_sinal` (a decisão em t usa a
    semana que começou em t − 7 dias).
    """
    ordem = ["Alerta do Brier", "Chegada do desfecho", "Transação"]  # de cima para baixo
    fundos = [CORES["Faixa alerta"], CORES["Faixa chegada"], CORES["Faixa transação"]]
    if decisoes_sinal is not None:
        ordem.insert(2, "Alerta do sinal")
        fundos.insert(2, CORES["Faixa alerta sinal"])

    linhas = []

    def adicionar(semana, faixa, instante, passo):
        linhas.append({"semana_transacao": semana, "faixa": faixa, "item": faixa, "instante": instante,
                       "passo": passo})

    for _, d in decisoes[decisoes["decisao"] != "informacao_insuficiente"].iterrows():
        t = d["instante_decisao"].tz_localize(None)
        semana = t - pd.Timedelta(days=21)  # segunda-feira da semana de transação
        adicionar(semana, "Transação", semana, 1)
        adicionar(semana, "Chegada do desfecho", t - pd.Timedelta(days=7), 3)
        if d["alerta"]:
            adicionar(semana, "Alerta do Brier", t, 4)

    if decisoes_sinal is not None:
        for _, d in decisoes_sinal[decisoes_sinal["decisao"] != "informacao_insuficiente"].iterrows():
            t = d["instante_decisao"].tz_localize(None)
            semana = t - pd.Timedelta(days=7)
            adicionar(semana, "Transação", semana, 1)
            if d["alerta"]:
                adicionar(semana, "Alerta do sinal", t, 2)

    # a mesma semana pode aparecer nas duas tabelas: fica uma bolinha por semana e faixa
    pontos = pd.DataFrame(linhas).drop_duplicates(["semana_transacao", "faixa"])

    rotulo_linha = "Mesma semana de transação"
    cores_itens = {"Transação": CORES["Transação"], "Alerta do sinal": CORES["Alerta do sinal"],
                   "Chegada do desfecho": CORES["Chegada do desfecho"], "Alerta do Brier": CORES["Alerta"]}
    itens = {f: cores_itens[f] for f in reversed(ordem)}  # legenda de baixo para cima, como no gráfico
    itens[rotulo_linha] = CORES["Mesma semana"]
    cor = _cor_legenda(itens)
    y = alt.Y("faixa:N", sort=ordem, title=None)  # faixa = linha do gráfico; item = legenda

    fundo = alt.Chart(pd.DataFrame({"faixa": ordem})).mark_rect().encode(
        y=y, fill=alt.Fill("faixa:N", legend=None, scale=alt.Scale(domain=ordem, range=fundos)),
    )
    ligacoes = _rotular(alt.Chart(pontos), rotulo_linha).mark_line(strokeWidth=1).encode(
        x="instante:T", y=y, detail="semana_transacao:T", order="passo:Q", color=cor,
    )
    bolinhas = alt.Chart(pontos).mark_circle(size=60, opacity=1).encode(
        x=alt.X("instante:T", title="Data", axis=alt.Axis(format="%m/%Y")),
        y=y,
        color=cor,
        tooltip=[alt.Tooltip("semana_transacao:T", title="Semana da transação"), "item:N",
                 alt.Tooltip("instante:T", title="Data")],
    )
    return (fundo + ligacoes + bolinhas).resolve_scale(fill="independent").properties(
        title=titulo, width=800, height=60 * len(ordem)
    )
