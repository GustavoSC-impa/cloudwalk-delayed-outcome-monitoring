"""Recortes temporais seguros para um arquivo retrospectivo de previsões."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


DEFAULT_DATA = Path(__file__).resolve().parent / "dados"
PREDICTION_COLUMNS = [
    "id", "timestamp", "perfil_risco", "valor_transacao", "transacoes_7d",
    "dispositivo_novo", "canal", "probabilidade",
]
OUTCOME_COLUMNS = ["id", "desfecho", "available_at"]


def instante_utc(value: str | pd.Timestamp) -> pd.Timestamp:
    """Exige fuso explícito: uma data sem fuso é ambígua e será rejeitada."""
    instant = pd.Timestamp(value)
    if pd.isna(instant) or instant.tzinfo is None:
        raise ValueError("Informe um instante com fuso, por exemplo 2023-06-01T00:00:00Z.")
    return instant.tz_convert("UTC")


@dataclass(frozen=True)
class Snapshot:
    """Tudo que poderia ser conhecido no instante `ate`, inclusive o próprio instante."""

    ate: pd.Timestamp
    previsoes: pd.DataFrame
    rotuladas: pd.DataFrame


class Replay:
    """Carrega o arquivo completo, mas entrega apenas observações disponíveis em t.

    Use somente snapshot() em decisões simuladas. Isto é uma convenção de
    avaliação reproduzível, não um mecanismo de controle de acesso ao arquivo.
    """

    def __init__(self, dados: str | Path = DEFAULT_DATA):
        data = Path(dados)
        predictions = pd.read_csv(data / "previsoes.csv", dtype={"id": "string"})
        outcomes = pd.read_csv(data / "desfechos.csv", dtype={"id": "string"})
        if list(predictions.columns) != PREDICTION_COLUMNS:
            raise ValueError("Colunas de previsoes.csv não correspondem ao contrato.")
        if list(outcomes.columns) != OUTCOME_COLUMNS:
            raise ValueError("Colunas de desfechos.csv não correspondem ao contrato.")
        predictions["timestamp"] = pd.to_datetime(predictions["timestamp"], utc=True, errors="raise")
        outcomes["available_at"] = pd.to_datetime(outcomes["available_at"], utc=True, errors="raise")
        if predictions.isna().any().any() or outcomes.isna().any().any():
            raise ValueError("Os arquivos do desafio não admitem valores ausentes.")
        if predictions["id"].duplicated().any() or outcomes["id"].duplicated().any():
            raise ValueError("IDs devem ser únicos em cada arquivo.")
        if set(predictions["id"]) != set(outcomes["id"]):
            raise ValueError("O arquivo retrospectivo deve ter um desfecho para cada ID.")
        if not outcomes["desfecho"].isin([0, 1]).all():
            raise ValueError("Desfechos devem ser binários.")
        if not predictions["probabilidade"].between(0, 1, inclusive="neither").all():
            raise ValueError("Probabilidades devem estar entre zero e um, sem os extremos.")
        paired = predictions[["id", "timestamp"]].merge(outcomes, on="id", validate="one_to_one")
        if not ((paired["available_at"] - paired["timestamp"]) == pd.Timedelta(days=14)).all():
            raise ValueError("Cada rótulo deve ficar disponível exatamente 14 dias depois.")
        self._predictions = predictions.sort_values(["timestamp", "id"]).reset_index(drop=True)
        self._outcomes = outcomes

    def snapshot(self, ate: str | pd.Timestamp) -> Snapshot:
        cutoff = instante_utc(ate)
        seen = self._predictions.loc[self._predictions["timestamp"] <= cutoff].copy()
        available = self._outcomes.loc[self._outcomes["available_at"] <= cutoff]
        labeled = seen.merge(available, on="id", how="inner", validate="one_to_one")
        return Snapshot(cutoff, seen.reset_index(drop=True), labeled.reset_index(drop=True))


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspeciona o que já estaria disponível em uma data.")
    parser.add_argument("--ate", required=True, help="Instante com fuso, por exemplo 2023-06-01T00:00:00Z")
    parser.add_argument("--dados", type=Path, default=DEFAULT_DATA)
    args = parser.parse_args()
    snapshot = Replay(args.dados).snapshot(args.ate)
    print(f"Instante: {snapshot.ate.isoformat()}")
    print(f"Previsões conhecidas: {len(snapshot.previsoes):,}")
    print(f"Desfechos disponíveis: {len(snapshot.rotuladas):,}")
    if not snapshot.previsoes.empty:
        print(f"Previsão mais recente: {snapshot.previsoes['timestamp'].max().isoformat()}")
    if not snapshot.rotuladas.empty:
        print(f"Disponibilização mais recente: {snapshot.rotuladas['available_at'].max().isoformat()}")
    print("Nenhuma regra de detecção ou alerta foi aplicada.")


if __name__ == "__main__":
    main()
