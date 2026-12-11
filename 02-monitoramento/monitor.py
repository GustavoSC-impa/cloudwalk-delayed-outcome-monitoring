"""Os dois monitores do desafio, decidindo semana a semana.

- Monitor de referência (com desfecho): Brier dos desfechos que chegaram na semana anterior.
- Sinal antecipado (sem desfecho): média prevista da semana anterior − referência acumulada.

Simula a passagem do tempo: em cada segunda-feira `t`, usa só `replay.snapshot(t)`
(previsões com timestamp <= t e desfechos com available_at <= t) e anota uma decisão.
Os parâmetros vêm de `entrega/parametros.json` (congelados).
"""

import json
from pathlib import Path

import pandas as pd

from graficos import semana_da_transacao
from replay import Replay

PASTA = Path(__file__).resolve().parent
PARAMETROS = PASTA / "entrega" / "parametros.json"
HISTORICO = PASTA / "dados" / "historico.csv"  # disponível desde o início: base da referência do sinal
PASTA_RESULTADOS = PASTA.parent / "results"  # results/ na raiz do repositório


def carregar_parametros(caminho=PARAMETROS):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def instantes_de_decisao(calendario, ate=None):
    """Todas as segundas-feiras 00:00 UTC da primeira à última decisão (ou até `ate`, inclusive)."""
    fim = pd.Timestamp(ate or calendario["ultima_decisao"])
    return pd.date_range(pd.Timestamp(calendario["primeira_decisao"]), fim, freq="7D")


def periodo(t, calendario):
    """Período do instante de decisão: desenvolvimento, avaliacao ou pos_fluxo."""
    if t < pd.Timestamp(calendario["inicio_avaliacao"]):
        return "desenvolvimento"
    if t <= pd.Timestamp(calendario["fim_fluxo"]):
        return "avaliacao"
    return "pos_fluxo"


def decidir_brier(snapshot, t, p):
    """Uma decisão do monitor de referência no instante `t`.

    `snapshot.rotuladas` já só tem desfechos com available_at <= t; aqui fica só a última semana.
    """
    rotuladas = snapshot.rotuladas
    janela = rotuladas[rotuladas["available_at"] > t - pd.Timedelta(days=p["janela_dias"])]
    n = len(janela)

    if n < p["minimo_observacoes"]:
        return {"estatistica": None, "n_observacoes": n, "alerta": False, "decisao": "informacao_insuficiente"}

    brier = ((janela["desfecho"] - janela["probabilidade"]) ** 2).mean()
    alerta = bool(brier >= p["limiar"])
    return {"estatistica": brier, "n_observacoes": n, "alerta": alerta,
            "decisao": "alerta" if alerta else "sem_alerta"}


def rodar_monitor_referencia(ate=None, parametros=None, replay=None):
    """Simula as decisões semanais do monitor de referência e devolve a tabela de decisões.

    `ate`: último instante a simular (ex.: "2023-12-31T23:59:59Z" para ficar só no desenvolvimento).
    """
    parametros = parametros or carregar_parametros()
    replay = replay or Replay()
    calendario, p = parametros["calendario"], parametros["monitor_referencia"]

    linhas = []
    for t in instantes_de_decisao(calendario, ate):
        decisao = decidir_brier(replay.snapshot(t), t, p)
        linhas.append({"instante_decisao": t, "estrategia": p["estrategia"], "periodo": periodo(t, calendario),
                       "limiar": p["limiar"], **decisao})

    colunas = ["instante_decisao", "estrategia", "periodo", "estatistica", "limiar", "n_observacoes",
               "alerta", "decisao"]
    return pd.DataFrame(linhas)[colunas]


def rodar_sinal(ate=None, parametros=None, replay=None):
    """Simula as decisões semanais do sinal antecipado (sem desfecho) e devolve a tabela de decisões.

    Em cada segunda `t`:
    1. pega as previsões da semana anterior (t − 7 dias < timestamp <= t) e calcula a média prevista;
    2. compara com a referência = média das médias semanais do histórico (2022) e das semanas
       anteriores do fluxo que NÃO deram alerta (acumulada, sem recomeçar a cada ano);
    3. alerta se média prevista − referência >= limiar;
    4. se não deu alerta, a semana entra na referência das próximas decisões.
    """
    parametros = parametros or carregar_parametros()
    replay = replay or Replay()
    calendario, p = parametros["calendario"], parametros["sinal_antecipado"]

    # Estado da referência: soma e quantidade das médias semanais que entram nela (começa com o histórico)
    hist = pd.read_csv(HISTORICO, parse_dates=["timestamp"])
    medias_hist = hist.groupby(semana_da_transacao(hist["timestamp"]))["probabilidade"].mean()
    soma, qtd = medias_hist.sum(), len(medias_hist)

    linhas = []
    for t in instantes_de_decisao(calendario, ate):
        previsoes = replay.snapshot(t).previsoes
        janela = previsoes[previsoes["timestamp"] > t - pd.Timedelta(days=p["janela_dias"])]
        n = len(janela)
        referencia = soma / qtd

        if n < p["minimo_observacoes"]:
            decisao = {"estatistica": None, "media_prevista": None, "alerta": False,
                       "decisao": "informacao_insuficiente"}
        else:
            media = janela["probabilidade"].mean()
            alerta = bool(media - referencia >= p["limiar"])
            decisao = {"estatistica": media - referencia, "media_prevista": media, "alerta": alerta,
                       "decisao": "alerta" if alerta else "sem_alerta"}
            if not alerta:  # semanas em alerta ficam fora da referência (para não contaminá-la)
                soma, qtd = soma + media, qtd + 1

        linhas.append({"instante_decisao": t, "estrategia": p["estrategia"], "periodo": periodo(t, calendario),
                       "limiar": p["limiar"], "n_observacoes": n, "referencia": referencia, **decisao})

    colunas = ["instante_decisao", "estrategia", "periodo", "estatistica", "limiar", "n_observacoes",
               "alerta", "decisao", "media_prevista", "referencia"]
    return pd.DataFrame(linhas)[colunas]


def episodios(decisoes):
    """Junta decisões consecutivas com alerta (da mesma estratégia) em episódios.

    Um episódio começa no primeiro alerta (instante_alerta) e termina na primeira decisão sem alerta.
    """
    d = decisoes.sort_values(["estrategia", "instante_decisao"]).copy()
    alerta_anterior = d.groupby("estrategia")["alerta"].shift(1, fill_value=False).astype(bool)
    d["episodio"] = (d["alerta"] & ~alerta_anterior).cumsum()  # +1 a cada alerta que não vinha de alerta

    return d[d["alerta"]].groupby("episodio").agg(
        estrategia=("estrategia", "first"),
        periodo=("periodo", "first"),
        instante_alerta=("instante_decisao", "first"),
        ultimo_alerta=("instante_decisao", "last"),
        semanas_em_alerta=("alerta", "size"),
    ).reset_index(drop=True)


def main():
    """Comando único: roda os dois monitores no calendário completo e salva as tabelas em results/.

    Uso (na raiz do repositório): uv run --frozen python 02-monitoramento/monitor.py
    """
    import time

    inicio = time.perf_counter()
    parametros = carregar_parametros()
    replay = Replay()

    decisoes = {"brier": rodar_monitor_referencia(parametros=parametros, replay=replay),
                "sinal": rodar_sinal(parametros=parametros, replay=replay)}

    PASTA_RESULTADOS.mkdir(exist_ok=True)
    for nome, tabela in decisoes.items():
        tabela.to_csv(PASTA_RESULTADOS / f"decisoes_{nome}.csv", index=False)
        eps = episodios(tabela)
        eps.to_csv(PASTA_RESULTADOS / f"episodios_{nome}.csv", index=False)

        print(f"\n== {nome}: {len(tabela)} decisões ==")
        print(tabela.groupby(["periodo", "decisao"]).size().to_string())
        print("Episódios:")
        print(eps.to_string(index=False) if len(eps) else "(nenhum)")

    print(f"\nTabelas salvas em {PASTA_RESULTADOS} ({time.perf_counter() - inicio:.1f} s no total)")


if __name__ == "__main__":
    main()
