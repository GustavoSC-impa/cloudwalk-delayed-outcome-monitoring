"""Gráficos reutilizáveis (Altair)."""

import altair as alt
import pandas as pd

# Cores. Para trocar: edite aqui ou, no notebook, graficos.CORES["Brier"] = "red"
CORES = {
    "Brier": "#4c78a8",                # azul
    "Probabilidade média": "#f58518",  # laranja
    "Erro médio": "#54a24b",           # verde
    "Anomalia": "#e45756",             # vermelho (faixa de fundo)
    # gráfico previsto x desfecho
    "Previsto": "#22b04b",             # verde (bolinha)
    "Desfecho": "#8b0018",             # vermelho escuro (bolinha)
    "Erro positivo": "#22b04b",        # verde (barra): desfecho > previsto
    "Erro negativo": "#8b0018",        # vermelho (barra): desfecho < previsto
}
CURVAS = ["Brier", "Probabilidade média"]  # curvas do gráfico de Brier


def brier_semanal(df):
    """Brier, erro médio e probabilidade média por semana da transação (agrupado por `timestamp`).

    `df` precisa das colunas: timestamp, desfecho, probabilidade.
    Devolve uma tabela com: semana (segunda-feira 00:00), brier, erro_medio, prob_media, taxa_real, n.
    erro_medio = média de (desfecho − probabilidade): > 0 o modelo subestima, < 0 superestima.
    taxa_real = média do desfecho (fração de transações com evento).
    """
    ts = df["timestamp"]
    semana = (ts - pd.to_timedelta(ts.dt.weekday, unit="D")).dt.normalize()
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


def _faixas_anomalas(tabela, limiar_anomalia):
    """Faixa de fundo vermelha nas semanas com Brier acima do limiar (de segunda a segunda)."""
    anomalas = tabela[tabela["brier"] > limiar_anomalia].copy()
    anomalas["fim"] = anomalas["semana"] + pd.Timedelta(days=7)
    return alt.Chart(anomalas).mark_rect(opacity=0.15, color=CORES["Anomalia"]).encode(x="semana:T", x2="fim:T")


def _tabela_para_grafico(df):
    tabela = brier_semanal(df)
    tabela["semana"] = tabela["semana"].dt.tz_localize(None)  # evita o navegador converter UTC para hora local
    return tabela


def grafico_brier_semanal(df, titulo="Brier por semana", limiar_anomalia=0.20):
    """Brier semanal + probabilidade média semanal + linha tracejada com o Brier médio do período.

    Semanas com Brier acima de `limiar_anomalia` ganham uma faixa vermelha de fundo.
    """
    tabela = _tabela_para_grafico(df)

    # Formato "longo" (uma linha por semana e curva), para o Altair colorir por curva
    longo = tabela.rename(columns={"brier": "Brier", "prob_media": "Probabilidade média"}).melt(
        id_vars=["semana", "n"], value_vars=CURVAS, var_name="curva", value_name="valor"
    )
    cores_curvas = [CORES[c] for c in CURVAS]
    cor = alt.Color("curva:N", title=None, scale=alt.Scale(domain=CURVAS, range=cores_curvas))

    curvas = alt.Chart(longo).mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("valor:Q", title="Brier / probabilidade", scale=alt.Scale(domain=[0.085, 0.400], nice=False)),
        color=cor,
        tooltip=["semana:T", "curva:N", alt.Tooltip("valor:Q", format=".4f"), "n:Q"],
    )

    media = pd.DataFrame({"brier_medio": [tabela["brier"].mean()]})
    linha_media = alt.Chart(media).mark_rule(strokeDash=[6, 4], color=CORES["Brier"]).encode(
        y="brier_medio:Q",
        tooltip=[alt.Tooltip("brier_medio:Q", title="Brier médio", format=".4f")],
    )

    faixas = _faixas_anomalas(tabela, limiar_anomalia)
    return (faixas + curvas + linha_media).properties(title=titulo, width=600, height=250)


def grafico_erro_semanal(df, titulo="Erro médio por semana", limiar_anomalia=0.20):
    """Erro médio semanal: média de (desfecho − probabilidade), o "Brier sem o quadrado".

    Acima de 0: aconteceram mais eventos do que o modelo previa (subestima o risco).
    Abaixo de 0: aconteceram menos (superestima). A linha preta marca o zero.
    Semanas com Brier acima de `limiar_anomalia` ganham uma faixa vermelha de fundo.
    """
    tabela = _tabela_para_grafico(df)

    curva = alt.Chart(tabela).mark_line(point={"color": CORES["Erro médio"]}, color=CORES["Erro médio"]).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("erro_medio:Q", title="Desfecho − probabilidade (média)"),
        tooltip=["semana:T", alt.Tooltip("erro_medio:Q", format="+.4f"), alt.Tooltip("brier:Q", format=".4f"), "n:Q"],
    )
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="black").encode(y="y:Q")

    faixas = _faixas_anomalas(tabela, limiar_anomalia)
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
