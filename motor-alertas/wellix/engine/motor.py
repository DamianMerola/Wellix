"""Motor de evaluacion: aplica el catalogo de reglas a la telemetria de cada pozo."""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Optional

import numpy as np
import pandas as pd

from ..config import ParametrosReglas
from ..models import AlertaGenerada, Pozo, Regla, Variable, normalizar_sistema
from .condiciones import ContextoPozo, ResultadoCondicion, evaluar_condicion, resolver_parametros

log = logging.getLogger(__name__)


@dataclass
class NoEvaluable:
    id_pozo: str
    id_regla: str
    motivo: str


@dataclass
class ResultadoPozo:
    alertas: list[AlertaGenerada] = field(default_factory=list)
    no_evaluables: list[NoEvaluable] = field(default_factory=list)


# ---------------------------------------------------------------- preparacion

def inferir_paso_min(ts: pd.Series) -> float:
    d = pd.Series(pd.to_datetime(ts).sort_values().unique()).diff().dropna()
    d = d[d > pd.Timedelta(0)]
    if d.empty:
        return 10.0
    return max(1.0, round(d.median().total_seconds() / 60.0))


def preparar_grilla(
    tel: pd.DataFrame,
    desde: pd.Timestamp,
    hasta: pd.Timestamp,
    frecuencia: str = "auto",
) -> tuple[pd.DataFrame, float]:
    """tel (formato largo: timestamp, id_variable, valor) -> grilla ancha regular."""
    if frecuencia == "auto":
        paso = inferir_paso_min(tel["timestamp"]) if not tel.empty else 10.0
    else:
        paso = pd.Timedelta(frecuencia).total_seconds() / 60.0
    freq = f"{int(paso)}min"
    inicio = pd.Timestamp(desde).floor(freq)
    indice = pd.date_range(inicio, pd.Timestamp(hasta), freq=freq)
    if tel.empty:
        return pd.DataFrame(index=indice), paso
    ancho = tel.pivot_table(index="timestamp", columns="id_variable", values="valor", aggfunc="mean")
    ancho.index = pd.to_datetime(ancho.index)
    # Resample alineado al origen de la grilla: cada punto representa (t - paso, t]
    ancho = ancho.resample(freq, origin=inicio, label="right", closed="right").mean()
    return ancho.reindex(indice), paso


def limpiar_fuera_de_escala(grilla: pd.DataFrame, variables: dict[str, Variable]) -> pd.DataFrame:
    """R02: los valores fuera de los limites fisicos se excluyen del resto del analisis."""
    limpio = grilla.copy()
    for col in limpio.columns:
        v = variables.get(col)
        if not v:
            continue
        if v.valor_minimo is not None:
            limpio.loc[limpio[col] < v.valor_minimo, col] = np.nan
        if v.valor_maximo is not None:
            limpio.loc[limpio[col] > v.valor_maximo, col] = np.nan
    return limpio


# ------------------------------------------------------------------- logica

def combinar(resultados: list[ResultadoCondicion], idx: pd.Index) -> pd.Series:
    """Combina mascaras segun operador_logico (Y tiene precedencia sobre O)."""
    if not resultados:
        return pd.Series(False, index=idx)
    grupos: list[pd.Series] = []
    actual = resultados[0].mascara.copy()
    for prev, res in zip(resultados, resultados[1:]):
        op = (prev.condicion.operador_logico or "Y").strip().upper()
        if op == "O":
            grupos.append(actual)
            actual = res.mascara.copy()
        else:
            actual = actual & res.mascara
    grupos.append(actual)
    out = grupos[0]
    for g in grupos[1:]:
        out = out | g
    return out.fillna(False).astype(bool)


def episodios(mascara: pd.Series) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Tramos contiguos donde la mascara es True."""
    m = mascara.fillna(False).astype(bool).to_numpy()
    if not m.any():
        return []
    idx = mascara.index
    cambios = np.diff(np.concatenate(([0], m.astype(int), [0])))
    inicios = np.where(cambios == 1)[0]
    fines = np.where(cambios == -1)[0] - 1
    return [(idx[i], idx[f]) for i, f in zip(inicios, fines)]


def _id_alerta(*partes: str) -> str:
    return "ALT-" + hashlib.sha1("|".join(partes).encode()).hexdigest()[:12].upper()


def _t_deteccion(idx: pd.DatetimeIndex, ini: pd.Timestamp, fin: pd.Timestamp, desde: pd.Timestamp) -> pd.Timestamp:
    """Primer punto de la grilla del episodio dentro de [desde, hasta]."""
    return ini if ini >= desde else idx[(idx >= desde) & (idx <= fin)][0]


def _limpiar_json(obj):
    if isinstance(obj, dict):
        return {k: _limpiar_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_limpiar_json(v) for v in obj]
    if isinstance(obj, float) and (np.isnan(obj) or np.isinf(obj)):
        return None
    return obj


# -------------------------------------------------------------------- motor

class MotorReglas:
    def __init__(self, variables: dict[str, Variable], reglas: dict[str, Regla], params: ParametrosReglas):
        self.variables = variables
        self.params = params
        incluir_borr = bool(params.eval("incluir_borradores", True))
        estados = {"PUBLICADA"} | ({"BORRADOR"} if incluir_borr else set())
        self.reglas = [
            r for r in reglas.values()
            if r.estado in estados and r.condiciones and params.regla(r.id_regla).get("activa", True) is not False
        ]
        self.versiones = {r.id_regla: r.version_hash() for r in self.reglas}
        self.variables_setpoint = {
            c.id_variable_setpoint for r in reglas.values() for c in r.condiciones if c.id_variable_setpoint
        }

    def lookback_min(self) -> float:
        """Historia necesaria antes de 'desde' para evaluar ventanas y referencias."""
        mx = 0.0
        for r in self.reglas:
            for c in r.condiciones:
                p = resolver_parametros(c, self.params)
                total = 2 * p.ventana_min + (p.ventana_referencia_min or 0)
                if c.tipo_condicion == "DESVIACION":
                    total += p.ventana_referencia_min or 1440
                mx = max(mx, total)
        return mx

    def reglas_para(self, sistema: str) -> list[Regla]:
        s = normalizar_sistema(sistema)
        habilitados = self.params.eval("sistemas_habilitados", None)
        if habilitados and s not in {normalizar_sistema(x) for x in habilitados}:
            return []
        return [r for r in self.reglas if r.sistema in ("TODOS", s)]

    def _variables_todas(self, ctx: ContextoPozo, regla: Regla) -> list[str]:
        solo_disp = bool(self.params.eval("solo_variables_disponibles", True))
        excluir = set(self.params.regla(regla.id_regla).get("excluir_variables") or [])
        if any(c.tipo_condicion == "CONGELADA" for c in regla.condiciones):
            excluir |= self.variables_setpoint  # limites/setpoints son constantes por diseño
        out = []
        for col in ctx.crudo.columns:
            v = self.variables.get(col)
            if v is None or not v.es_telemetria or v.sistema not in ("TODOS", ctx.sistema) or col in excluir:
                continue
            if solo_disp and not v.disponible:
                continue
            out.append(col)
        return sorted(out)

    def evaluar_pozo(
        self,
        pozo: Pozo,
        telemetria: pd.DataFrame,
        desde: datetime,
        hasta: datetime,
        id_batch: str,
        fecha_generacion: Optional[datetime] = None,
    ) -> ResultadoPozo:
        """telemetria: columnas timestamp, id_variable, valor (incluye lookback previo a 'desde')."""
        res = ResultadoPozo()
        sistema = normalizar_sistema(pozo.sistema)
        reglas = self.reglas_para(sistema)
        if not reglas:
            return res
        desde_ts, hasta_ts = pd.Timestamp(desde), pd.Timestamp(hasta)
        inicio_datos = desde_ts - pd.Timedelta(minutes=self.lookback_min())
        crudo, paso = preparar_grilla(telemetria, inicio_datos, hasta_ts, self.params.frecuencia_grilla(sistema))
        ctx = ContextoPozo(
            id_pozo=pozo.id_pozo,
            sistema=sistema,
            crudo=crudo,
            limpio=limpiar_fuera_de_escala(crudo, self.variables),
            paso_min=paso,
            variables=self.variables,
            min_puntos=int(self.params.eval("min_puntos_ventana", 2)),
        )
        fecha_gen = fecha_generacion or datetime.now()
        parado, _ = self._mascara_parado(crudo, paso, sistema)
        if parado is not None and parado.any():
            # La parada y el margen de arranque no sirven como referencia de cambios/desvíos.
            # Las reglas de límites y falta de datos siguen evaluando la grilla cruda.
            ctx.limpio = ctx.limpio.mask(parado.reindex(ctx.limpio.index, fill_value=False), np.nan)

        for regla in reglas:
            try:
                res_regla = self._evaluar_regla(regla, ctx, desde_ts, hasta_ts, id_batch, fecha_gen, parado)
                res.alertas.extend(res_regla.alertas)
                res.no_evaluables.extend(res_regla.no_evaluables)
            except Exception as exc:  # una regla rota no debe frenar el batch
                log.exception("Error evaluando %s en %s", regla.id_regla, pozo.id_pozo)
                res.no_evaluables.append(NoEvaluable(pozo.id_pozo, regla.id_regla, f"ERROR: {exc}"))
        return res

    def _mascara_parado(
        self, crudo: pd.DataFrame, paso: float, sistema: Optional[str] = None
    ) -> tuple[Optional[pd.Series], Optional[pd.Series]]:
        """(parado con margen de arranque, parado estricto). True = bomba detenida.

        Configurable en evaluacion.pozo_parado: variables + umbral (parada total),
        variable_marcha + marcha_minima (fraccion del intervalo en marcha; con promedios
        horarios detecta paradas parciales), margen_min, reglas_no_suprimidas y
        overrides por sistema.
        Sin configuracion no se suprime nada.
        """
        cfg = self.params.eval("pozo_parado", None) or {}
        sistema_cfg = (cfg.get("por_sistema") or {}).get(normalizar_sistema(sistema)) or {}
        cols = [c for c in sistema_cfg.get("variables", cfg.get("variables") or []) if c in crudo.columns]
        marcha = sistema_cfg.get("variable_marcha", cfg.get("variable_marcha"))
        hay_marcha = bool(marcha) and marcha in crudo.columns
        if not cols and not hay_marcha:
            return None, None
        umbral = float(sistema_cfg.get("umbral", cfg.get("umbral", 0.0)))
        parado = (crudo[cols] <= umbral).any(axis=1) if cols else pd.Series(False, index=crudo.index)
        if hay_marcha:
            marcha_minima = sistema_cfg.get("marcha_minima", cfg.get("marcha_minima", 1.0))
            parado |= (crudo[marcha] < float(marcha_minima)).fillna(False)
        estricto = parado.copy()
        margen_min = sistema_cfg.get("margen_min", cfg.get("margen_min", 0))
        pasos = int(round(float(margen_min) / max(paso, 1.0)))
        if pasos > 0:
            parado = parado.astype(float).rolling(pasos + 1, min_periods=1).max().astype(bool)
        return parado, estricto

    def _mascara_regimen_estable(self, ctx: ContextoPozo, id_regla: str) -> Optional[pd.Series]:
        cfg = self.params.eval("regimen_estable", None) or {}
        reglas = cfg.get("reglas")
        if reglas is not None and id_regla not in reglas:
            return None
        if id_regla in (cfg.get("reglas_excluidas") or []):
            return None

        sistema = normalizar_sistema(ctx.sistema)
        variables_por_sistema = cfg.get("variables_por_sistema") or {}
        if sistema not in variables_por_sistema:
            return None
        variables = variables_por_sistema[sistema] or []
        if isinstance(variables, str):
            variables = [variables]
        variables = [
            variable for variable in variables
            if variable in ctx.limpio.columns and ctx.limpio[variable].notna().any()
        ]
        if not variables:
            return pd.Series(False, index=ctx.limpio.index)

        ventana_min = float(cfg.get("ventana_min", 1440))
        pasos = max(1, int(round(ventana_min / max(ctx.paso_min, 1.0))))
        n = pasos + 1
        mascaras = []
        for variable in variables:
            señal = ctx.limpio[variable].astype(float)
            ventana = señal.rolling(window=n, min_periods=n)
            media = ventana.mean()
            rango = ventana.max() - ventana.min()
            variacion = rango / media.abs().where(media.abs() > 1e-9)
            estable = (ventana.count() == n) & (media > float(cfg.get("umbral_activo", 0.5)))
            mascaras.append(
                (estable & (variacion <= float(cfg.get("pct_tolerancia", 0.02)))).fillna(False)
            )
        return pd.concat(mascaras, axis=1).all(axis=1)

    def _evaluar_regla(self, regla, ctx, desde, hasta, id_batch, fecha_gen, parado=None) -> ResultadoPozo:
        res = ResultadoPozo()
        idx = ctx.limpio.index
        no_suprimir = set((self.params.eval("pozo_parado", None) or {}).get("reglas_no_suprimidas") or [])
        if parado is not None and regla.id_regla in no_suprimir:
            parado = None
        regimen_estable = self._mascara_regimen_estable(ctx, regla.id_regla)
        por_variable = regla.aplica_todas_variables and not any(
            c.tipo_condicion == "SIN_DATOS" for c in regla.condiciones
        )
        objetivos: list[Optional[str]] = self._variables_todas(ctx, regla) if por_variable else [None]
        if por_variable and not objetivos:
            res.no_evaluables.append(NoEvaluable(ctx.id_pozo, regla.id_regla, "Sin variables de telemetría"))
            return res

        opcionales = {int(x) for x in (self.params.regla(regla.id_regla).get("condiciones_opcionales") or [])}
        agrupar = por_variable and bool(self.params.regla(regla.id_regla).get("agrupar_variables", False))
        # solo_vigente: solo episodios que siguen activos en el ultimo punto evaluado
        # (p. ej. corte de comunicacion al momento de correr el proceso).
        solo_vigente = bool(self.params.regla(regla.id_regla).get("solo_vigente", False))
        en_ventana = idx[idx <= hasta]
        ultimo_punto = en_ventana[-1] if len(en_ventana) else None

        def fuera(ini, fin) -> bool:
            if fin < desde or ini > hasta:
                return True
            return solo_vigente and (ultimo_punto is None or fin < ultimo_punto)

        grupo: list[tuple[str, list, pd.Series]] = []
        for var_obj in objetivos:
            resultados = [evaluar_condicion(c, ctx, self.params, var_obj) for c in regla.condiciones]
            omitidas = [r for r in resultados if not r.evaluable and r.condicion.orden in opcionales]
            if omitidas and len(omitidas) < len(resultados):
                # Condiciones opcionales sin datos (variable no disponible): se evalua con el resto.
                resultados = [r for r in resultados if all(r is not o for o in omitidas)]
            faltantes = [r for r in resultados if not r.evaluable]
            if faltantes:
                if not por_variable:
                    motivos = "; ".join(sorted({r.motivo for r in faltantes if r.motivo}))
                    res.no_evaluables.append(NoEvaluable(ctx.id_pozo, regla.id_regla, motivos))
                continue
            mascara = combinar(resultados, idx)
            if parado is not None:
                mascara = mascara & ~parado.reindex(idx, fill_value=False)
            if regimen_estable is not None:
                mascara &= regimen_estable
            if agrupar:
                grupo.append((var_obj, resultados, mascara))
                continue
            for ini, fin in episodios(mascara):
                if fuera(ini, fin):
                    continue
                t_det = _t_deteccion(idx, ini, fin, desde)
                evidencia = [r.evidencia(t_det, self._nombre(r.id_variable)) for r in resultados]
                var_alerta = var_obj or (resultados[0].id_variable if len(resultados) == 1 else None)
                extra = ({"condiciones_omitidas": [
                    {"id_variable": r.id_variable, "motivo": r.motivo} for r in omitidas]} if omitidas else {})
                res.alertas.append(self._alerta(regla, ctx, ini, fin, t_det, evidencia, var_alerta,
                                                id_batch, fecha_gen, extra))

        if grupo:
            # Una alerta por pozo y episodio con todas las variables afectadas (p.ej. R01:
            # el SCADA retiene el ultimo valor y se "congelan" todas las senales a la vez).
            # requiere_todas_variables: solo cuando TODAS estan en condicion a la vez (AVEVA
            # guarda con banda muerta: una senal sola constante es normal).
            requiere_todas = bool(self.params.regla(regla.id_regla).get("requiere_todas_variables", False))
            if requiere_todas and (len(grupo) < 2 or len(grupo) < len(objetivos)):
                return res  # sin todas las senales evaluables no se puede confirmar el congelamiento
            mascaras = pd.concat([m for _, _, m in grupo], axis=1)
            union = mascaras.all(axis=1) if requiere_todas else mascaras.any(axis=1)
            if regimen_estable is not None:
                union &= regimen_estable
            for ini, fin in episodios(union):
                if fuera(ini, fin):
                    continue
                t_det = _t_deteccion(idx, ini, fin, desde)
                evidencia, afectadas = [], []
                for var_obj, resultados, mascara in grupo:
                    tramo = mascara[(idx >= max(ini, desde)) & (idx <= fin)]
                    if not tramo.any():
                        continue
                    t_var = tramo.index[tramo.values][0]
                    afectadas.append(var_obj)
                    evidencia += [r.evidencia(t_var, self._nombre(r.id_variable)) for r in resultados]
                extra = {"variables_afectadas": afectadas,
                         "todas_las_variables": len(afectadas) == len(grupo)}
                res.alertas.append(self._alerta(regla, ctx, ini, fin, t_det, evidencia, "TODAS",
                                                id_batch, fecha_gen, extra))
        return res

    def _alerta(self, regla, ctx, ini, fin, t_det, evidencia, var_alerta, id_batch, fecha_gen, extra) -> AlertaGenerada:
        return AlertaGenerada(
            id_alerta=_id_alerta(ctx.id_pozo, regla.id_regla, var_alerta or "", ini.isoformat()),
            id_regla=regla.id_regla,
            id_version_regla=self.versiones[regla.id_regla],
            id_ejecucion_batch=id_batch,
            id_pozo=ctx.id_pozo,
            severidad=regla.severidad,
            condiciones_disparadas=_limpiar_json({
                "regla": regla.nombre,
                "sistema": ctx.sistema,
                "instante_deteccion": t_det.isoformat(),
                "paso_grilla_min": ctx.paso_min,
                "condiciones": evidencia,
                **extra,
            }),
            fecha_generacion=fecha_gen,
            fecha_inicio_evento=ini.to_pydatetime(),
            fecha_fin_evento=fin.to_pydatetime(),
            id_variable=var_alerta,
        )

    def _nombre(self, id_variable: str) -> str:
        v = self.variables.get(id_variable)
        return v.nombre_variable if v else id_variable
