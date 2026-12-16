from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest
import yaml

from wellix.batch import ejecutar_batch
from wellix.config import Settings
from wellix.data.local import RepositorioLocal
from wellix.demo import generar

RAIZ = Path(__file__).resolve().parents[1]
EXCEL = RAIZ / "catalogo" / "Modelo_Datos_Motor_Reglas.xlsx"

pytestmark = pytest.mark.skipif(not EXCEL.exists(), reason="Excel del catalogo no disponible")

ESPERADAS = {
    ("A-51", "R07"), ("A-51", "R14"), ("B-077", "R03"), ("F-262", "R08"),
    ("K-152", "R18"), ("K-152", "R19"), ("K-160", "R01"),  # R05 desactivada (sin V44)
}


@pytest.fixture(scope="module")
def entorno(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("datos")
    hasta = datetime(2026, 3, 1, 12, 0)
    generar(carpeta, hasta=hasta)
    # Escenarios de todos los sistemas: se habilitan BES/AIB (en config solo PCP)
    cfg = yaml.safe_load((RAIZ / "config" / "parametros_reglas.yaml").read_text(encoding="utf-8"))
    cfg["evaluacion"].pop("sistemas_habilitados", None)
    ruta = carpeta / "parametros_todos.yaml"
    ruta.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    s = Settings(backend="local", carpeta_local=carpeta, ruta_excel=EXCEL,
                 ruta_parametros=ruta, origen_catalogo="excel")
    repo = RepositorioLocal(s)
    repo.inicializar()
    return s, repo, hasta


def test_batch_demo_detecta_escenarios(entorno):
    s, repo, hasta = entorno
    b = ejecutar_batch(s, repo, hasta - timedelta(hours=24), hasta, "test")
    assert b.estado == "COMPLETADA"
    alertas = repo.listar_alertas({}, limite=1000)
    assert {(a["id_pozo"], a["id_regla"]) for a in alertas} == ESPERADAS
    for a in alertas:
        assert a["id_alerta"].startswith("ALT-")
        assert a["condiciones_disparadas"]


def test_batch_es_idempotente(entorno):
    s, repo, hasta = entorno
    antes = {a["id_alerta"] for a in repo.listar_alertas({}, limite=1000)}
    b = ejecutar_batch(s, repo, hasta - timedelta(hours=24), hasta, "test")
    assert b.alertas_generadas == 0
    assert {a["id_alerta"] for a in repo.listar_alertas({}, limite=1000)} == antes


def test_reloj_simulado_aplica_retraso_del_origen():
    settings = Settings(
        fecha_simulada="2026-12-01T00:30:00",
        retraso_origen_min=30,
    )

    assert settings.ahora() == datetime(2026, 12, 1, 0, 30)
    assert settings.hasta_por_defecto() == datetime(2026, 12, 1, 0, 0)


def test_batch_usa_reloj_simulado_para_generar_alertas(tmp_path):
    hasta = datetime(2026, 3, 1, 12, 0)
    generar(tmp_path, hasta=hasta)
    cfg = yaml.safe_load((RAIZ / "config" / "parametros_reglas.yaml").read_text(encoding="utf-8"))
    cfg["evaluacion"].pop("sistemas_habilitados", None)
    ruta = tmp_path / "parametros_todos.yaml"
    ruta.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    settings = Settings(
        backend="local",
        carpeta_local=tmp_path,
        ruta_excel=EXCEL,
        ruta_parametros=ruta,
        origen_catalogo="excel",
        fecha_simulada=hasta.isoformat(),
    )
    repo = RepositorioLocal(settings)
    repo.inicializar()

    batch = ejecutar_batch(settings, repo, hasta - timedelta(hours=24), hasta, "test-reloj")

    alertas = repo.listar_alertas({}, limite=1000)
    assert batch.estado == "COMPLETADA"
    assert alertas
    assert {
        datetime.fromisoformat(alerta["fecha_generacion"])
        for alerta in alertas
    } == {hasta}


def test_cambio_estado(entorno):
    _, repo, _ = entorno
    a = repo.listar_alertas({}, limite=1)[0]
    assert repo.actualizar_estado_alerta(a["id_alerta"], "RECONOCIDA", "test", None)
    assert repo.obtener_alerta(a["id_alerta"])["estado"] == "RECONOCIDA"
    with pytest.raises(ValueError):
        repo.actualizar_estado_alerta(a["id_alerta"], "INVENTADO", "test", None)


def test_config_real_evalua_pcp_y_aib_sin_bes(tmp_path):
    hasta = datetime(2026, 3, 1, 12, 0)
    generar(tmp_path, hasta=hasta)
    s = Settings(backend="local", carpeta_local=tmp_path, ruta_excel=EXCEL,
                 ruta_parametros=RAIZ / "config" / "parametros_reglas.yaml", origen_catalogo="excel")
    repo = RepositorioLocal(s)
    repo.inicializar()
    ejecutar_batch(s, repo, hasta - timedelta(hours=24), hasta, "test")
    sistemas = {p.id_pozo: p.sistema for p in repo.obtener_pozos()}
    alertas = repo.listar_alertas({}, limite=1000)
    sistemas_alertados = {sistemas[a["id_pozo"]] for a in alertas}
    assert sistemas_alertados == {"PCP", "AIB"}
    assert any(a["id_pozo"] == "K-152" and a["id_regla"] == "R18" for a in alertas)


def test_r03_resuelve_corte_anterior_y_abre_nuevo_episodio(tmp_path, monkeypatch):
    inicio = datetime(2026, 11, 30, 6)
    fin_datos = datetime(2026, 12, 1, 15)
    variables = {"V01": 45.0, "V02": 60.0, "V03": 80.0}
    filas = []
    for i, t in enumerate(pd.date_range(inicio, fin_datos, freq="60min")):
        for variable, base in variables.items():
            filas.append(("P-1", t, variable, base + i * 0.01))

    pd.DataFrame(filas, columns=["id_pozo", "timestamp", "id_variable", "valor"]).to_csv(
        tmp_path / "telemetria.csv", index=False
    )
    filas_historicas = [
        ("P-1", t, variable, base + 1.0)
        for t in pd.date_range(datetime(2026, 11, 15), datetime(2026, 11, 15, 23), freq="60min")
        for variable, base in variables.items()
    ]
    pd.DataFrame(
        filas_historicas, columns=["id_pozo", "timestamp", "id_variable", "valor"]
    ).to_csv(tmp_path / "telemetria.csv", mode="a", header=False, index=False)
    pd.DataFrame([("P-1", "PCP", "P-1", "Diadema")],
                 columns=["id_pozo", "sistema", "nombre", "area"]).to_csv(
        tmp_path / "pozos.csv", index=False
    )
    s = Settings(
        backend="local",
        carpeta_local=tmp_path,
        ruta_excel=EXCEL,
        ruta_parametros=RAIZ / "config" / "parametros_reglas.yaml",
        origen_catalogo="excel",
    )
    repo = RepositorioLocal(s)
    repo.inicializar()
    monkeypatch.setattr(s, "hasta_por_defecto", lambda: datetime(2026, 12, 2, 7))

    ejecutar_batch(s, repo, datetime(2026, 12, 1, 7), datetime(2026, 12, 2, 7), "test")
    anterior = repo.listar_alertas(
        {"id_pozo": "P-1", "id_regla": "R03", "estado": "ACTIVA"}, limite=10
    )[0]

    ejecutar_batch(s, repo, datetime(2026, 11, 15), datetime(2026, 11, 16), "test")
    assert repo.obtener_alerta(anterior["id_alerta"])["estado"] == "ACTIVA"

    ejecutar_batch(s, repo, datetime(2026, 12, 2, 20), datetime(2026, 12, 2, 21), "test")
    assert repo.obtener_alerta(anterior["id_alerta"])["estado"] == "ACTIVA"

    recuperacion = [
        ("P-1", t, variable, base + 1.0)
        for t in (datetime(2026, 12, 2, 22), datetime(2026, 12, 2, 23))
        for variable, base in variables.items()
    ]
    pd.DataFrame(recuperacion, columns=["id_pozo", "timestamp", "id_variable", "valor"]).to_csv(
        tmp_path / "telemetria.csv", mode="a", header=False, index=False
    )
    ejecutar_batch(s, repo, datetime(2026, 12, 2, 21), datetime(2026, 12, 3, 1), "test")
    assert repo.obtener_alerta(anterior["id_alerta"])["estado"] == "RESUELTA"

    activas = repo.listar_alertas(
        {"id_pozo": "P-1", "id_regla": "R03", "estado": "ACTIVA"}, limite=10
    )
    assert len(activas) == 1
    assert activas[0]["id_alerta"] != anterior["id_alerta"]
