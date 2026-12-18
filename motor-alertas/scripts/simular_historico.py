"""Simula el batch programado sobre un periodo historico y arma un informe de validacion.

Lee la telemetria de cada lote de pozos una sola vez y evalua en memoria cada corrida
(cada --cada-horas) con la misma logica de wellix.batch: ventana (h - cada, h], lookback
del motor, exclusion de estados, pozos sin datos omitidos, reglas solo_vigente.
Las detecciones consecutivas del mismo pozo/regla/variable se consolidan en un episodio.

    python scripts/simular_historico.py --dias 60 --cada-horas 6 --salida informes/hist.xlsx
    python scripts/simular_historico.py --hasta 2026-02-11T08:00 --sistema BES ...
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd

from wellix.batch import (
    _tiene_valores,
    aplicar_mapeo,
    cargar_catalogo,
    cargar_mapeo_variables,
    filtrar_telemetria_sistema,
)
from wellix.config import ParametrosReglas, Settings
from wellix.data import crear_repositorio
from wellix.engine.motor import MotorReglas
from wellix.models import normalizar_sistema

log = logging.getLogger("simulacion")


def simular(args) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    s = Settings.desde_env()
    repo = crear_repositorio(s)
    params = ParametrosReglas.cargar(s.ruta_parametros)
    variables, reglas = cargar_catalogo(s, repo)
    motor = MotorReglas(variables, reglas, params)
    mapeo = cargar_mapeo_variables()

    hasta = pd.Timestamp(args.hasta) if args.hasta else pd.Timestamp(datetime.now()).floor("h")
    inicio = hasta - pd.Timedelta(days=args.dias)
    paso = pd.Timedelta(hours=args.cada_horas)
    corridas = list(pd.date_range(inicio + paso, hasta, freq=paso))
    lookback = pd.Timedelta(minutes=motor.lookback_min())

    pozos = repo.obtener_pozos()
    excl = {str(e).strip().lower() for e in (params.eval("excluir_estados_pozo", []) or [])}
    pozos = [p for p in pozos if str((p.atributos or {}).get("estado") or "").strip().lower() not in excl]
    if args.sistema:
        pozos = [p for p in pozos if normalizar_sistema(p.sistema) == normalizar_sistema(args.sistema)]
    if args.pozos:
        pozos = [p for p in pozos if p.id_pozo in set(args.pozos.split(","))]
    pozos = [p for p in pozos if motor.reglas_para(p.sistema)]
    omitir = bool(params.eval("omitir_pozos_sin_datos", True))
    log.info("%d pozos, %d corridas (%s -> %s), lookback %s", len(pozos), len(corridas), inicio, hasta, lookback)

    filas, cobertura = [], []
    t0 = time.time()
    for i in range(0, len(pozos), args.lote):
        lote = pozos[i:i + args.lote]
        tel = None
        for intento in range(3):
            try:
                tel = repo.leer_telemetria([p.id_pozo for p in lote], inicio - lookback, hasta)
                break
            except Exception:
                log.exception("Lectura lote %d (intento %d)", i, intento + 1)
                time.sleep(20)
        if tel is None:
            continue
        grupos = dict(tuple(tel.groupby("id_pozo"))) if not tel.empty else {}

        def evaluar(pozo):
            out, evaluadas = [], 0
            tp_all = grupos.get(pozo.id_pozo)
            if tp_all is None or tp_all.empty:
                return out, evaluadas
            tp_all = aplicar_mapeo(tp_all, pozo.sistema, mapeo)
            tp_all = filtrar_telemetria_sistema(tp_all, pozo.sistema, variables)
            ts = pd.to_datetime(tp_all["timestamp"])
            for h in corridas:
                desde = h - paso
                tp = tp_all[(ts > desde - lookback) & (ts <= h)]
                if tp.empty or (omitir and not _tiene_valores(tp, pozo.sistema, variables)):
                    continue
                evaluadas += 1
                r = motor.evaluar_pozo(pozo, tp, desde.to_pydatetime(), h.to_pydatetime(),
                                       f"SIM-{h:%Y%m%d%H}", h.to_pydatetime())
                for a in r.alertas:
                    out.append({
                        "id_pozo": a.id_pozo, "id_regla": a.id_regla, "id_variable": a.id_variable or "",
                        "severidad": a.severidad, "corrida": h, "inicio": pd.Timestamp(a.fecha_inicio_evento),
                        "fin": pd.Timestamp(a.fecha_fin_evento), "evidencia": a.condiciones_disparadas,
                    })
            return out, evaluadas

        with ThreadPoolExecutor(max_workers=args.hilos) as ex:
            for pozo, (out, n) in zip(lote, ex.map(evaluar, lote)):
                filas.extend(out)
                cobertura.append({"id_pozo": pozo.id_pozo, "sistema": pozo.sistema, "corridas_con_datos": n})
        log.info("Lote %d-%d listo (%d detecciones acumuladas, %.0f s)", i, i + len(lote), len(filas), time.time() - t0)

    det = pd.DataFrame(filas)
    info = {"inicio": inicio, "hasta": hasta, "corridas": len(corridas), "cada_horas": args.cada_horas,
            "pozos": pozos, "cobertura": pd.DataFrame(cobertura), "motor": motor, "variables": variables}
    return det, consolidar(det, paso), info


def consolidar(det: pd.DataFrame, paso: pd.Timedelta) -> pd.DataFrame:
    """Une detecciones del mismo pozo/regla/variable que se solapan o son contiguas."""
    if det.empty:
        return det
    eps = []
    for _, g in det.sort_values("inicio").groupby(["id_pozo", "id_regla", "id_variable"], sort=False):
        actual = None
        for f in g.to_dict("records"):
            if actual and f["inicio"] <= actual["fin"] + paso:
                actual["fin"] = max(actual["fin"], f["fin"])
                actual["primera_corrida"] = min(actual["primera_corrida"], f["corrida"])
                actual["detecciones"] += 1
                continue
            if actual:
                eps.append(actual)
            actual = dict(f, primera_corrida=f["corrida"], detecciones=1)
        eps.append(actual)
    return pd.DataFrame(eps)


def _fmt(v):
    if isinstance(v, float):
        return round(v, 2) if abs(v) >= 1 else round(v, 4)
    return v


def _resumen_evidencia(ev: dict, nombres: dict) -> tuple[str, str]:
    partes, diag = [], ""
    afectadas = ev.get("variables_afectadas")
    if afectadas:
        partes.append("Variables: " + ", ".join(f"{v} {nombres.get(v, '')}".strip() for v in afectadas))
    for c in ev.get("condiciones", []) or []:
        if not isinstance(c, dict):
            continue
        diag = diag or c.get("diagnostico", "")
        vals = {k: _fmt(v) for k, v in c.items()
                if k not in ("diagnostico", "id_variable", "nombre_variable", "orden") and not isinstance(v, (dict, list))}
        nom = c.get("nombre_variable") or nombres.get(c.get("id_variable", ""), c.get("id_variable", ""))
        partes.append(f"{nom}: {json.dumps(vals, ensure_ascii=False, default=str)}")
    return " | ".join(partes)[:1500], diag


def informe(eps: pd.DataFrame, info: dict, salida: Path) -> pd.DataFrame:
    motor, variables = info["motor"], info["variables"]
    reglas = {r.id_regla: r for r in motor.reglas}
    nombres = {k: v.nombre_variable for k, v in variables.items()}
    pozos = {p.id_pozo: p for p in info["pozos"]}
    salida.parent.mkdir(parents=True, exist_ok=True)

    det = []
    for e in (eps.to_dict("records") if not eps.empty else []):
        p, r = pozos.get(e["id_pozo"]), reglas.get(e["id_regla"])
        a = (p.atributos if p else {}) or {}
        evid, diag = _resumen_evidencia(e["evidencia"] or {}, nombres)
        var = e["id_variable"]
        if not var:
            conds = [c for c in (e["evidencia"] or {}).get("condiciones", []) if isinstance(c, dict)]
            var = ", ".join(dict.fromkeys(str(c.get("variable") or c.get("id_variable") or "") for c in conds))
        det.append({
            "Pozo": e["id_pozo"], "Sistema": p.sistema if p else "",
            "Yacimiento": a.get("yacimiento") or a.get("area") or "", "Batería": a.get("bateria") or "",
            "Regla": e["id_regla"], "Nombre regla": r.nombre if r else "", "Categoría": r.categoria if r else "",
            "Severidad": e["severidad"], "Variable": var,
            "Nombre variable": "Todas" if var == "TODAS" else nombres.get(var, var),
            "Inicio evento": e["inicio"], "Fin evento": e["fin"],
            "Duración (h)": round((e["fin"] - e["inicio"]).total_seconds() / 3600, 1),
            "Detectado en corrida": e["primera_corrida"], "Corridas que lo detectaron": e["detecciones"],
            "Diagnóstico": diag, "Evidencia": evid,
            "Acción recomendada": r.accion_recomendada if r else "",
            "¿Evento real? (Sí/No/Dudoso)": "", "Evento real / OT asociada": "", "Comentario operación": "",
        })
    detalle = pd.DataFrame(det)
    if not detalle.empty:
        detalle = detalle.sort_values(["Inicio evento", "Pozo", "Regla"]).reset_index(drop=True)
        detalle.insert(0, "N°", range(1, len(detalle) + 1))

    def _orden(rid):
        return int(rid[1:]) if rid[1:].isdigit() else 0

    filas_regla = []
    for rid, r in sorted(reglas.items(), key=lambda kv: _orden(kv[0])):
        sel = detalle[detalle["Regla"] == rid] if not detalle.empty else detalle
        filas_regla.append({
            "Regla": rid, "Nombre": r.nombre, "Sistema": r.sistema, "Categoría": r.categoria,
            "Episodios": len(sel), "Pozos afectados": sel["Pozo"].nunique() if len(sel) else 0,
            "Duración mediana (h)": float(sel["Duración (h)"].median()) if len(sel) else None,
            "Condición (Excel)": r.condicion_texto,
            "Episodios reales": "", "Falsos positivos": "", "% precisión": "", "Ajuste propuesto": "",
        })
    por_regla = pd.DataFrame(filas_regla)

    if detalle.empty:
        por_pozo = semana = pd.DataFrame()
    else:
        por_pozo = detalle.pivot_table(index=["Pozo", "Sistema"], columns="Regla", values="N°",
                                       aggfunc="count", fill_value=0)
        por_pozo["Total"] = por_pozo.sum(axis=1)
        por_pozo = por_pozo.sort_values("Total", ascending=False).reset_index()
        semana = (detalle.assign(Semana=detalle["Inicio evento"].dt.to_period("W").dt.start_time)
                  .pivot_table(index="Semana", columns="Regla", values="N°", aggfunc="count", fill_value=0))
        semana["Total"] = semana.sum(axis=1)
        semana = semana.reset_index()

    cob = info["cobertura"]
    sin_datos = int((cob["corridas_con_datos"] == 0).sum()) if not cob.empty else 0
    portada = pd.DataFrame([
        ("Periodo evaluado", f"{info['inicio']:%d/%m/%Y %H:%M} – {info['hasta']:%d/%m/%Y %H:%M}"),
        ("Frecuencia simulada del proceso", f"cada {info['cada_horas']} h ({info['corridas']} corridas)"),
        ("Pozos en el proyecto", len(info["pozos"])),
        ("Pozos sin datos en todo el periodo (no evaluados)", sin_datos),
        ("Episodios de alerta", len(detalle)),
        ("Pozos con al menos una alerta", detalle["Pozo"].nunique() if not detalle.empty else 0),
        ("Generado", f"{datetime.now():%d/%m/%Y %H:%M}"),
        ("", ""),
        ("Cómo validar", "En 'Detalle' completar '¿Evento real?' (Sí/No/Dudoso), la OT o evento real asociado y "
                          "un comentario. En 'Por regla' resumir reales / falsos positivos y el ajuste propuesto."),
        ("Episodio", "Detecciones consecutivas del mismo pozo/regla/variable unidas en un evento. "
                     "'Detectado en corrida' = cuándo hubiera saltado la alerta."),
        ("Cortes de comunicación (R03) y congelamiento (R01)",
         "Solo se informan si siguen vigentes en una corrida: cortes más cortos que el intervalo entre corridas no aparecen."),
        ("Fin de evento en cortes (R03)", "Un corte se sigue informando mientras quede algún dato en la ventana de "
                                          "lectura (~2 días); si el pozo sigue sin datos luego deja de evaluarse, por lo que "
                                          "'Fin evento' puede ser anterior a la recuperación real."),
        ("Pozos sin datos", "Pozos sin ningún valor válido en la ventana de una corrida no se evalúan (ver 'Cobertura datos')."),
    ], columns=["Concepto", "Valor"])

    with pd.ExcelWriter(salida, engine="openpyxl") as xw:
        portada.to_excel(xw, sheet_name="Resumen", index=False)
        por_regla.to_excel(xw, sheet_name="Por regla", index=False)
        detalle.to_excel(xw, sheet_name="Detalle", index=False)
        por_pozo.to_excel(xw, sheet_name="Por pozo", index=False)
        semana.to_excel(xw, sheet_name="Por semana", index=False)
        (cob.sort_values("corridas_con_datos") if not cob.empty else cob).to_excel(
            xw, sheet_name="Cobertura datos", index=False)
        _formatear(xw)
    return detalle


_VALIDACION = ("Evento real / OT asociada", "Comentario operación", "Episodios reales",
               "Falsos positivos", "% precisión", "Ajuste propuesto")


def _formatear(xw) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    for ws in xw.book.worksheets:
        ws.freeze_panes = "A2"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in ws.columns:
            largo = max((len(str(c.value)) if c.value is not None else 0) for c in col[:300])
            ws.column_dimensions[col[0].column_letter].width = min(max(10, largo + 2), 60)
            if any(isinstance(c.value, datetime) for c in col[1:5]):
                for c in col[1:]:
                    c.number_format = "dd/mm/yyyy hh:mm"
        if ws.max_row > 1:
            ws.auto_filter.ref = ws.dimensions
        for c in ws[1]:
            v = str(c.value or "")
            if v.startswith("¿") or v in _VALIDACION:
                c.fill = PatternFill("solid", fgColor="BF8F00")
                ws.column_dimensions[c.column_letter].width = 24
                for celda in ws[c.column_letter][1:]:
                    celda.fill = PatternFill("solid", fgColor="FFF2CC")
                if v.startswith("¿") and ws.max_row > 1:
                    dv = DataValidation(type="list", formula1='"Sí,No,Dudoso"', allow_blank=True)
                    ws.add_data_validation(dv)
                    dv.add(f"{c.column_letter}2:{c.column_letter}{ws.max_row}")
    ws = xw.book["Resumen"]
    ws.column_dimensions["A"].width = 50
    ws.column_dimensions["B"].width = 110
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int, default=60)
    ap.add_argument("--cada-horas", type=int, default=6)
    ap.add_argument("--hasta", help="fin del periodo (default: hora actual)")
    ap.add_argument("--sistema")
    ap.add_argument("--pozos", help="lista separada por comas")
    ap.add_argument("--lote", type=int, default=25)
    ap.add_argument("--hilos", type=int, default=4)
    ap.add_argument("--salida", default="informes/simulacion.xlsx")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    for n in ("databricks", "urllib3", "azure", "wellix"):
        logging.getLogger(n).setLevel(logging.WARNING)
    det, eps, info = simular(args)
    salida = Path(args.salida)
    if not det.empty:
        det.drop(columns=["evidencia"]).to_csv(salida.with_suffix(".detecciones.csv"), index=False)
        eps.to_pickle(salida.with_suffix(".episodios.pkl"))
    informe(eps, info, salida)
    log.info("Informe: %s (%d episodios)", salida, len(eps))


if __name__ == "__main__":
    main()
