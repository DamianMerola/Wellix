"""Genera datos sinteticos de demo con patrones que disparan reglas conocidas."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

POZOS = [
    # id, sistema, nombre, patron
    ("A-51", "PCP", "A-51", "R07"),
    ("I-133", "PCP", "I-133", "R05"),
    ("P-010", "PCP", "P-010", "normal"),
    ("F-262", "BES", "F-262", "R08"),
    ("B-077", "BES", "B-077", "R03"),
    ("K-152", "AIB", "K-152", "R18"),
    ("K-160", "AIB", "K-160", "R01"),
]


def generar(carpeta: Path, hasta: datetime | None = None, horas: int = 48, paso_min: int = 10, semilla: int = 7) -> None:
    rng = np.random.default_rng(semilla)
    hasta = (hasta or datetime.now()).replace(second=0, microsecond=0)
    hasta = hasta - timedelta(minutes=hasta.minute % paso_min)
    ts = pd.date_range(hasta - timedelta(hours=horas), hasta, freq=f"{paso_min}min")
    n = len(ts)
    evento = n - 12  # el patron ocurre ~2 h antes del final
    filas = []

    def serie(base, ruido=0.005):
        return base * (1 + rng.normal(0, ruido, n))

    for pid, sis, _, patron in POZOS:
        vals: dict[str, np.ndarray] = {}
        if sis == "PCP":
            vals["V01"] = serie(45)
            vals["V02"] = serie(60)
            vals["V03"] = serie(80)
            vals["V13"] = np.full(n, 90.0)
            vals["V14"] = np.full(n, 150.0)
            vals["V44"] = np.full(n, 55.0)
            if patron == "R07":
                vals["V02"][evento:] *= 0.65
                vals["V03"][evento:] *= 0.70
            if patron == "R05":
                vals["V01"][evento - 6:] = serie(54.5, 0.001)[evento - 6:]
        elif sis == "BES":
            vals["V15"] = serie(1000)
            vals["V16"] = serie(80)
            vals["V17"] = serie(50, 0.002)
            vals["V19"] = serie(100)
            vals["V25"] = serie(120)
            if patron == "R08":
                vals["V16"][evento:] *= 0.75
                vals["V19"][evento:] *= 1.30
        else:
            vals["V38"] = serie(8000)
            vals["V39"] = serie(20000)
            vals["V40"] = serie(144, 0.001)
            vals["V41"] = serie(6, 0.002)
            vals["V42"] = serie(300)
            if patron == "R18":
                for v, f in (("V39", 0.6), ("V38", 0.6), ("V42", 1.6)):
                    vals[v][evento:] *= f
            if patron == "R01":  # SCADA retiene el ultimo valor: todas las senales fijas
                for v in vals:
                    vals[v][evento:] = vals[v][evento]
        for var, arr in vals.items():
            for t, v in zip(ts, arr):
                if patron == "R03" and t > ts[evento]:
                    continue  # pozo deja de transmitir
                filas.append((pid, t, var, round(float(v), 3)))

    carpeta.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas, columns=["id_pozo", "timestamp", "id_variable", "valor"]).to_csv(carpeta / "telemetria.csv", index=False)
    pd.DataFrame([(p, s, n, "Diadema") for p, s, n, _ in POZOS],
                 columns=["id_pozo", "sistema", "nombre", "area"]).to_csv(carpeta / "pozos.csv", index=False)
