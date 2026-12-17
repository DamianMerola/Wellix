"""CLI de Wellix.

    python -m wellix init-db
    python -m wellix cargar-catalogo
    python -m wellix validar-catalogo
    python -m wellix ejecutar-batch --desde 2026-09-22 --hasta 2026-09-23
    python -m wellix servir --puerto 8000
    python -m wellix demo-datos
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta

from .batch import cargar_catalogo, ejecutar_batch
from .catalogo import cargar_catalogo_excel
from .config import ParametrosReglas, Settings
from .data import crear_repositorio
from .engine.condiciones import resolver_parametros


def _fecha(txt: str) -> datetime:
    return datetime.fromisoformat(txt)


def cmd_validar(settings: Settings) -> int:
    variables, reglas = cargar_catalogo_excel(settings.ruta_excel)
    params = ParametrosReglas.cargar(settings.ruta_parametros)
    print(f"Variables: {len(variables)} | Reglas: {len(reglas)}")
    for r in reglas.values():
        print(f"\n{r.id_regla} [{r.sistema}] {r.nombre}  estado={r.estado} severidad={r.severidad}")
        for c in r.condiciones:
            p = resolver_parametros(c, params)
            avisos = []
            for vid in filter(None, {c.id_variable, c.id_variable_setpoint}):
                if vid == "TODAS":
                    continue
                v = variables.get(vid)
                if v is None:
                    avisos.append(f"{vid} no existe en catálogo")
                elif not v.disponible:
                    avisos.append(f"{vid} ({v.nombre_variable}) NO disponible")
            excel_x = c.tipo_condicion in ("TASA_CAMBIO", "FLUCTUACION", "DESVIACION") and c.pct_cambio is None
            excel_x |= c.tipo_condicion == "ESTABILIDAD" and c.pct_tolerancia is None
            origen = "YAML/default" if excel_x else "Excel"
            print(f"  {c.orden}. {c.id_variable:6} {c.tipo_condicion:12} {p.direccion:13} "
                  f"vent={p.ventana_min:g}min({p.tipo_ventana}) pct_cambio={p.pct_cambio:g} "
                  f"tol={p.pct_tolerancia:g} sp={p.pct_setpoint:g} [{origen}] {c.operador_logico or ''}"
                  + (f"  ⚠ {'; '.join(avisos)}" if avisos else ""))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="wellix", description="Motor de reglas Wellix")
    ap.add_argument("-v", "--verbose", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db", help="Crea las tablas Delta en Databricks (o carpeta local)")
    sub.add_parser("cargar-catalogo", help="Importa el Excel de reglas a la base")
    sub.add_parser("validar-catalogo", help="Muestra reglas, parametros efectivos y faltantes")
    b = sub.add_parser("ejecutar-batch", help="Evalua las reglas sobre una ventana de datos")
    b.add_argument("--desde", type=_fecha, help="Inicio ventana (ISO). Default: hasta - 24h")
    b.add_argument("--hasta", type=_fecha, help="Fin ventana (ISO). Default: ahora")
    b.add_argument("--pozos", nargs="*", help="Limitar a estos id_pozo")
    b.add_argument("--usuario", default="cli")
    sub.add_parser("enviar-resumen-alertas", help="Envía el resumen diario de alertas")
    s = sub.add_parser("servir", help="Levanta la API + web")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--puerto", type=int, default=8000)
    d = sub.add_parser("demo-datos", help="Genera datos sinteticos en la carpeta local")
    d.add_argument("--horas", type=int, default=48)
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not args.verbose:
        for ruido in ("databricks", "urllib3", "py4j"):
            logging.getLogger(ruido).setLevel(logging.WARNING)
        # avisos de CloudFetch lento: el resultado es correcto, solo es ruido
        logging.getLogger("databricks.sql.cloudfetch").setLevel(logging.ERROR)
    settings = Settings.desde_env()

    if args.cmd == "validar-catalogo":
        return cmd_validar(settings)
    if args.cmd == "demo-datos":
        from .demo import generar
        generar(settings.carpeta_local, horas=args.horas)
        print(f"Datos demo generados en {settings.carpeta_local}")
        return 0
    if args.cmd == "servir":
        import uvicorn
        uvicorn.run("wellix.api.main:app", host=args.host, port=args.puerto)
        return 0

    repo = crear_repositorio(settings)
    if args.cmd == "init-db":
        repo.inicializar()
        print("Estructuras creadas.")
        return 0
    if args.cmd == "cargar-catalogo":
        repo.inicializar()
        variables, reglas = cargar_catalogo_excel(settings.ruta_excel)
        repo.guardar_catalogo(variables, reglas)
        print(f"Catálogo cargado: {len(variables)} variables, {len(reglas)} reglas.")
        return 0
    if args.cmd == "enviar-resumen-alertas":
        from .notificaciones import enviar_resumen_diario

        resultado = enviar_resumen_diario(settings, repo)
        print(
            f"Resumen enviado: {resultado['alertas']} alertas agrupadas por zona, "
            f"en {resultado['pozos']} pozos y {resultado['zonas']} zonas."
        )
        return 0
    if args.cmd == "ejecutar-batch":
        hasta = args.hasta or settings.hasta_por_defecto()
        desde = args.desde or hasta - timedelta(hours=24)
        batch = ejecutar_batch(settings, repo, desde, hasta, args.usuario, args.pozos)
        print(json.dumps({
            "id": batch.id_ejecucion_batch, "estado": batch.estado, "pozos": batch.total_pozos,
            "reglas": batch.total_reglas, "alertas_nuevas": batch.alertas_generadas,
            "log": batch.log_errores,
        }, ensure_ascii=False, indent=1))
        return 0 if batch.estado != "FALLIDA" else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
