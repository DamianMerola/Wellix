"""Conversion entre entidades y filas planas (tablas)."""
from __future__ import annotations

import json
from dataclasses import asdict, fields
from datetime import datetime
from typing import Any

from ..models import AccionRegla, AlertaGenerada, CondicionRegla, EjecucionBatch, Regla, Variable


def variable_a_fila(v: Variable) -> dict[str, Any]:
    d = asdict(v)
    d["disponibilidad"] = json.dumps(d["disponibilidad"])
    return d


def fila_a_variable(f: dict[str, Any]) -> Variable:
    f = dict(f)
    disp = f.get("disponibilidad")
    f["disponibilidad"] = json.loads(disp) if isinstance(disp, str) and disp else (disp or {})
    f["disponible"] = bool(f.get("disponible"))
    nombres = {x.name for x in fields(Variable)}
    return Variable(**{k: v for k, v in f.items() if k in nombres})


def regla_a_filas(r: Regla) -> tuple[dict, list[dict], list[dict]]:
    base = {k: v for k, v in asdict(r).items() if k not in ("condiciones", "acciones")}
    base["id_version_regla"] = r.version_hash()
    return base, [asdict(c) for c in r.condiciones], [asdict(a) for a in r.acciones]


def filas_a_reglas(reglas: list[dict], conds: list[dict], acciones: list[dict]) -> dict[str, Regla]:
    nr = {x.name for x in fields(Regla)} - {"condiciones", "acciones"}
    nc = {x.name for x in fields(CondicionRegla)}
    na = {x.name for x in fields(AccionRegla)}
    out = {f["id_regla"]: Regla(**{k: v for k, v in f.items() if k in nr}) for f in reglas}
    for f in conds:
        if f["id_regla"] in out:
            c = CondicionRegla(**{k: v for k, v in f.items() if k in nc})
            c.id_cond, c.orden = int(c.id_cond), int(c.orden)
            out[f["id_regla"]].condiciones.append(c)
    for f in acciones:
        if f["id_regla"] in out:
            out[f["id_regla"]].acciones.append(AccionRegla(**{k: v for k, v in f.items() if k in na}))
    for r in out.values():
        r.condiciones.sort(key=lambda c: c.orden)
    return out


def alerta_a_fila(a: AlertaGenerada) -> dict[str, Any]:
    d = asdict(a)
    d["condiciones_disparadas"] = json.dumps(a.condiciones_disparadas, ensure_ascii=False, default=str)
    return d


def batch_a_fila(b: EjecucionBatch) -> dict[str, Any]:
    return asdict(b)


def serializar(obj: Any) -> Any:
    """Prepara filas para JSON (fechas ISO, JSON embebido decodificado)."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "condiciones_disparadas" and isinstance(v, str):
                try:
                    v = json.loads(v)
                except ValueError:
                    pass
            out[k] = serializar(v)
        return out
    if isinstance(obj, list):
        return [serializar(x) for x in obj]
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj
