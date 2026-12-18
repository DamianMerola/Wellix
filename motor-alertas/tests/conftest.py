import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wellix.config import ParametrosReglas  # noqa: E402
from wellix.engine.condiciones import ContextoPozo  # noqa: E402
from wellix.models import CondicionRegla, Variable  # noqa: E402

PASO = 10


def indice(n: int) -> pd.DatetimeIndex:
    return pd.date_range("2026-01-01", periods=n, freq=f"{PASO}min")


def variable(vid: str, vmin=None, vmax=None) -> Variable:
    return Variable(id_variable=vid, sistema="BES", nombre_variable=vid, unidad="u",
                    valor_minimo=vmin, valor_maximo=vmax, fuente="Telemetría", disponible=True)


def contexto(series: dict[str, list], variables: dict[str, Variable] | None = None) -> ContextoPozo:
    n = len(next(iter(series.values())))
    df = pd.DataFrame({k: np.array(v, dtype=float) for k, v in series.items()}, index=indice(n))
    variables = variables or {k: variable(k) for k in series}
    return ContextoPozo(id_pozo="P1", sistema="BES", crudo=df, limpio=df.copy(), paso_min=PASO,
                        variables=variables, min_puntos=2)


def condicion(tipo: str, var: str = "V01", **kw) -> CondicionRegla:
    base = dict(id_cond=1, id_regla="RT", orden=1, id_variable=var, nombre_variable=var,
                tipo_condicion=tipo, direccion="CUALQUIERA", operador=">", ventana_min=30,
                tipo_ventana="SOSTENIDA")
    base.update(kw)
    return CondicionRegla(**base)


@pytest.fixture
def params() -> ParametrosReglas:
    return ParametrosReglas(defaults={"pct_cambio": 0.2, "pct_tolerancia": 0.02, "pct_setpoint": 0.02})
