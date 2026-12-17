from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from wellix import notificaciones
from wellix.config import Settings


class RepositorioFalso:
    def __init__(self, alertas, pozos=None, unidades=None):
        self.alertas = alertas
        self.pozos = pozos or []
        self.unidades = unidades or {}
        self.consultas = []

    def obtener_pozos(self):
        return self.pozos

    def cargar_catalogo(self):
        variables = {
            id_variable: SimpleNamespace(unidad=unidad)
            for id_variable, unidad in self.unidades.items()
        }
        return variables, {}

    def listar_alertas(self, filtros, limite):
        assert limite == notificaciones.MAX_ALERTAS_RESUMEN + 1
        self.consultas.append(filtros)
        return [
            alerta for alerta in self.alertas
            if alerta["estado"] == filtros["estado"]
            and filtros["fecha_desde"] <= alerta["fecha_inicio_evento"] <= filtros["fecha_hasta"]
        ]


class SmtpFalso:
    def __init__(self, host, port, timeout):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.message = None
        self.started_tls = False
        self.logged_in = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def starttls(self, context):
        self.started_tls = context is not None

    def login(self, username, password):
        self.logged_in = (username, password)

    def send_message(self, message):
        self.message = message
        return {}


def settings(**overrides):
    values = {
        "smtp_host": "relay.example.test",
        "smtp_port": 587,
        "smtp_starttls": True,
        "smtp_user": None,
        "smtp_password": None,
        "email_from": "wellix@example.test",
        "email_to": "damian@example.test; equipo@example.test",
        "web_url": "http://vlargis03.grupocapsa.net/Wellix/",
        "zona_horaria": "America/Argentina/Buenos_Aires",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_envia_resumen_de_ayer_agrupado_por_zona_con_estado_informativo(monkeypatch):
    alerta_activa = {
        "id_alerta": "ALT-000001",
        "id_pozo": "K-454",
        "id_regla": "R14",
        "id_variable": "V02",
        "estado": "ACTIVA",
        "severidad": "ALTA",
        "fecha_inicio_evento": datetime(2026, 12, 16, 7, 30),
        "fecha_fin_evento": datetime(2026, 12, 16, 8, 0),
        "condiciones_disparadas": {
            "regla": "Presión fuera de rango",
            "condiciones": [
                {
                    "variable": "Presión de descarga",
                    "id_variable": "V02",
                    "tipo_condicion": "UMBRAL",
                    "valor_actual": 145,
                    "esperado": "Fuera de rango físico [0, 100]",
                },
            ],
        },
    }
    alerta_reconocida = {
        "id_alerta": "ALT-000002",
        "id_pozo": "K-454",
        "id_regla": "R03",
        "id_variable": "TODAS",
        "estado": "RECONOCIDA",
        "severidad": "MEDIA",
        "fecha_inicio_evento": datetime(2026, 12, 16, 6, 0),
        "fecha_fin_evento": datetime(2026, 12, 16, 9, 15),
        "condiciones_disparadas": {
            "regla": "Sin comunicación",
            "instante_deteccion": "2026-12-16T06:00:00",
            "condiciones": [
                {
                    "variable": "TODAS",
                    "tipo_condicion": "SIN_DATOS",
                    "minutos_sin_datos": 120,
                    "diagnostico": "Falla de comunicación (OPC 24)",
                },
            ],
        },
    }
    alerta_resuelta = {
        **alerta_activa,
        "id_alerta": "ALT-000003",
        "id_pozo": "K-455",
        "estado": "RESUELTA",
        "fecha_inicio_evento": datetime(2026, 12, 16, 8, 0),
    }
    alerta_congelada = {
        **alerta_activa,
        "id_alerta": "ALT-000004",
        "id_pozo": "K-456",
        "id_regla": "R21",
        "estado": "ACTIVA",
        "fecha_inicio_evento": datetime(2026, 12, 16, 9, 0),
        "fecha_fin_evento": datetime(2026, 12, 16, 11, 30),
        "condiciones_disparadas": {
            "regla": "Variable congelada",
            "condiciones": [
                {
                    "variable": "Frecuencia",
                    "id_variable": "V03",
                    "tipo_condicion": "CONGELADA",
                    "valor_actual": 50,
                    "valor_min": 50,
                    "valor_max": 50,
                    "cambio_pct": 0,
                },
            ],
        },
    }
    alerta_antigua = {**alerta_activa, "fecha_inicio_evento": datetime(2026, 12, 15, 23, 59)}
    alerta_hoy = {**alerta_activa, "fecha_inicio_evento": datetime(2026, 12, 17, 0, 0)}
    falso_positivo = {**alerta_activa, "estado": "FALSO_POSITIVO"}
    smtp = SmtpFalso("relay.example.test", 587, 30)
    monkeypatch.setattr(notificaciones.smtplib, "SMTP", lambda *args, **kwargs: smtp)
    repo = RepositorioFalso(
        [
            alerta_activa,
            alerta_reconocida,
            alerta_resuelta,
            alerta_congelada,
            alerta_antigua,
            alerta_hoy,
            falso_positivo,
        ],
        [
            SimpleNamespace(id_pozo="K-454", atributos={"zona": "Norte"}),
            SimpleNamespace(id_pozo="K-455", atributos={"zona": "Sur"}),
            SimpleNamespace(id_pozo="K-456", atributos={"zona": "Norte"}),
        ],
        {"V02": "bar", "V03": "Hz"},
    )

    resultado = notificaciones.enviar_resumen_diario(
        settings(),
        repo,
        ahora=datetime(2026, 12, 17, 8, 0),
    )

    assert resultado == {"alertas": 4, "pozos": 3, "zonas": 2}
    assert len(repo.consultas) == 3
    assert all(
        consulta["fecha_desde"] == datetime(2026, 12, 16, 0, 0)
        and consulta["fecha_hasta"] == datetime(2026, 12, 16, 23, 59, 59, 999999)
        for consulta in repo.consultas
    )
    assert smtp.started_tls
    assert smtp.message["To"] == "damian@example.test, equipo@example.test"
    assert smtp.message["Subject"] == "CAPEX | Wellix | Resumen diario de alertas | 16/12/2026"
    texto = smtp.message.get_body(preferencelist=("plain",)).get_content()
    assert "16/12/2026 | 4 alertas | 3 pozos | 2 zonas" in texto
    assert "K-454 | Presión fuera de rango" in texto
    assert "K-455 | Presión fuera de rango" in texto
    assert "K-456 | Variable congelada" in texto
    assert "Norte" in texto and "Sur" in texto
    assert "Zona: Norte" not in texto and "Zona: Sur" not in texto
    assert "Presión fuera de rango" in texto and "Sin comunicación" in texto
    assert "Presión de descarga: lectura 145 bar, rango [0, 100], fuera del rango esperado." in texto
    assert "Falla de comunicación (OPC 24); ≥ 5 h 15 min sin datos." in texto
    assert "Abrir: http://vlargis03.grupocapsa.net/Wellix/?alerta=ALT-000001&fecha=2026-12-16" in texto
    assert "Frecuencia: fija en 50 Hz (variación 0%)." in texto
    assert "≥ 5 h 15 min · 16/12 04:00–16/12 09:15" in texto
    assert "16/12 09:00 – 16/12 11:30" in texto
    assert "En alertas de sin comunicación activas" not in texto
    assert "El estado es informativo" not in texto
    assert "Activa" in texto and "Reconocida" in texto and "Resuelta" in texto
    assert "Operadas" not in texto and "Sin operar" not in texto
    assert "R14" not in texto and "R03" not in texto
    assert "ALTA" not in texto and "MEDIA" not in texto
    assert "FALSO_POSITIVO" not in texto
    assert "15/12/2026" not in texto
    assert "17/12/2026" not in texto
    html_part = smtp.message.get_body(preferencelist=("html",)).get_content()
    assert smtp.message.get_body(preferencelist=("plain",)).get_content_charset() == "utf-8"
    assert smtp.message.get_body(preferencelist=("html",)).get_content_charset() == "utf-8"
    assert "background:#f6f3ee" in html_part
    assert "background:#dcfce7" in html_part
    assert "font-family:Arial,Helvetica,sans-serif" in html_part
    assert "variación" in html_part
    assert "cid:capex-isotipo" in html_part
    assert "En alertas de sin comunicación activas" not in html_part
    assert "El estado es informativo" not in html_part
    assert ">Norte</h2>" in html_part
    assert ">Sur</h2>" in html_part
    assert "font-size:14px;table-layout:fixed" in html_part
    assert "font-size:18px;margin:0 0 8px" in html_part
    assert "<th width=\"14%\" align=\"left\" style=\"padding:8px;font-family:Arial,Helvetica,sans-serif\">Pozo</th>" in html_part
    assert "<th width=\"21%\" align=\"left\" style=\"padding:8px;font-family:Arial,Helvetica,sans-serif\">Alerta</th>" in html_part
    assert "<th width=\"32%\" align=\"left\" style=\"padding:8px;font-family:Arial,Helvetica,sans-serif\">Causa</th>" in html_part
    assert "<th width=\"11%\" align=\"left\" style=\"padding:8px;font-family:Arial,Helvetica,sans-serif\">Estado</th>" in html_part
    assert "<th width=\"22%\" align=\"left\" style=\"padding:8px;font-family:Arial,Helvetica,sans-serif\">Período</th>" in html_part
    assert 'href="http://vlargis03.grupocapsa.net/Wellix/?alerta=ALT-000001&amp;fecha=2026-12-16"' in html_part
    assert ">Abrir</a>" in html_part
    assert (
        '<html lang="es-AR"><head><meta charset="UTF-8">'
        '<meta http-equiv="Content-Type" content="text/html; charset=UTF-8"></head>'
    ) in html_part
    assert any(part.get_content_type() == "image/png" for part in smtp.message.walk())
    assert "<strong style=\"font-size:22px\">4</strong> alertas" in html_part
    assert "align=\"right\" cellpadding=\"0\" cellspacing=\"0\"" not in html_part
    assert "3 pozos · 2 zonas" in html_part
    assert "Operadas" not in html_part and "Sin operar" not in html_part
    assert "Severidad" not in html_part


def test_causas_muestran_medicion_referencia_y_variacion_con_unidades():
    alerta = {
        "condiciones_disparadas": {
            "condiciones": [
                {
                    "variable": "Torque",
                    "id_variable": "V02",
                    "tipo_condicion": "DESVIACION",
                    "valor_actual": 110.5,
                    "valor_referencia": 100,
                    "cambio_pct": 10.5,
                },
                {
                    "variable": "Frecuencia",
                    "id_variable": "V03",
                    "tipo_condicion": "ESTABILIDAD",
                    "valor_actual": 50,
                    "valor_min": 50,
                    "valor_max": 50,
                    "cambio_pct": 0,
                },
            ],
        },
    }

    causa = notificaciones._causa_resumida(alerta, {"V02": "Nm", "V03": "Hz"})

    assert causa == (
        "Torque: promedio 110,5 Nm vs. referencia 100 Nm (+10,5%); "
        "Frecuencia: estable en 50 Hz (variación 0%)."
    )


def test_sin_comunicacion_muestra_duracion_total_y_no_solo_duracion_de_alerta():
    alerta = {
        "estado": "ACTIVA",
        "fecha_inicio_evento": datetime(2026, 12, 16, 17, 0),
        "fecha_fin_evento": datetime(2026, 12, 17, 10, 0),
        "condiciones_disparadas": {
            "instante_deteccion": "2026-12-16T17:00:00",
            "condiciones": [
                {
                    "tipo_condicion": "SIN_DATOS",
                    "minutos_sin_datos": 120,
                    "diagnostico": "Falla de comunicación (OPC 24)",
                },
            ],
        },
    }

    assert notificaciones._periodo_alerta(alerta) == "≥ 19 h · 16/12 15:00–17/12 10:00"
    assert notificaciones._causa_resumida(alerta, {}) == (
        "Falla de comunicación (OPC 24); ≥ 19 h sin datos."
    )


def test_envia_correo_aunque_no_haya_alertas(monkeypatch):
    smtp = SmtpFalso("relay.example.test", 587, 30)
    monkeypatch.setattr(notificaciones.smtplib, "SMTP", lambda *args, **kwargs: smtp)

    resultado = notificaciones.enviar_resumen_diario(
        settings(),
        RepositorioFalso([]),
        ahora=datetime(2026, 12, 17, 8, 0),
    )

    assert resultado == {"alertas": 0, "pozos": 0, "zonas": 0}
    texto = smtp.message.get_body(preferencelist=("plain",)).get_content()
    assert "No se registraron alertas con inicio de evento durante el día analizado." in texto


def test_pozos_sin_zona_informada_se_muestran_en_grupo_residual():
    alerta = {
        "id_pozo": "K-999",
        "estado": "ACTIVA",
        "fecha_inicio_evento": datetime(2026, 12, 16, 8, 0),
    }

    texto, _, _ = notificaciones._contenido(
        [alerta],
        datetime(2026, 12, 16).date(),
        {},
    )

    assert "Sin zona informada" in texto


def test_rango_de_dia_anterior_respeta_zona_horaria_configurada():
    desde, hasta, dia = notificaciones._rango_dia_anterior(
        "America/Argentina/Buenos_Aires",
        datetime(2026, 12, 17, 2, 0, tzinfo=timezone.utc),
    )

    assert dia.isoformat() == "2026-12-15"
    assert desde == datetime(2026, 12, 15, 0, 0)
    assert hasta == datetime(2026, 12, 15, 23, 59, 59, 999999)


def test_requiere_configuracion_smtp_completa():
    with pytest.raises(RuntimeError, match="WELLIX_SMTP_HOST"):
        notificaciones.enviar_resumen_diario(
            settings(smtp_host=None),
            RepositorioFalso([]),
        )


def test_settings_carga_configuracion_smtp_desde_env(monkeypatch):
    monkeypatch.setenv("WELLIX_SMTP_HOST", "relay.example.test")
    monkeypatch.setenv("WELLIX_SMTP_PORT", "2525")
    monkeypatch.setenv("WELLIX_SMTP_STARTTLS", "false")
    monkeypatch.setenv("WELLIX_EMAIL_FROM", "wellix@example.test")
    monkeypatch.setenv("WELLIX_EMAIL_TO", "destino@example.test")
    monkeypatch.setenv("WELLIX_WEB_URL", "https://wellix.example.test/")

    configuracion = Settings.desde_env()

    assert configuracion.smtp_host == "relay.example.test"
    assert configuracion.smtp_port == 2525
    assert configuracion.smtp_starttls is False
    assert configuracion.email_from == "wellix@example.test"
    assert configuracion.email_to == "destino@example.test"
    assert configuracion.web_url == "https://wellix.example.test/"


def test_enlace_alerta_usa_id_y_fecha_y_preserva_parametros_existentes():
    alerta = {
        "id_alerta": "ALT 123",
        "fecha_inicio_evento": datetime(2026, 12, 16, 8, 30),
    }

    enlace = notificaciones._enlace_alerta(
        "https://wellix.example.test/Wellix?origen=mail",
        alerta,
    )

    assert enlace == (
        "https://wellix.example.test/Wellix/?origen=mail&alerta=ALT+123&fecha=2026-12-16"
    )


def test_requiere_url_wellix_valida_para_generar_enlaces():
    with pytest.raises(RuntimeError, match="WELLIX_WEB_URL"):
        notificaciones.enviar_resumen_diario(
            settings(web_url="ftp://wellix.example.test/"),
            RepositorioFalso([]),
        )


def test_rechaza_resumen_que_supera_el_maximo(monkeypatch):
    monkeypatch.setattr(notificaciones, "MAX_ALERTAS_RESUMEN", 1)
    alertas = [
        {"id_pozo": "K-1", "estado": "ACTIVA", "fecha_inicio_evento": datetime(2026, 12, 16, 1)},
        {"id_pozo": "K-2", "estado": "ACTIVA", "fecha_inicio_evento": datetime(2026, 12, 16, 2)},
    ]

    with pytest.raises(RuntimeError, match="no se envió"):
        notificaciones.enviar_resumen_diario(
            settings(),
            RepositorioFalso(alertas),
            ahora=datetime(2026, 12, 17, 8, 0),
        )
