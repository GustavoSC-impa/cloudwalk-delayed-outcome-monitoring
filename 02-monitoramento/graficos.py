"""Gráficos reutilizáveis (Altair)."""

import altair as alt
import pandas as pd


def brier_semanal(df):
    """Brier por semana da transação (agrupado por `timestamp`).

    `df` precisa das colunas: timestamp, desfecho, probabilidade.
    Devolve uma tabela com: semana (segunda-feira 00:00), brier, n.
    """
    ts = df["timestamp"]
    semana = (ts - pd.to_timedelta(ts.dt.weekday, unit="D")).dt.normalize()
    erro2 = (df["desfecho"] - df["probabilidade"]) ** 2

    tabela = pd.DataFrame({"semana": semana, "erro2": erro2})
    return tabela.groupby("semana").agg(brier=("erro2", "mean"), n=("erro2", "size")).reset_index()


def grafico_brier_semanal(df, titulo="Brier por semana"):
    """Gráfico de linha do Brier semanal."""
    tabela = brier_semanal(df)
    tabela["semana"] = tabela["semana"].dt.tz_localize(None)  # evita o navegador converter UTC para hora local

    return alt.Chart(tabela).mark_line(point=True).encode(
        x=alt.X("semana:T", title="Semana da transação"),
        y=alt.Y("brier:Q", title="Brier (menor é melhor)", scale=alt.Scale(domain=[0.085, 0.400])),
        tooltip=["semana:T", alt.Tooltip("brier:Q", format=".4f"), "n:Q"],
    ).properties(title=titulo, width=600, height=250)
