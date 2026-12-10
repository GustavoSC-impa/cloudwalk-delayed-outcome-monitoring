"""Gráficos reutilizáveis (Altair)."""

import altair as alt
import pandas as pd

# Cores. Para trocar: edite aqui ou, no notebook, graficos.CORES["Brier"] = "red"
CORES = {
    "Brier": "#4c78a8",                # azul
    "Probabilidade média": "#f58518",  # laranja
    "Erro médio": "#54a24b",           # verde
    "Zero": "#000000",                 # preto (linha do zero)
    "Anomalia": "#7f7f7f",             # cinza (faixa de fundo das semanas anômalas)
    # gráfico previsto x desfecho
    "Previsto": "#22b04b",             # verde (bolinha)
    "Desfecho": "#8b0018",             # vermelho escuro (bolinha)
    "Erro positivo": "#22b04b",        # verde (barra): desfecho > previsto
    "Erro negativo": "#8b0018",        # vermelho (barra): desfecho < previsto
}
CURVAS = ["Brier", "Probabilidade média"]  # curvas do gráfico de Brier

LIMIAR_ANOMALIA = 0.20              # semana anômala: Brier >= este valor
EIXO_MEDIA_PREVISTA = [0.18, 0.32]  # eixo y dos gráficos de média da previsão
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


def grafico_previsto_vs_desfecho(df, titulo="Previsto x desfecho por semana"):
    """Em cima: bolinha verde = probabilidade média prevista; vermelha = taxa real (média do desfecho).
    Embaixo: barra com o tamanho do erro |desfecho − previsto| da semana,
    verde se o erro é positivo (modelo subestimou), vermelha se negativo (superestimou).
    """
    tabela = _tabela_para_grafico(df)
    tabela["erro_abs"] = tabela["erro_medio"].abs()
    tabela["sinal"] = tabela["erro_medio"].ge(0).map({True: "Erro positivo", False: "Erro negativo"})
    tabela["ini"] = tabela["semana"] - pd.Timedelta(days=2)  # largura da barra: 2 dias para cada lado
    tabela["fim"] = tabela["semana"] + pd.Timedelta(days=2)

    x = alt.X("semana:T", title="Semana da transação")
    guias = alt.Chart(tabela).mark_rule(color="gray", opacity=0.4).encode(x=x)

    # Parte de cima: bolinhas
    pontos = tabela.rename(columns={"prob_media": "Previsto", "taxa_real": "Desfecho"}).melt(
        id_vars=["semana", "n"], value_vars=["Previsto", "Desfecho"], var_name="serie", value_name="valor"
    )
    bolinhas = alt.Chart(pontos).mark_circle(size=50, opacity=1).encode(
        x=alt.X("semana:T", axis=None),
        y=alt.Y("valor:Q", title="Probabilidade / taxa real", scale=alt.Scale(zero=False)),
        color=alt.Color("serie:N", title=None,
                        scale=alt.Scale(domain=["Previsto", "Desfecho"], range=[CORES["Previsto"], CORES["Desfecho"]])),
        tooltip=["semana:T", "serie:N", alt.Tooltip("valor:Q", format=".4f"), "n:Q"],
    )
    cima = (guias.encode(x=alt.X("semana:T", axis=None)) + bolinhas).properties(title=titulo, width=600, height=220)

    # Parte de baixo: barras penduradas (eixo invertido), cor pelo sinal do erro
    barras = alt.Chart(tabela).mark_bar(filled=False, strokeWidth=1.5).encode(
        x="ini:T",
        x2="fim:T",
        y=alt.Y("erro_abs:Q", title="|desfecho − previsto|", scale=alt.Scale(reverse=True)),
        y2=alt.datum(0),  # a barra vai do zero até o erro
        color=alt.Color("sinal:N", title=None,
                        scale=alt.Scale(domain=["Erro positivo", "Erro negativo"],
                                        range=[CORES["Erro positivo"], CORES["Erro negativo"]])),
        tooltip=["semana:T", alt.Tooltip("erro_medio:Q", title="desfecho − previsto", format="+.4f")],
    )
    baixo = (guias + barras).properties(width=600, height=120)

    return alt.vconcat(cima, baixo, spacing=0).resolve_scale(x="shared", color="independent")


def grafico_media_prevista(df, titulo="Probabilidade média prevista por semana", mascara=None):
    """Média da probabilidade prevista por semana + tracejado com a média do período (ex.: do ano).

    Não precisa de desfecho. Se `mascara` (de `mascara_anomalas`) for passada,
    as semanas anômalas ganham uma faixa cinza de fundo.
    """
    semana = semana_da_transacao(df["timestamp"]).dt.tz_localize(None).rename("semana")
    tabela = df.groupby(semana)["probabilidade"].agg(prob_media="mean", n="size").reset_index()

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
