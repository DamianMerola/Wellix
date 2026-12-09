"""Cruce de alertas simuladas contra pullings reales (solapa 'Pullings realizados').

Para cada pulling PCP de un pozo con telemetría dentro del período simulado, busca
episodios de alerta en los N días previos a la falla y mide, por regla:
  - sensibilidad: % de fallas con al menos una alerta previa,
  - precisión: % de episodios seguidos por una falla dentro de N días,
  - tasa base: % de ventanas de N días con alerta en pozos sin falla (control),
  - lift: sensibilidad / tasa base.

Uso:
  python scripts/cruce_pullings.py --pullings planilla.xlsm \
      --simulacion informes/simulacion_pcp_150d.xlsx --ventana-dias 30
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simular_historico import consolidar  # noqa: E402

TIPOS_FALLA = {"sp", "m"}
LOOKBACK = pd.Timedelta(days=2, hours=1)


def norm(pozo) -> str:
    p = str(pozo).strip().upper().replace(" ", "")
    m = re.match(r"^([A-Z]+)-?0*(\d+)$", p)
    return f"{m.group(1)}-{int(m.group(2))}" if m else p


def _col(df: pd.DataFrame, prefijo: str) -> str:
    for c in df.columns:
        if str(c).lower().startswith(prefijo.lower()):
            return c
    raise KeyError(prefijo)


def cargar_pullings(ruta: str) -> pd.DataFrame:
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    filas = list(wb["Pullings realizados"].iter_rows(values_only=True))
    cols = [str(c).strip() if c else f"c{i}" for i, c in enumerate(filas[0])]
    df = pd.DataFrame(filas[1:], columns=cols)
    df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")
    df = df[df["Fecha"].notna() & df["Pozo"].notna()].copy()
    out = pd.DataFrame({
        "Fecha pulling": df["Fecha"],
        "Pozo planilla": df["Pozo"].astype(str).str.strip(),
        "Sistema": df["Sistem"].astype(str).str.strip().str.lower(),
        "Tipo": df["Tipo"].astype(str).str.strip().str.lower(),
        "Imput": df["Imput"].astype(str).str.strip().str.lower(),
        "Diagnóstico": df[_col(df, "Diagnostico")],
        "Causa raíz": df[_col(df, "Causa Ra")].fillna("(sin dato)").astype(str).str.strip(),
        "Segundo nivel": df[_col(df, "Segundo nivel")],
        "Mecanismo": df.get("c27"),
        "Fecha entrada en espera": pd.to_datetime(df[_col(df, "Fecha entrada en espera")], errors="coerce"),
    })
    esp = out["Fecha entrada en espera"]
    valida = esp.notna() & (esp <= out["Fecha pulling"]) & (esp >= out["Fecha pulling"] - pd.Timedelta(days=120))
    out["Fecha falla"] = esp.where(valida, out["Fecha pulling"])
    out["Es falla"] = out["Tipo"].isin(TIPOS_FALLA)
    return out.reset_index(drop=True)


def mapear_pozos(pull: pd.DataFrame, pozos_tel: set[str]) -> pd.Series:
    idx = {}
    for p in pozos_tel:
        n = norm(p)
        idx.setdefault(n, p)
        if n.startswith("KM"):
            idx.setdefault(n[2:], p)
    return pull["Pozo planilla"].map(lambda p: idx.get(norm(p)) or idx.get("KM" + norm(p)))


def cruzar(pull, eps, ini, fin, ventana, pozos_con_datos):
    v = pd.Timedelta(days=ventana)
    pull = pull.copy()
    pull["id_pozo"] = mapear_pozos(pull, pozos_con_datos)
    pull["Telemetría"] = pull["id_pozo"].notna()
    en_periodo = (pull["Fecha falla"] >= ini + pd.Timedelta(days=7)) & (pull["Fecha falla"] <= fin)
    pull = pull[en_periodo & (pull["Sistema"] == "pcp")].copy()
    pull["Ventana completa"] = pull["Fecha falla"] - v >= ini

    reglas = sorted(eps["id_regla"].unique())
    filas, previos = [], []
    for i, f in pull.iterrows():
        r = f.to_dict()
        if not f["Telemetría"]:
            r["Evaluada"] = "No: pozo sin telemetría AVEVA"
            filas.append(r)
            continue
        F = f["Fecha falla"]
        e = eps[(eps["id_pozo"] == f["id_pozo"]) & (eps["inicio"] < F) & (eps["fin"] >= F - v)]
        r["Evaluada"] = "Sí"
        r["Alertas previas"] = len(e)
        r["Reglas"] = ", ".join(sorted(e["id_regla"].unique()))
        r["Anticipación máx (días)"] = round((F - e["inicio"].min()).total_seconds() / 86400, 1) if len(e) else None
        r["Última alerta antes (días)"] = round((F - e["fin"].clip(upper=F).max()).total_seconds() / 86400, 1) if len(e) else None
        for rg in reglas:
            r[rg] = int((e["id_regla"] == rg).sum())
        filas.append(r)
        if len(e):
            previos.append(e.assign(falla_idx=i, **{"Fecha falla": F}))
    fallas = pd.DataFrame(filas)
    previos = pd.concat(previos) if previos else eps.iloc[0:0]
    return fallas, previos, reglas


def tasa_base(eps, pozos_control, ini, fin, ventana, regla=None):
    v = pd.Timedelta(days=ventana)
    cortes = pd.date_range(ini + v, fin, freq="7D")
    if not len(cortes) or not pozos_control:
        return None
    e = eps[eps["id_pozo"].isin(pozos_control)]
    if regla:
        e = e[e["id_regla"] == regla]
    hits = 0
    for p, g in e.groupby("id_pozo"):
        for c in cortes:
            hits += bool(((g["inicio"] < c) & (g["fin"] >= c - v)).any())
    return hits / (len(pozos_control) * len(cortes))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pullings", required=True)
    ap.add_argument("--simulacion", required=True, help="xlsx de simular_historico.py (usa .detecciones.csv)")
    ap.add_argument("--ventana-dias", type=int, default=30)
    ap.add_argument("--cada-horas", type=int, default=6)
    ap.add_argument("--salida", default="informes/cruce_alertas_pullings.xlsx")
    a = ap.parse_args()

    sim = Path(a.simulacion)
    det = pd.read_csv(sim.with_suffix(".detecciones.csv"), parse_dates=["corrida", "inicio", "fin"])
    det["id_variable"] = det["id_variable"].fillna("")
    eps = consolidar(det, pd.Timedelta(hours=a.cada_horas))
    cob = pd.read_excel(sim, sheet_name="Cobertura datos")
    con_datos = set(cob.loc[cob["corridas_con_datos"] > 0, "id_pozo"])
    ini = det["corrida"].min() - LOOKBACK
    fin = det["corrida"].max()

    pull = cargar_pullings(a.pullings)
    fallas, previos, reglas = cruzar(pull, eps, ini, fin, a.ventana_dias, con_datos)
    ev = fallas[(fallas["Evaluada"] == "Sí") & fallas["Es falla"]]
    ev_full = ev[ev["Ventana completa"]]
    pozos_falla = set(fallas.loc[fallas["Telemetría"], "id_pozo"])
    control = con_datos - pozos_falla

    # Precisión: episodio seguido de falla en el mismo pozo dentro de la ventana.
    v = pd.Timedelta(days=a.ventana_dias)
    fx = fallas[(fallas["Evaluada"] == "Sí") & fallas["Es falla"]][["id_pozo", "Fecha falla"]]
    eps = eps.copy()
    eps["Falla posterior"] = None
    for idx, e in eps.iterrows():
        f = fx[(fx["id_pozo"] == e["id_pozo"]) & (fx["Fecha falla"] > e["inicio"]) & (fx["Fecha falla"] - v <= e["fin"])]
        if len(f):
            eps.at[idx, "Falla posterior"] = f["Fecha falla"].min()
    eps_eval = eps[eps["inicio"] <= fin - v]  # episodios con horizonte completo para observar la falla

    por_regla = []
    for rg in reglas + ["CUALQUIERA"]:
        col = ev_full[rg] > 0 if rg != "CUALQUIERA" else ev_full["Alertas previas"] > 0
        sub = eps_eval if rg == "CUALQUIERA" else eps_eval[eps_eval["id_regla"] == rg]
        sens = col.mean() if len(ev_full) else None
        base = tasa_base(eps, control, ini, fin, a.ventana_dias, None if rg == "CUALQUIERA" else rg)
        por_regla.append({
            "Regla": rg,
            "Fallas con ventana completa": len(ev_full),
            "Fallas anticipadas": int(col.sum()),
            "Sensibilidad": sens,
            "Episodios (horizonte completo)": len(sub),
            "Episodios seguidos de falla": int(sub["Falla posterior"].notna().sum()),
            "Precisión": sub["Falla posterior"].notna().mean() if len(sub) else None,
            "Tasa base pozos sin falla": base,
            "Lift": (sens / base) if sens is not None and base else None,
        })
    por_regla = pd.DataFrame(por_regla)

    por_causa = []
    for causa, g in ev.groupby("Causa raíz"):
        d = {"Causa raíz": causa, "Fallas": len(g), "Con alerta previa": int((g["Alertas previas"] > 0).sum())}
        d["% anticipadas"] = d["Con alerta previa"] / d["Fallas"]
        for rg in reglas:
            d[rg] = int((g[rg] > 0).sum())
        por_causa.append(d)
    por_causa = pd.DataFrame(por_causa).sort_values("Fallas", ascending=False)

    sin_falla = eps_eval[eps_eval["Falla posterior"].isna()].groupby(["id_pozo", "id_regla"]).agg(
        Episodios=("inicio", "size"), Primer=("inicio", "min"), Ultimo=("fin", "max")).reset_index()
    sin_falla = sin_falla.sort_values("Episodios", ascending=False)

    resumen = pd.DataFrame([
        ("Período simulado", f"{ini:%d/%m/%Y} – {fin:%d/%m/%Y}"),
        ("Ventana de anticipación", f"{a.ventana_dias} días antes de la falla"),
        ("Fecha de falla", "'Fecha entrada en espera' si es válida; si no, fecha del pulling"),
        ("Criterio falla", "Tipo sp (sin producción) o m (merma); se excluyen rep/opt/rm"),
        ("Pullings PCP en período", len(fallas)),
        ("  sin telemetría AVEVA (no evaluables)", int((~fallas["Telemetría"]).sum())),
        ("  evaluables no-falla (rep/opt/rm)", int(((fallas["Evaluada"] == "Sí") & ~fallas["Es falla"]).sum())),
        ("Fallas evaluables", len(ev)),
        ("  con ventana completa", len(ev_full)),
        ("  con alguna alerta previa (ventana completa)", int((ev_full["Alertas previas"] > 0).sum())),
        ("Pozos de control (sin falla, con datos)", len(control)),
        ("Episodios de alerta", len(eps)),
    ], columns=["Concepto", "Valor"])

    cols_f = ["Fecha falla", "Fecha pulling", "Pozo planilla", "id_pozo", "Tipo", "Imput", "Es falla", "Evaluada",
              "Ventana completa", "Causa raíz", "Segundo nivel", "Mecanismo", "Diagnóstico", "Alertas previas",
              "Reglas", "Anticipación máx (días)", "Última alerta antes (días)"] + reglas
    fallas = fallas.reindex(columns=cols_f).sort_values("Fecha falla")
    det_prev = previos.rename(columns={"inicio": "Inicio alerta", "fin": "Fin alerta"})[
        ["id_pozo", "Fecha falla", "id_regla", "id_variable", "severidad", "Inicio alerta", "Fin alerta", "detecciones"]
    ] if len(previos) else previos

    salida = Path(a.salida)
    with pd.ExcelWriter(salida, engine="openpyxl") as xw:
        resumen.to_excel(xw, sheet_name="Resumen", index=False)
        por_regla.to_excel(xw, sheet_name="Por regla", index=False)
        por_causa.to_excel(xw, sheet_name="Por causa raíz", index=False)
        fallas.to_excel(xw, sheet_name="Fallas", index=False)
        det_prev.to_excel(xw, sheet_name="Alertas previas", index=False)
        sin_falla.to_excel(xw, sheet_name="Alertas sin falla", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "A2"
            for c in ws[1]:
                c.font = openpyxl.styles.Font(bold=True)
            for col in ws.columns:
                ancho = max(len(str(x.value)) if x.value is not None else 0 for x in list(col)[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, ancho + 2), 50)
        for nombre, cols in (("Por regla", ("D", "G", "H")), ("Por causa raíz", ("D",))):
            ws = xw.book[nombre]
            for c in cols:
                for cell in ws[c][1:]:
                    cell.number_format = "0.0%"
    print(resumen.to_string(index=False))
    print(por_regla.to_string(index=False))
    print(por_causa.to_string(index=False))


if __name__ == "__main__":
    main()
