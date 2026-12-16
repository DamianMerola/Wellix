"""Evaluadores deterministicos por tipo_condicion.

Todas las condiciones operan sobre una grilla temporal regular (un DataFrame por
pozo, indice = timestamp, columnas = id_variable). Cada evaluador devuelve una
mascara booleana: True en el instante t si la condicion se cumple en la ventana
que termina en t.

Semantica (documentada en README):
- Ventana W en minutos -> k = max(1, round(W / paso)) pasos; la ventana incluye
  n = k + 1 muestras [t-W, t]. W = 0 (instantanea) -> n = 1.
- TASA_CAMBIO + DENTRO_DE : cambio entre el extremo de la ventana y el valor en t
      BAJA: (v_t - max_ventana) / |max_ventana| <= -p
      SUBE: (v_t - min_ventana) / |min_ventana| >=  p
- TASA_CAMBIO + SOSTENIDA : media de la ventana actual vs media de la ventana
  inmediatamente anterior (mismo largo).
- ESTABILIDAD / CONGELADA : (max - min) / |media| <= tolerancia en la ventana.
- FLUCTUACION : (max - min) / |media de referencia| > p y al menos una subida y
  una bajada dentro de la ventana.
- DESVIACION : todos los puntos de la ventana alejados > p de la media de la
  ventana de referencia previa (por defecto 24 h).
- PCT_SETPOINT : valor / setpoint >= 1 - p (setpoint con forward-fill).
- UMBRAL : valor fuera de [min, max] del catalogo de variables.
- SIN_DATOS : ninguna muestra valida de ninguna variable durante la ventana.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import numpy as np
import pandas as pd

from ..config import ParametrosReglas
from ..models import CondicionRegla, Variable

EPS = 1e-9


@dataclass
class ParamsCondicion:
    ventana_min: float
    pct_cambio: float
    pct_tolerancia: float
    pct_setpoint: float
    ventana_referencia_min: Optional[float]
    operador: str
    tipo_ventana: str
    direccion: str


def resolver_parametros(cond: CondicionRegla, params: ParametrosReglas) -> ParamsCondicion:
    """Precedencia: YAML condicion > YAML regla > Excel > defaults YAML."""
    ov = params.condicion(cond.id_regla, cond.orden)
    rg = params.regla(cond.id_regla)
    d = params.defaults

    def pick(clave: str, excel_val: Any, defecto: Any) -> Any:
        for v in (ov.get(clave), rg.get(clave), excel_val, d.get(clave), defecto):
            if v is not None:
                return v
        return None

    ventana = pick("ventana_min", cond.ventana_min, 30)
    if cond.tipo_ventana == "INSTANTANEA" and "ventana_min" not in ov:
        ventana = 0
    return ParamsCondicion(
        ventana_min=float(ventana),
        pct_cambio=float(pick("pct_cambio", cond.pct_cambio, 0.2)),
        pct_tolerancia=float(pick("pct_tolerancia", cond.pct_tolerancia, 0.02)),
        pct_setpoint=float(pick("pct_setpoint", cond.pct_setpoint, 0.02)),
        ventana_referencia_min=pick("ventana_referencia_min", cond.ventana_referencia_min, None),
        operador=(ov.get("operador") or cond.operador or ">").strip(),
        tipo_ventana=(ov.get("tipo_ventana") or cond.tipo_ventana or "SOSTENIDA").upper(),
        direccion=(ov.get("direccion") or cond.direccion or "CUALQUIERA").upper(),
    )


@dataclass
class ContextoPozo:
    id_pozo: str
    sistema: str
    crudo: pd.DataFrame          # grilla con valores originales
    limpio: pd.DataFrame         # grilla sin valores fuera de escala (R02)
    paso_min: float
    variables: dict[str, Variable]
    min_puntos: int = 2


@dataclass
class ResultadoCondicion:
    condicion: CondicionRegla
    id_variable: str
    params: Optional[ParamsCondicion]
    mascara: pd.Series
    evaluable: bool = True
    motivo: Optional[str] = None
    series: dict[str, pd.Series] = field(default_factory=dict)
    esperado: str = ""

    def evidencia(self, t: pd.Timestamp, nombre_var: str) -> dict[str, Any]:
        ev: dict[str, Any] = {
            "id_variable": self.id_variable,
            "variable": nombre_var,
            "tipo_condicion": self.condicion.tipo_condicion,
            "esperado": self.esperado,
        }
        for clave, serie in self.series.items():
            v = serie.get(t) if serie is not None else None
            if v is None or (isinstance(v, float) and math.isnan(v)):
                ev[clave] = None
            elif clave == "cambio_pct":
                ev[clave] = round(float(v) * 100, 2)
            else:
                ev[clave] = round(float(v), 4)
        if ev.get("calidad_opc") is not None:
            ev["calidad_opc"] = int(ev["calidad_opc"])
            ev["diagnostico"] = describir_calidad_opc(ev["calidad_opc"])
        return ev


COL_CALIDAD = "CALIDAD"
AUXILIARES_SIN_DATOS = {COL_CALIDAD, "MARCHA"}
_SUBESTADO_BAD = {
    0: "Dato inválido (Bad)", 1: "Error de configuración", 2: "No conectado",
    3: "Falla del dispositivo", 4: "Falla del sensor", 5: "Último valor conocido",
    6: "Falla de comunicación", 7: "Fuera de servicio",
}


def describir_calidad_opc(codigo: Optional[int]) -> str:
    """Codigo de calidad OPC DA (bits 7-6 estado, 5-2 subestado)."""
    if codigo is None:
        return "Sin calidad"
    if codigo < 0:
        return "Sin valor ni calidad informada"
    if codigo >= 192:
        return "Calidad buena"
    if codigo >= 64:
        return f"Calidad incierta (OPC {codigo})"
    return f"{_SUBESTADO_BAD.get((codigo & 0x3C) >> 2, 'Dato inválido')} (OPC {codigo})"


# ---------------------------------------------------------------- utilidades

def _pasos(ventana_min: float, paso_min: float) -> int:
    if ventana_min <= 0:
        return 0
    return max(1, int(round(ventana_min / paso_min)))


def _cmp(op: str) -> Callable[[pd.Series, float], pd.Series]:
    op = (op or ">").replace(" ", "").upper()
    if op in (">=", "≥"):
        return lambda a, b: a >= b
    if op in ("<=", "≤"):
        return lambda a, b: a <= b
    if op == "<":
        return lambda a, b: a < b
    if op in ("==", "IGUAL", "="):
        return lambda a, b: np.isclose(a, b)
    return lambda a, b: a > b  # '>' y '<O>' (magnitud)


def _div(a: pd.Series, b: pd.Series) -> pd.Series:
    b = b.where(b.abs() > EPS)
    return a / b.abs()


def _rolling(s: pd.Series, n: int, minp: int):
    return s.rolling(window=max(1, n), min_periods=max(1, min(minp, n)))


def _ventana_indicador(ind: pd.Series, valido: pd.Series, n: int, minp: int, tipo: str) -> pd.Series:
    """Aplica SOSTENIDA (todos) / DENTRO_DE (alguno) / INSTANTANEA a un indicador puntual."""
    x = ind.astype(float).where(valido)
    if tipo == "INSTANTANEA" or n <= 1:
        return x.fillna(0).astype(bool)
    r = _rolling(x, n, minp)
    agg = r.min() if tipo == "SOSTENIDA" else r.max()
    return (agg == 1).fillna(False)


def _flecha(direccion: str) -> str:
    return {"SUBE": "↑", "BAJA": "↓", "ESTABLE": "CTE", "FLUCTUA": "↕"}.get(direccion, direccion)


def _no_evaluable(cond, var, idx, motivo) -> ResultadoCondicion:
    return ResultadoCondicion(cond, var, None, pd.Series(False, index=idx), False, motivo)


# ----------------------------------------------------------------- evaluadores

def _estabilidad(s: pd.Series, n: int, minp: int, tol: float) -> tuple[pd.Series, pd.Series]:
    r = _rolling(s, n, minp)
    rango = r.max() - r.min()
    media = r.mean()
    rel = _div(rango, media)
    rel = rel.where(media.abs() > EPS, np.where(rango.abs() <= EPS, 0.0, np.inf))
    rel = rel.where(r.count() >= minp)
    return (rel <= tol + EPS).fillna(False), rel


def _tasa_cambio(s: pd.Series, n: int, k: int, minp: int, p: ParamsCondicion):
    op = _cmp(p.operador)
    r = _rolling(s, n, minp)
    cnt = r.count()
    if p.tipo_ventana == "SOSTENIDA":
        actual = r.mean()
        ref_baja = ref_sube = actual.shift(n)
    else:
        actual = s
        ref_baja, ref_sube = r.max(), r.min()
    cambio_baja = _div(actual - ref_baja, ref_baja)
    cambio_sube = _div(actual - ref_sube, ref_sube)
    valido = cnt >= minp
    baja = op(-cambio_baja, p.pct_cambio) & valido
    sube = op(cambio_sube, p.pct_cambio) & valido
    d = p.direccion
    if d.startswith("BAJA"):
        m, cambio, ref = baja, cambio_baja, ref_baja
    elif d.startswith("SUBE"):
        m, cambio, ref = sube, cambio_sube, ref_sube
    else:
        m = baja | sube
        cambio = cambio_baja.where(cambio_baja.abs() >= cambio_sube.abs(), cambio_sube)
        ref = ref_baja.where(cambio_baja.abs() >= cambio_sube.abs(), ref_sube)
    if d.endswith("/ESTABLE"):
        est, _ = _estabilidad(s, n, minp, p.pct_tolerancia)
        m = m | est
    return m.fillna(False), actual, ref, cambio


def evaluar_condicion(
    cond: CondicionRegla,
    ctx: ContextoPozo,
    params: ParametrosReglas,
    id_variable: Optional[str] = None,
) -> ResultadoCondicion:
    var = id_variable or cond.id_variable
    idx = ctx.limpio.index
    p = resolver_parametros(cond, params)
    k = _pasos(p.ventana_min, ctx.paso_min)
    n = k + 1
    minp = 1 if n == 1 else min(ctx.min_puntos, n)
    tipo = cond.tipo_condicion
    pct = lambda x: f"{x * 100:g}%"
    vtxt = "instantánea" if p.ventana_min == 0 else f"{p.ventana_min:g} min"

    if tipo == "SIN_DATOS":
        cols = [c for c in ctx.crudo.columns if c in ctx.variables and ctx.variables[c].es_telemetria]
        cols = cols or [c for c in ctx.crudo.columns if c not in AUXILIARES_SIN_DATOS]
        hay = ctx.crudo[cols].notna().any(axis=1).astype(float) if cols else pd.Series(0.0, index=idx)
        cnt = hay.rolling(window=n, min_periods=n).sum()
        m = (cnt == 0).fillna(False)
        ultimo = pd.Series(np.where(hay > 0, np.arange(len(idx)), np.nan), index=idx).ffill().fillna(-1)
        # sin ningun dato previo: minutos desde el inicio de la lectura (cota inferior)
        min_sin = (np.arange(len(idx)) - ultimo) * ctx.paso_min
        series = {"minutos_sin_datos": min_sin}
        if COL_CALIDAD in ctx.crudo.columns:
            series["calidad_opc"] = ctx.crudo[COL_CALIDAD].ffill(limit=n)
        return ResultadoCondicion(cond, "TODAS", p, m, series=series,
                                  esperado=f"Sin registros válidos ≥ {vtxt}")

    if var not in ctx.limpio.columns or (
        tipo != "UMBRAL" and ctx.limpio[var].notna().sum() == 0
    ):
        return _no_evaluable(cond, var, idx, f"Sin datos para variable {var}")

    crudo = ctx.crudo[var]
    s = ctx.limpio[var]

    if tipo == "UMBRAL":
        v = ctx.variables.get(var)
        vmin = v.valor_minimo if v else None
        vmax = v.valor_maximo if v else None
        if cond.valor_umbral is not None and vmax is None:
            vmax = cond.valor_umbral
        if vmin is None and vmax is None:
            return _no_evaluable(cond, var, idx, f"Límites físicos no definidos para {var}")
        fuera = pd.Series(False, index=idx)
        if vmin is not None:
            fuera |= crudo < vmin
        if vmax is not None:
            fuera |= crudo > vmax
        m = _ventana_indicador(fuera, crudo.notna(), n, minp, p.tipo_ventana)
        lim = f"[{'' if vmin is None else f'{vmin:g}'}, {'' if vmax is None else f'{vmax:g}'}]"
        return ResultadoCondicion(cond, var, p, m, series={"valor_actual": crudo},
                                  esperado=f"Fuera de rango físico {lim}")

    if tipo in ("CONGELADA", "ESTABILIDAD"):
        base = crudo if tipo == "CONGELADA" else s
        m, rel = _estabilidad(base, n, max(minp, 2), p.pct_tolerancia)
        r = _rolling(base, n, minp)
        if tipo == "ESTABILIDAD" and p.tipo_ventana == "SOSTENIDA":
            # Coherente con TASA_CAMBIO sostenida: la media tampoco debe moverse
            # respecto de la ventana previa del mismo largo.
            media = r.mean()
            cambio_medias = _div(media - media.shift(n), media.shift(n))
            m = m & (cambio_medias.abs() <= p.pct_tolerancia + EPS).fillna(False)
            rel = pd.concat([rel, cambio_medias.abs()], axis=1).max(axis=1, skipna=False)
        txt = "Sin cambio" if tipo == "CONGELADA" else "CTE"
        return ResultadoCondicion(cond, var, p, m,
                                  series={"valor_actual": base, "valor_min": r.min(), "valor_max": r.max(), "cambio_pct": rel},
                                  esperado=f"{txt} (var ≤ {pct(p.pct_tolerancia)}) en {vtxt}")

    if tipo == "TASA_CAMBIO":
        m, actual, ref, cambio = _tasa_cambio(s, n, k, minp, p)
        return ResultadoCondicion(cond, var, p, m,
                                  series={"valor_actual": actual, "valor_anterior": ref, "cambio_pct": cambio},
                                  esperado=f"{_flecha(p.direccion)} > {pct(p.pct_cambio)} en {vtxt}")

    if tipo == "FLUCTUACION":
        r = _rolling(s, n, minp)
        nref = _pasos(p.ventana_referencia_min, ctx.paso_min) + 1 if p.ventana_referencia_min else n
        ref = _rolling(s, nref, minp).mean()
        amp = _div(r.max() - r.min(), ref)
        dif = s.diff()
        sube = (dif > EPS).astype(float).rolling(n, min_periods=1).sum()
        baja = (dif < -EPS).astype(float).rolling(n, min_periods=1).sum()
        m = (_cmp(p.operador)(amp, p.pct_cambio) & (sube >= 1) & (baja >= 1) & (r.count() >= minp)).fillna(False)
        return ResultadoCondicion(cond, var, p, m,
                                  series={"valor_actual": s, "valor_referencia": ref, "cambio_pct": amp},
                                  esperado=f"Fluctúa > {pct(p.pct_cambio)} en {vtxt}")

    if tipo == "DESVIACION":
        nref = _pasos(p.ventana_referencia_min or 1440, ctx.paso_min) + 1
        ref = _rolling(s, nref, minp).mean().shift(n)
        r = _rolling(s, n, minp)
        mn, mx, media = r.min(), r.max(), r.mean()
        arriba = mn > ref + ref.abs() * p.pct_cambio
        abajo = mx < ref - ref.abs() * p.pct_cambio
        m = arriba if p.direccion == "SUBE" else abajo if p.direccion == "BAJA" else (arriba | abajo)
        m = (m & (r.count() >= minp)).fillna(False)
        return ResultadoCondicion(cond, var, p, m,
                                  series={"valor_actual": media, "valor_referencia": ref, "cambio_pct": _div(media - ref, ref)},
                                  esperado=f"Desvío > {pct(p.pct_cambio)} vs referencia sostenido {vtxt}")

    if tipo == "PCT_SETPOINT":
        sp_id = cond.id_variable_setpoint
        if not sp_id or sp_id not in ctx.limpio.columns or ctx.limpio[sp_id].notna().sum() == 0:
            return _no_evaluable(cond, var, idx, f"Sin setpoint/límite {sp_id or '(no definido)'}")
        sp = ctx.limpio[sp_id].ffill()
        ratio = _div(s, sp)
        ind = ratio >= (1 - p.pct_setpoint)
        m = _ventana_indicador(ind, ratio.notna(), n, minp, p.tipo_ventana)
        return ResultadoCondicion(cond, var, p, m,
                                  series={"valor_actual": s, "valor_setpoint": sp, "ratio_setpoint": ratio},
                                  esperado=f"≥ {pct(1 - p.pct_setpoint)} del límite {sp_id} sostenido {vtxt}")

    return _no_evaluable(cond, var, idx, f"tipo_condicion no soportado: {tipo}")
