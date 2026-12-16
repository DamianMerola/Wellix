"""Carga del catalogo de reglas desde el Excel Modelo_Datos_Motor_Reglas.xlsx."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional

import openpyxl

from .models import AccionRegla, CondicionRegla, Regla, Variable, normalizar_sistema


def _norm(h: Any) -> str:
    return re.sub(r"\s+", "_", str(h or "").strip().lower())


def _filas(ws) -> list[dict[str, Any]]:
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    cab = [_norm(h) for h in rows[0]]
    out = []
    for r in rows[1:]:
        if not any(c not in (None, "") for c in r):
            continue
        out.append({cab[i]: (v.strip() if isinstance(v, str) else v) for i, v in enumerate(r) if i < len(cab)})
    return out


def parse_numero(v: Any, porcentaje: bool = False) -> Optional[float]:
    """Convierte celdas como 0.2, '[X]', ' +/-2 %', '20%' a float (o None si no definido)."""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", ".")
    m = re.search(r"-?\d+(\.\d+)?", s)
    if not m:
        return None
    n = abs(float(m.group())) if "+/-" in s else float(m.group())
    if "%" in s or (porcentaje and n > 1):
        n = n / 100.0
    return n


def parse_ventana(v: Any) -> Optional[float]:
    """'>= 30 min' -> 30, '<= 10 min' -> 10, '24 hs' -> 1440, 'Instantanea' -> 0."""
    if v is None or v == "":
        return None
    s = str(v).lower()
    if "instant" in s:
        return 0.0
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(min|h|hs|hora|horas|d|dia|dias|día|días)?", s)
    if not m:
        return None
    n = float(m.group(1).replace(",", "."))
    unidad = m.group(2) or "min"
    if unidad.startswith("h"):
        return n * 60
    if unidad.startswith("d"):
        return n * 1440
    return n


def _si(v: Any) -> bool:
    return str(v or "").strip().upper() in ("SI", "SÍ", "S", "TRUE", "1", "YES")


def cargar_variables(wb) -> dict[str, Variable]:
    variables = {}
    for f in _filas(wb["Variable"]):
        vid = f.get("id_variable")
        if not vid:
            continue
        disp = {"DA": _si(f.get("da_disponible")), "PDC": _si(f.get("pdc_disponible"))}
        variables[vid] = Variable(
            id_variable=vid,
            sistema=normalizar_sistema(f.get("sistema")),
            nombre_variable=f.get("nombre_variable") or vid,
            unidad=f.get("unidad"),
            prioridad=int(f["prioridad"]) if isinstance(f.get("prioridad"), (int, float)) else None,
            valor_maximo=parse_numero(f.get("valor_maximo")),
            valor_minimo=parse_numero(f.get("valor_minimo")),
            tipo_dato=f.get("tipo_dato"),
            fuente=f.get("fuente"),
            disponible=any(disp.values()),
            frecuencia=f.get("da_frecuencia") or f.get("pdc_frecuencia"),
            agrupacion=f.get("da_agrupacion") or f.get("pdc_agrupacion"),
            detalle=f.get("diadema_detalle") or f.get("pampa_detalle"),
            disponibilidad=disp,
        )
    return variables


def cargar_reglas(wb) -> dict[str, Regla]:
    reglas: dict[str, Regla] = {}
    for f in _filas(wb["Regla"]):
        rid = f.get("id_regla")
        if not rid:
            continue  # filas sin id (ideas sin formalizar)
        reglas[rid] = Regla(
            id_regla=rid,
            codigo_regla=f.get("codigo_regla") or rid,
            nombre=f.get("nombre") or "",
            descripcion=f.get("descripcion") or "",
            sistema=normalizar_sistema(f.get("sistema")),
            categoria=f.get("categoria") or "",
            tipo_regla=f.get("tipo_regla") or "",
            condicion_texto=f.get("condicion_texto") or "",
            ventana_texto=f.get("ventana_temporal"),
            accion_recomendada=f.get("accion_recomendada") or "",
            estado=(f.get("estado") or "BORRADOR").upper(),
        )
    for f in _filas(wb["CondicionRegla"]):
        rid = f.get("id_regla")
        if rid not in reglas:
            continue
        reglas[rid].condiciones.append(
            CondicionRegla(
                id_cond=int(f["id_cond"]),
                id_regla=rid,
                orden=int(f.get("orden") or 1),
                id_variable=str(f.get("id_variable") or "TODAS"),
                nombre_variable=f.get("nombre_variable") or "",
                tipo_condicion=(f.get("tipo_condicion") or "").upper(),
                direccion=(f.get("direccion") or "CUALQUIERA").upper(),
                operador=f.get("operador"),
                ventana_min=parse_ventana(f.get("ventana_temporal")),
                tipo_ventana=(f.get("tipo_ventana") or "SOSTENIDA").upper(),
                operador_logico=(f.get("operador_logico") or None),
                valor_umbral=parse_numero(f.get("valor_umbral")),
                pct_cambio=parse_numero(f.get("pct_cambio"), porcentaje=True),
                pct_setpoint=parse_numero(f.get("pct_setpoint"), porcentaje=True),
                pct_tolerancia=parse_numero(f.get("pct_tolerancia"), porcentaje=True),
                id_variable_setpoint=f.get("id_variable_setpoint") or None,
                ventana_texto=f.get("ventana_temporal"),
            )
        )
    if "AccionRegla" in wb.sheetnames:
        for f in _filas(wb["AccionRegla"]):
            rid = f.get("id_regla")
            if rid in reglas:
                reglas[rid].acciones.append(
                    AccionRegla(
                        id_accion=f.get("id_accion"),
                        id_regla=rid,
                        tipo_accion=(f.get("tipo_accion") or "ALERTA").upper(),
                        severidad=(f.get("severidad") or "MEDIA").upper(),
                        canal_notificacion=f.get("canal_notificacion"),
                        destinatario=f.get("destinatario"),
                    )
                )
    for r in reglas.values():
        r.condiciones.sort(key=lambda c: c.orden)
    return reglas


def cargar_catalogo_excel(ruta: Path) -> tuple[dict[str, Variable], dict[str, Regla]]:
    wb = openpyxl.load_workbook(ruta, data_only=True, read_only=True)
    try:
        return cargar_variables(wb), cargar_reglas(wb)
    finally:
        wb.close()
