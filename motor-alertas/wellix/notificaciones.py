"""Resumen diario de alertas por correo."""
from __future__ import annotations

import html
import logging
import math
import re
import smtplib
import ssl
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from email.message import EmailMessage
from pathlib import Path
from textwrap import shorten
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd

from .config import Settings
from .data.base import Repositorio

log = logging.getLogger(__name__)
MAX_ALERTAS_RESUMEN = 5000
FUENTE_EMAIL = "Arial,Helvetica,sans-serif"
ESTADOS_RESUMEN = ("ACTIVA", "RECONOCIDA", "RESUELTA")
ETIQUETAS_ESTADO = {
    "ACTIVA": "Activa",
    "RECONOCIDA": "Reconocida",
    "RESUELTA": "Resuelta",
}
COLORES_ESTADO = {
    "ACTIVA": ("#ffedd5", "#9a3412"),
    "RECONOCIDA": ("#dbeafe", "#1d4ed8"),
    "RESUELTA": ("#dcfce7", "#166534"),
}
RESUMEN_CONDICION = {
    "SIN_DATOS": "No se recibieron datos válidos de telemetría.",
    "UMBRAL": "La medición salió del rango de operación esperado.",
    "CONGELADA": "La medición permaneció sin cambios.",
    "ESTABILIDAD": "La medición se mantuvo estable durante el período evaluado.",
    "TASA_CAMBIO": "La medición presentó un cambio brusco.",
    "FLUCTUACION": "La medición presentó fluctuaciones inusuales.",
    "DESVIACION": "La medición se apartó de su referencia.",
    "PCT_SETPOINT": "La medición se acercó al límite operativo.",
}


def _destinatarios(valor: str | None) -> list[str]:
    return list(dict.fromkeys(
        direccion.strip()
        for direccion in re.split(r"[,;]", valor or "")
        if direccion.strip()
    ))


def _validar_configuracion(settings: Settings) -> list[str]:
    faltantes = [
        nombre for nombre, valor in (
            ("WELLIX_SMTP_HOST", settings.smtp_host),
            ("WELLIX_EMAIL_FROM", settings.email_from),
            ("WELLIX_EMAIL_TO", settings.email_to),
            ("WELLIX_WEB_URL", settings.web_url),
        )
        if not valor or not valor.strip()
    ]
    if faltantes:
        raise RuntimeError("Falta configurar: " + ", ".join(faltantes))
    destinatarios = _destinatarios(settings.email_to)
    if not destinatarios:
        raise RuntimeError("WELLIX_EMAIL_TO debe contener al menos un destinatario.")
    if bool(settings.smtp_user) != bool(settings.smtp_password):
        raise RuntimeError("WELLIX_SMTP_USER y WELLIX_SMTP_PASSWORD deben configurarse juntos.")
    if settings.smtp_user and not settings.smtp_starttls:
        raise RuntimeError("La autenticación SMTP requiere WELLIX_SMTP_STARTTLS=true.")
    try:
        web_url = urlsplit(settings.web_url)
    except ValueError as exc:
        raise RuntimeError("WELLIX_WEB_URL debe ser una URL HTTP o HTTPS válida.") from exc
    if web_url.scheme not in {"http", "https"} or not web_url.netloc:
        raise RuntimeError("WELLIX_WEB_URL debe ser una URL HTTP o HTTPS válida.")
    return destinatarios


def _rango_dia_anterior(
    zona_horaria: str,
    ahora: datetime | None,
) -> tuple[datetime, datetime, date]:
    local = pd.Timestamp.now(tz=zona_horaria) if ahora is None else pd.Timestamp(ahora)
    if local.tz is not None:
        local = local.tz_convert(zona_horaria).tz_localize(None)
    ahora_local = local.to_pydatetime()
    hoy = ahora_local.date()
    dia_resumen = hoy - timedelta(days=1)
    desde = datetime.combine(dia_resumen, time.min)
    hasta = datetime.combine(hoy, time.min) - timedelta(microseconds=1)
    return desde, hasta, dia_resumen


def _cargar_alertas_del_dia(
    repo: Repositorio,
    desde: datetime,
    hasta: datetime,
) -> list[dict[str, Any]]:
    alertas = []
    for estado in ESTADOS_RESUMEN:
        filas = repo.listar_alertas(
            {"estado": estado, "fecha_desde": desde, "fecha_hasta": hasta},
            limite=MAX_ALERTAS_RESUMEN + 1,
        )
        if len(filas) > MAX_ALERTAS_RESUMEN:
            raise RuntimeError(
                f"El resumen supera {MAX_ALERTAS_RESUMEN} alertas en estado {estado}; no se envió."
            )
        alertas.extend(filas)
    if len(alertas) > MAX_ALERTAS_RESUMEN:
        raise RuntimeError(
            f"El resumen supera el máximo de {MAX_ALERTAS_RESUMEN} alertas; no se envió."
        )
    return alertas


def _hora(valor: Any) -> str:
    if not valor:
        return "—"
    if isinstance(valor, datetime):
        return valor.strftime("%H:%M")
    texto = str(valor)
    try:
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).strftime("%H:%M")
    except ValueError:
        return "—"


def _parse_fecha_hora(valor: Any) -> datetime | None:
    if isinstance(valor, datetime):
        return valor
    if not valor:
        return None
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return None


def _fecha_hora(valor: Any) -> str:
    fecha = _parse_fecha_hora(valor)
    if fecha is None:
        return "—"
    return fecha.strftime("%d/%m %H:%M")


def _enlace_alerta(web_url: str, alerta: dict[str, Any]) -> str | None:
    alerta_id = str(alerta.get("id_alerta") or alerta.get("id") or "").strip()
    fecha = _parse_fecha_hora(alerta.get("fecha_inicio_evento"))
    if not alerta_id or fecha is None:
        return None

    base = urlsplit(web_url)
    ruta = base.path if base.path.endswith("/") else f"{base.path}/"
    parametros = dict(parse_qsl(base.query, keep_blank_values=True))
    parametros.update({
        "alerta": alerta_id,
        "fecha": fecha.strftime("%Y-%m-%d"),
    })
    return urlunsplit((
        base.scheme,
        base.netloc,
        ruta,
        urlencode(parametros),
        base.fragment,
    ))


def _nombre_alerta(alerta: dict[str, Any]) -> str:
    detalles = alerta.get("condiciones_disparadas")
    nombre = detalles.get("regla") if isinstance(detalles, dict) else None
    nombre = re.sub(r"^\s*(?:R|REGLA)\s*\d+\s*[-:.)]?\s*", "", str(nombre or ""), flags=re.IGNORECASE)
    return shorten(nombre.strip() or "Alerta detectada", width=72, placeholder="...")


def _numero(valor: Any) -> str | None:
    if valor is None:
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numero):
        return None
    return f"{numero:.4f}".rstrip("0").rstrip(".").replace(".", ",")


def _medida(condicion: dict[str, Any], clave: str, unidades: dict[str, str]) -> str | None:
    numero = _numero(condicion.get(clave))
    if numero is None:
        return None
    unidad = unidades.get(str(condicion.get("id_variable") or ""), "")
    return f"{numero} {unidad}".strip()


def _porcentaje(valor: Any) -> str | None:
    numero = _numero(valor)
    if numero is None:
        return None
    signo = "+" if float(valor) > 0 else ""
    return f"{signo}{numero}%"


def _causa_condicion(condicion: dict[str, Any], unidades: dict[str, str]) -> str:
    tipo = str(condicion.get("tipo_condicion") or "").upper()
    actual = _medida(condicion, "valor_actual", unidades)
    cambio = _porcentaje(condicion.get("cambio_pct"))

    if tipo == "SIN_DATOS":
        return str(condicion.get("diagnostico") or "Sin comunicación").rstrip(".")

    if tipo == "DESVIACION":
        referencia = _medida(condicion, "valor_referencia", unidades)
        if actual and referencia:
            detalle = f"promedio {actual} vs. referencia {referencia}"
        elif actual:
            detalle = f"promedio actual {actual}"
        else:
            detalle = "se apartó de su referencia"
        return f"{detalle} ({cambio})." if cambio else f"{detalle}."

    if tipo in {"ESTABILIDAD", "CONGELADA"}:
        minimo = _medida(condicion, "valor_min", unidades)
        maximo = _medida(condicion, "valor_max", unidades)
        fijo = minimo is not None and minimo == maximo
        if fijo:
            valor = actual or minimo
            detalle = f"{'fija' if tipo == 'CONGELADA' else 'estable'} en {valor}"
        elif minimo and maximo:
            detalle = f"rango {minimo}–{maximo}"
        elif actual:
            detalle = f"lectura {actual}"
        else:
            detalle = "se mantuvo estable"
        return f"{detalle} (variación {cambio})." if cambio else f"{detalle}."

    if tipo == "TASA_CAMBIO":
        anterior = _medida(condicion, "valor_anterior", unidades)
        if actual and anterior:
            detalle = f"actual {actual} vs. anterior {anterior}"
        elif actual:
            detalle = f"lectura actual {actual}"
        else:
            detalle = "cambio brusco de la medición"
        return f"{detalle} ({cambio})." if cambio else f"{detalle}."

    if tipo == "FLUCTUACION":
        referencia = _medida(condicion, "valor_referencia", unidades)
        detalle = f"lectura {actual} vs. referencia {referencia}" if actual and referencia else "fluctuación inusual"
        return f"{detalle} ({cambio})." if cambio else f"{detalle}."

    if tipo == "PCT_SETPOINT":
        limite = _medida(condicion, "valor_setpoint", unidades)
        ratio = _numero(condicion.get("ratio_setpoint"))
        ratio = _porcentaje(float(ratio.replace(",", ".")) * 100) if ratio is not None else None
        detalle = f"lectura {actual} de un límite de {limite}" if actual and limite else "se acercó al límite operativo"
        return f"{detalle} ({ratio})." if ratio else f"{detalle}."

    if tipo == "UMBRAL":
        esperado = str(condicion.get("esperado") or "")
        limites = re.search(r"\[[^\]]+\]", esperado)
        limite_txt = f", rango {limites.group(0)}" if limites else ""
        detalle = f"lectura {actual}{limite_txt}, fuera del rango esperado" if actual else "fuera del rango de operación esperado"
        return f"{detalle}."

    return RESUMEN_CONDICION.get(tipo, "Se apartó de los parámetros de operación.")


def _causa_resumida(alerta: dict[str, Any], unidades: dict[str, str]) -> str:
    detalles = alerta.get("condiciones_disparadas")
    condiciones = detalles.get("condiciones", []) if isinstance(detalles, dict) else []
    causas = []
    if isinstance(condiciones, list):
        for condicion in condiciones:
            if not isinstance(condicion, dict):
                continue
            causa = _causa_condicion(condicion, unidades)
            if str(condicion.get("tipo_condicion") or "").upper() == "SIN_DATOS":
                info_sin_datos = _informacion_sin_datos(alerta)
                if info_sin_datos:
                    causa += f"; ≥ {_duracion_minutos(info_sin_datos['minutos'])} sin datos"
            variable = str(condicion.get("variable") or "").strip()
            if variable and variable.upper() != "TODAS":
                causa = f"{variable}: {causa}"
            if causa not in causas:
                causas.append(causa)
    if not causas:
        return "Se detectó una condición fuera de los parámetros de operación."
    resumen = "; ".join(causa.rstrip(".") for causa in causas[:2])
    if len(causas) > 2:
        resumen += "; y otras condiciones"
    resumen += "."
    return shorten(resumen, width=130, placeholder="...")


def _condiciones_alerta(alerta: dict[str, Any]) -> list[dict[str, Any]]:
    detalles = alerta.get("condiciones_disparadas")
    condiciones = detalles.get("condiciones", []) if isinstance(detalles, dict) else []
    return [c for c in condiciones if isinstance(c, dict)] if isinstance(condiciones, list) else []


def _duracion_minutos(minutos: float) -> str:
    total = max(0, math.ceil(minutos))
    horas, resto = divmod(total, 60)
    dias, horas = divmod(horas, 24)
    partes = []
    if dias:
        partes.append(f"{dias} d")
    if horas:
        partes.append(f"{horas} h")
    if resto:
        partes.append(f"{resto} min")
    return " ".join(partes) or "0 min"


def _informacion_sin_datos(alerta: dict[str, Any]) -> dict[str, Any] | None:
    condicion = next(
        (c for c in _condiciones_alerta(alerta) if str(c.get("tipo_condicion") or "").upper() == "SIN_DATOS"),
        None,
    )
    if condicion is None:
        return None
    minutos_texto = _numero(condicion.get("minutos_sin_datos"))
    if minutos_texto is None:
        return None
    minutos_inicio = float(minutos_texto.replace(",", "."))
    detalles = alerta.get("condiciones_disparadas") or {}
    deteccion = (
        _parse_fecha_hora(detalles.get("instante_deteccion"))
        if isinstance(detalles, dict)
        else None
    ) or _parse_fecha_hora(alerta.get("fecha_inicio_evento"))
    fin = _parse_fecha_hora(alerta.get("fecha_fin_evento")) or deteccion
    if deteccion is None or fin is None:
        return None
    minutos_transcurridos = max(0, (fin - deteccion).total_seconds() / 60)
    return {
        "inicio": deteccion - timedelta(minutes=minutos_inicio),
        "fin": fin,
        "minutos": minutos_inicio + minutos_transcurridos,
    }


def _mostrar_intervalo_completo(alerta: dict[str, Any]) -> bool:
    return any(
        str(condicion.get("tipo_condicion") or "").upper() in {"SIN_DATOS", "CONGELADA"}
        for condicion in _condiciones_alerta(alerta)
    )


def _periodo_alerta(alerta: dict[str, Any]) -> str:
    info_sin_datos = _informacion_sin_datos(alerta)
    if info_sin_datos:
        return (
            f"≥ {_duracion_minutos(info_sin_datos['minutos'])} · "
            f"{_fecha_hora(info_sin_datos['inicio'])}–{_fecha_hora(info_sin_datos['fin'])}"
        )
    inicio = alerta.get("fecha_inicio_evento")
    if not inicio:
        return "—"
    if not _mostrar_intervalo_completo(alerta):
        return _hora(inicio)
    fin = alerta.get("fecha_fin_evento")
    if not fin:
        return f"Desde {_fecha_hora(inicio)}"
    return f"{_fecha_hora(inicio)} – {_fecha_hora(fin)}"


def _zona_pozo(valor: Any) -> str:
    if valor is None:
        return "Sin zona informada"
    zona = str(valor).strip()
    if not zona or zona.casefold() in {"nan", "none", "null"}:
        return "Sin zona informada"
    return zona


def _contenido(
    alertas: list[dict[str, Any]],
    dia_resumen: date,
    zonas_por_pozo: dict[str, str],
    unidades: dict[str, str] | None = None,
    web_url: str = "http://vlargis03.grupocapsa.net/Wellix/",
) -> tuple[str, str, dict[str, int]]:
    unidades = unidades or {}
    total_pozos = len({str(a.get("id_pozo") or "Sin identificar") for a in alertas})
    grupos: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for alerta in alertas:
        pozo = str(alerta.get("id_pozo") or "Sin identificar")
        zona = zonas_por_pozo.get(pozo, "Sin zona informada")
        grupos[zona][pozo].append(alerta)

    resumen = {
        "alertas": len(alertas),
        "pozos": total_pozos,
        "zonas": len(grupos),
    }
    fecha = dia_resumen.strftime("%d/%m/%Y")
    total_etiqueta = "alerta" if len(alertas) == 1 else "alertas"
    lineas = [
        "CAPEX | WELLIX | RESUMEN DIARIO DE ALERTAS",
        f"{fecha} | {len(alertas)} {total_etiqueta} | {total_pozos} pozos | {len(grupos)} zonas",
    ]
    if not alertas:
        lineas.append("No se registraron alertas con inicio de evento durante el día analizado.")

    secciones_html = []
    for zona, pozos in sorted(grupos.items(), key=lambda item: item[0].casefold()):
        lineas.append(zona)
        filas_html = []
        for pozo, filas in sorted(pozos.items(), key=lambda item: item[0].casefold()):
            filas.sort(key=lambda alerta: str(alerta.get("fecha_inicio_evento") or ""), reverse=True)
            for alerta in filas:
                nombre = _nombre_alerta(alerta)
                causa = _causa_resumida(alerta, unidades)
                estado = str(alerta.get("estado") or "").upper()
                etiqueta_estado = ETIQUETAS_ESTADO.get(estado, "Sin estado")
                fondo_estado, texto_estado = COLORES_ESTADO.get(estado, ("#f3f4f6", "#374151"))
                periodo = _periodo_alerta(alerta)
                enlace = _enlace_alerta(web_url, alerta)
                lineas.append(
                    f"  {pozo} | {nombre} | {causa} | {etiqueta_estado} | {periodo}"
                    + (f" | Abrir: {enlace}" if enlace else "")
                )
                enlace_html = (
                    f" <a href=\"{html.escape(enlace, quote=True)}\" "
                    f"style=\"font-family:{FUENTE_EMAIL};color:#934d37;font-weight:bold;"
                    "text-decoration:underline\">Abrir</a>"
                    if enlace
                    else ""
                )
                filas_html.append(
                    "<tr>"
                    f"<td width=\"14%\" valign=\"top\" style=\"border-bottom:1px solid #e5e7eb;"
                    f"padding:8px;vertical-align:top;font-family:{FUENTE_EMAIL};font-size:14px\">"
                    f"{html.escape(pozo)}</td>"
                    f"<td width=\"21%\" valign=\"top\" style=\"border-bottom:1px solid #e5e7eb;"
                    f"padding:8px;vertical-align:top;font-family:{FUENTE_EMAIL};font-size:14px\">"
                    f"{html.escape(nombre)}{enlace_html}</td>"
                    f"<td width=\"32%\" valign=\"top\" style=\"border-bottom:1px solid #e5e7eb;"
                    f"padding:8px;vertical-align:top;font-family:{FUENTE_EMAIL};font-size:14px\">"
                    f"{html.escape(causa)}</td>"
                    f"<td width=\"11%\" valign=\"top\" style=\"border-bottom:1px solid #e5e7eb;"
                    f"padding:8px;vertical-align:top;font-family:{FUENTE_EMAIL};font-size:14px\">"
                    f"<span style=\"font-family:{FUENTE_EMAIL};background:{fondo_estado};"
                    f"color:{texto_estado};padding:4px 7px\">{html.escape(etiqueta_estado)}</span></td>"
                    f"<td width=\"22%\" valign=\"top\" style=\"border-bottom:1px solid #e5e7eb;"
                    f"padding:8px;vertical-align:top;font-family:{FUENTE_EMAIL};font-size:14px\">"
                    f"{html.escape(periodo)}</td>"
                    "</tr>"
                )
        secciones_html.append(
            "<section style=\"margin:20px 0 0\">"
            f"<h2 style=\"background:#f6f3ee;border-left:4px solid #e8a08a;color:#495173;"
            f"font-family:{FUENTE_EMAIL};font-size:18px;margin:0 0 8px;padding:9px 12px\">"
            f"{html.escape(zona)}</h2>"
            "<table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" "
            f"style=\"border-collapse:collapse;font-family:{FUENTE_EMAIL};font-size:14px;"
            "table-layout:fixed\">"
            "<thead><tr style=\"background:#f3f4f6;color:#374151;text-align:left\">"
            f"<th width=\"14%\" align=\"left\" style=\"padding:8px;font-family:{FUENTE_EMAIL}\">Pozo</th>"
            f"<th width=\"21%\" align=\"left\" style=\"padding:8px;font-family:{FUENTE_EMAIL}\">Alerta</th>"
            f"<th width=\"32%\" align=\"left\" style=\"padding:8px;font-family:{FUENTE_EMAIL}\">Causa</th>"
            f"<th width=\"11%\" align=\"left\" style=\"padding:8px;font-family:{FUENTE_EMAIL}\">Estado</th>"
            f"<th width=\"22%\" align=\"left\" style=\"padding:8px;font-family:{FUENTE_EMAIL}\">Período</th>"
            f"</tr></thead><tbody>{''.join(filas_html)}</tbody></table></section>"
        )
        lineas.append("")

    texto = "\n".join(lineas).rstrip() + "\n"
    contenido_html = (
        "<!doctype html><html lang=\"es-AR\"><head><meta charset=\"UTF-8\">"
        "<meta http-equiv=\"Content-Type\" content=\"text/html; charset=UTF-8\"></head>"
        "<body style=\"margin:0;background:#f3f4f6;"
        f"font-family:{FUENTE_EMAIL};font-size:14px;color:#111827\">"
        "<table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" "
        f"style=\"background:#f3f4f6;font-family:{FUENTE_EMAIL}\"><tr><td align=\"center\" "
        f"style=\"padding:24px 12px;font-family:{FUENTE_EMAIL}\">"
        "<table role=\"presentation\" width=\"720\" cellpadding=\"0\" cellspacing=\"0\" "
        f"style=\"max-width:720px;width:100%;background:#ffffff;border:1px solid #e5e7eb;"
        f"font-family:{FUENTE_EMAIL}\">"
        f"<tr><td style=\"background:#f6f3ee;border-bottom:1px solid #e7ded2;padding:20px 24px;"
        f"font-family:{FUENTE_EMAIL}\">"
        "<table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\">"
        "<tr>"
        "<td width=\"70\" valign=\"middle\" style=\"padding-right:12px\">"
        "<img src=\"cid:capex-isotipo\" alt=\"CAPEX\" width=\"58\" "
        "style=\"display:block;width:58px;height:auto;border:0\"></td>"
        "<td valign=\"middle\">"
        f"<p style=\"font-family:{FUENTE_EMAIL};color:#495173;font-size:14px;font-weight:bold;letter-spacing:1px;"
        "margin:0 0 5px\">CAPEX <span style=\"color:#7b7f8d\">· WELLIX</span></p>"
        f"<h1 style=\"font-family:{FUENTE_EMAIL};color:#343b4b;font-size:24px;margin:0 0 5px\">"
        "Resumen diario de alertas</h1>"
        f"<p style=\"font-family:{FUENTE_EMAIL};color:#697386;margin:0\">"
        f"Período analizado: {html.escape(fecha)}</p>"
        "</td>"
        "<td align=\"right\" valign=\"middle\" style=\"padding-left:12px\">"
        f"<p style=\"font-family:{FUENTE_EMAIL};margin:0 0 6px;text-align:right\">"
        "<span style=\"display:inline-block;background:#f5e5dd;border:1px solid #efd6ca;"
        f"padding:6px 12px;white-space:nowrap;color:#934d37;font-family:{FUENTE_EMAIL};"
        "font-size:14px;font-weight:bold\">"
        f"<strong style=\"font-size:22px\">{len(alertas)}</strong> {html.escape(total_etiqueta)}"
        "</span></p>"
        f"<p style=\"font-family:{FUENTE_EMAIL};color:#697386;margin:0;text-align:right\">"
        f"{total_pozos} pozos · {len(grupos)} zonas</p>"
        "</td></tr></table>"
        f"</td></tr><tr><td style=\"padding:18px 24px;font-family:{FUENTE_EMAIL}\">"
        + (
            f"<p style=\"font-family:{FUENTE_EMAIL};color:#6b7280;margin:0\">"
            "No se registraron alertas con inicio de evento durante el día analizado.</p>"
            if not alertas
            else ""
        )
        + "".join(secciones_html)
        + "</td></tr></table></td></tr></table></body></html>"
    )
    return texto, contenido_html, resumen


def enviar_resumen_diario(
    settings: Settings,
    repo: Repositorio,
    ahora: datetime | None = None,
) -> dict[str, int]:
    destinatarios = _validar_configuracion(settings)
    desde, hasta, dia_resumen = _rango_dia_anterior(settings.zona_horaria, ahora)
    alertas = _cargar_alertas_del_dia(repo, desde, hasta)
    pozos = repo.obtener_pozos()
    zonas_por_pozo = {
        pozo.id_pozo: _zona_pozo(pozo.atributos.get("zona"))
        for pozo in pozos
    }
    unidades = {}
    if alertas:
        variables, _ = repo.cargar_catalogo()
        unidades = {
            str(id_variable): variable.unidad
            for id_variable, variable in variables.items()
            if variable.unidad
        }
    texto, contenido_html, resumen = _contenido(
        alertas,
        dia_resumen,
        zonas_por_pozo,
        unidades,
        settings.web_url,
    )

    mensaje = EmailMessage()
    mensaje["Subject"] = f"CAPEX | Wellix | Resumen diario de alertas | {dia_resumen:%d/%m/%Y}"
    mensaje["From"] = settings.email_from
    mensaje["To"] = ", ".join(destinatarios)
    mensaje.set_content(texto, subtype="plain", charset="utf-8")
    mensaje.add_alternative(contenido_html, subtype="html", charset="utf-8")
    mensaje.get_payload()[-1].add_related(
        Path(__file__).with_name("capex_isotipo.png").read_bytes(),
        maintype="image",
        subtype="png",
        cid="<capex-isotipo>",
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as servidor:
        if settings.smtp_starttls:
            servidor.starttls(context=ssl.create_default_context())
        if settings.smtp_user:
            servidor.login(settings.smtp_user, settings.smtp_password)
        rechazados = servidor.send_message(mensaje)
        if rechazados:
            raise smtplib.SMTPRecipientsRefused(rechazados)

    log.info(
        "Resumen diario enviado para %s: %d alertas en %d pozos y %d zonas.",
        dia_resumen.strftime("%d/%m/%Y"),
        resumen["alertas"],
        resumen["pozos"],
        resumen["zonas"],
    )
    return resumen
