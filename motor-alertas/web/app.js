const mockAlerts = [
  {
    id: "ALT-000142",
    severity: "CRITICA",
    system: "PCP",
    state: "ACTIVA",
    title: "PCP: posible perdida de transmision",
    rule: "R07",
    window: "5 min",
    generated: "02:15",
    pumpType: "PCP · Bomba de cavidad progresiva",
    pumpLabel: "PCP · Cavidad progresiva",
    description: "Bomba PCP con caida simultanea de torque y frecuencia mayor a 20% dentro de la misma ventana.",
    action: ["Inspeccion mecanica", "Revisar transmision, variador y ultimo evento de parada comandada."],
    well: {
      name: "A-51",
      uwi: "AR-CH-DIA-A-51",
      area: "Diadema",
      field: "Diadema Argentina",
      battery: "Bateria Diadema 3",
      status: "Produciendo",
      lastComms: "02:14",
      system: "PCP",
      depth: "1.680 m",
      netOil: 18.6,
      map: [-67.719, -45.748]
    },
    telemetry: {
      threshold: 78,
      labels: ["Torque", "Frecuencia", "Corriente"],
      units: ["Nm", "Hz", "A"],
      series: {
        a: [82, 83, 81, 80, 79, 78, 77, 76, 74, 68, 61, 55, 48, 46],
        b: [76, 77, 77, 76, 75, 75, 74, 73, 72, 64, 58, 51, 46, 43],
        c: [59, 60, 59, 61, 60, 59, 60, 61, 59, 58, 56, 55, 54, 53]
      }
    },
    evidence: [
      ["Torque", "BAJA > 20%", "210.8 a 145.3, -31.1%"],
      ["Frecuencia", "BAJA > 20%", "42.0 a 28.5, -32.1%"]
    ],
    history: [
      ["Alertas previas", "2 eventos similares en los ultimos 7 dias: R05 el 22/09 23:40 y R07 el 21/09 03:15."],
      ["Ultima intervencion", "23/09 14:30 - ajuste de variador y revision de transmision. El pozo quedo estable durante 11 h."],
      ["Alerta actual", "Batch BATCH-20260923 evaluo R07 y detecto nueva caida conjunta de torque y frecuencia."]
    ],
  },
  {
    id: "ALT-000139",
    severity: "ALTA",
    system: "BES",
    state: "ACTIVA",
    title: "BES: corriente baja y presion sube",
    rule: "R08",
    window: "10 min",
    generated: "02:07",
    pumpType: "BES · Bombeo electrosumergible",
    pumpLabel: "BES · Electrosumergible",
    description: "Bomba BES con corriente en baja, presion de fondo en suba y frecuencia estable.",
    action: ["Verificar presion de linea", "Contrastar presion de fondo, tubing y frecuencia antes de escalar."],
    well: {
      name: "F-262",
      uwi: "AR-CH-DIA-F-262",
      area: "Diadema",
      field: "Diadema Norte",
      battery: "Bateria Diadema 1",
      status: "Produciendo",
      lastComms: "02:06",
      system: "BES",
      depth: "2.240 m",
      netOil: 24.3,
      map: [-67.704, -45.718]
    },
    telemetry: {
      threshold: 72,
      labels: ["Presion fondo", "Frecuencia", "Corriente"],
      units: ["kg/cm2", "Hz", "A"],
      series: {
        a: [48, 50, 52, 54, 56, 58, 63, 66, 71, 75, 79, 82, 86, 88],
        b: [68, 68, 68, 69, 68, 69, 69, 68, 69, 68, 69, 69, 68, 69],
        c: [84, 82, 80, 78, 74, 70, 67, 63, 59, 55, 51, 49, 46, 44]
      }
    },
    evidence: [
      ["Corriente", "BAJA > 15%", "82.0 a 63.4, -22.7%"],
      ["Presion fondo", "SUBE > 15%", "118 a 146, +23.7%"],
      ["Frecuencia", "ESTABLE < 2%", "variacion 1.1%"]
    ],
    history: [
      ["Alertas previas", "1 alerta por corriente baja en las ultimas 72 h; cerrada luego de estabilizar presion de linea."],
      ["Ultima intervencion", "24/09 09:10 - limpieza de filtro y verificacion de valvula en manifold."],
      ["Alerta actual", "La regla compuesta cumplio corriente baja, presion de fondo en suba y frecuencia estable."]
    ],
  },
  {
    id: "ALT-000132",
    severity: "ALTA",
    system: "AIB",
    state: "RECONOCIDA",
    title: "AIB: cargas bajan y vibracion sube",
    rule: "R18",
    window: "30 min",
    generated: "01:42",
    pumpType: "AIB · Bombeo mecanico",
    pumpLabel: "AIB · Bombeo mecanico",
    description: "AIB con caida de cargas y aumento de vibracion, compatible con alteracion mecanica.",
    action: ["Revisar carta dinamometrica", "Comparar carga maxima, carga minima, GPM y vibracion."],
    well: {
      name: "K-152",
      uwi: "AR-CH-DIA-K-152",
      area: "Diadema",
      field: "Diadema Oeste",
      battery: "Bateria Diadema 4",
      status: "Produciendo",
      lastComms: "01:41",
      system: "AIB",
      depth: "1.340 m",
      netOil: 12.8,
      map: [-67.753, -45.773]
    },
    telemetry: {
      threshold: 70,
      labels: ["Carga", "GPM", "Vibracion"],
      units: ["klbf", "gpm", "mm/s"],
      series: {
        a: [78, 78, 77, 76, 75, 73, 68, 61, 55, 48, 46, 43, 42, 41],
        b: [62, 62, 61, 62, 62, 61, 62, 62, 61, 62, 62, 61, 62, 62],
        c: [33, 34, 35, 36, 38, 40, 47, 55, 62, 70, 76, 83, 87, 90]
      }
    },
    evidence: [
      ["Carga maxima", "BAJA > 20%", "-28.4%"],
      ["Carga minima", "BAJA > 20%", "-24.1%"],
      ["Vibracion", "SUBE > 20%", "+44.7%"]
    ],
    history: [
      ["Alertas previas", "3 alertas mecanicas en 30 dias: dos por carga minima baja y una por vibracion alta."],
      ["Ultima intervencion", "20/09 16:20 - cambio de grampa y ajuste de carrera. Inspeccion de varillas pendiente."],
      ["Estado actual", "Reconocida a las 01:48; la ventana de vibracion coincide con caida brusca de cargas."]
    ],
  },
  {
    id: "ALT-000128",
    severity: "MEDIA",
    system: "PCP",
    state: "ACTIVA",
    title: "PCP: limitando por frecuencia",
    rule: "R05",
    window: "30 min",
    generated: "01:20",
    pumpType: "PCP · Bomba de cavidad progresiva",
    pumpLabel: "PCP · Cavidad progresiva",
    description: "Bomba PCP operando cerca del setpoint de frecuencia durante una ventana sostenida.",
    action: ["Revisar setpoint", "Confirmar si el limite operativo es esperado para este regimen."],
    well: {
      name: "I-133",
      uwi: "AR-CH-DIA-I-133",
      area: "Diadema",
      field: "Diadema Sur",
      battery: "Bateria Diadema 2",
      status: "Produciendo",
      lastComms: "01:19",
      system: "PCP",
      depth: "1.920 m",
      netOil: 21.5,
      map: [-67.682, -45.759]
    },
    telemetry: {
      threshold: 90,
      labels: ["Frecuencia", "Setpoint", "Corriente"],
      units: ["Hz", "Hz", "A"],
      series: {
        a: [72, 73, 72, 74, 75, 74, 76, 77, 78, 79, 81, 82, 83, 84],
        b: [86, 87, 88, 89, 90, 91, 91, 92, 92, 93, 93, 94, 94, 94],
        c: [58, 58, 59, 60, 60, 61, 61, 62, 63, 63, 64, 65, 65, 66]
      }
    },
    evidence: [
      ["Frecuencia", ">= 90% setpoint", "94% del setpoint"],
      ["Ventana", "SOSTENIDA", "30 min"]
    ],
    history: [
      ["Alertas previas", "Sin alertas criticas en 14 dias; 2 avisos de setpoint alto cerrados sin intervencion."],
      ["Ultima intervencion", "18/09 11:05 - ajuste de setpoint operativo y control de nivel dinamico."],
      ["Alerta actual", "Frecuencia sostenida cerca del limite; validar caudal y nivel dinamico antes de ajustar."]
    ],
  }
];

mockAlerts.forEach((alert) => {
  alert.pozoId = alert.well.uwi;
});

const WELLIX_ASSET_BASE = new URL(".", document.currentScript.src);
const API_BASE = (
  window.WELLIX_API_URL
  || window.VITE_API_URL
  || new URL("api", WELLIX_ASSET_BASE).pathname
).replace(/\/+$/, "");
const emailAlertParams = new URLSearchParams(window.location.search);
const emailAlertId = emailAlertParams.get("alerta");
const emailAlertDate = emailAlertParams.get("fecha");
const WELL_MAP_VIEWBOX = { x: 0, y: 0, width: 1200, height: 700 };
let alerts = [];
let wells = [];
let mapLoading = true;
let mapBoundaries = [];
let mapBoundaryError = null;
let wellMapViewBox = { ...WELL_MAP_VIEWBOX };
let wellMapDrag = null;
let selectedId = emailAlertId;
let selectedWellId = null;
let wellSummaryRequestId = 0;
let activeTab = "wells";
let returnToMap = false;
let catalogRules = [];
let rulesLoaded = false;
let rulesLoading = false;
let rulesError = null;
let systemFilter = "TODOS";
let severityFilter = "TODAS";
let stateFilter = "TODOS";
let showCommunicationAlerts = true;
let pumpTypeFilter = "";
let yacimientoFilter = "TODOS";
let chartExpanded = false;
const MAX_TELEMETRY_PERIOD_HOURS = 30 * 24;
const TELEMETRY_PREFETCH_CONCURRENCY = 3;
let telemetryPeriodHours = 24;
let pampaWells = [];
const telemetryCache = new Map();
const telemetryRequests = new Map();

function telemetryCacheKey(alertId) {
  return String(alertId);
}

const filterOptions = { type: [] };
const selectedTypes = new Set();
let typeFilterInitialized = false;

const pumpTypes = {
  PCP: ["PCP · Bomba de cavidad progresiva", "PCP · Cavidad progresiva"],
  BES: ["BES · Bombeo electrosumergible", "BES · Electrosumergible"],
  AIB: ["AIB · Bombeo mecanico", "AIB · Bombeo mecanico"]
};

function num(value) {
  if (value === null || value === undefined || value === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

function fmtNum(value, decimals = 2) {
  const n = num(value);
  return n === null ? "-" : n.toLocaleString("es-AR", { maximumFractionDigits: decimals });
}

function fmtTime(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("es-AR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function fmtDate(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("es-AR", { day: "2-digit", month: "2-digit", year: "numeric" });
}

function formatApiTimestamp(date) {
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
    + `T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

function fmtChartHour(timestamp, includeDate = false) {
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) return "";
  if (!includeDate) {
    return date.toLocaleTimeString("es-AR", { hour: "2-digit", minute: "2-digit", hour12: false });
  }
  const day = date.toLocaleDateString("es-AR", { day: "2-digit", month: "short" }).replace(/\./g, "");
  const hour = date.toLocaleTimeString("es-AR", { hour: "2-digit", hour12: false });
  return `${day} ${hour}h`;
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function evidenceRow(c, ruleId, system) {
  let observed;
  const pct = num(c.cambio_pct);
  const pctText = pct === null ? "" : `${pct > 0 ? "+" : ""}${fmtNum(pct, 1)}%`;
  const expected = String(c.esperado || "-");
  const percentMatch = expected.match(/[><≤≥]\s*([\d]+(?:[.,]\d+)?)\s*%/);
  const criterionPct = percentMatch ? num(percentMatch[1].replace(",", ".")) : null;
  const unit = system === "PCP" ? ({ V01: "Hz", V02: "Nm" }[c.id_variable] || "") : "";

  if (ruleId === "R14" && system === "PCP" && c.tipo_condicion === "DESVIACION"
      && num(c.valor_actual) !== null && num(c.valor_referencia) !== null && pct !== null) {
    const actual = num(c.valor_actual);
    const reference = num(c.valor_referencia);
    const threshold = criterionPct === null ? 10 : criterionPct;
    const sign = pct >= 0 ? 1 : -1;
    const boundary = reference * (1 + sign * threshold / 100);
    const distance = Math.abs(actual - boundary);
    const boundaryPosition = sign > 0 ? "Excede" : "Queda por debajo";
    return {
      idVariable: c.id_variable,
      type: c.tipo_condicion,
      variable: c.variable,
      condition: `Desvío >${fmtNum(threshold, 1)}% · 30 min`,
      comparison: `Promedio evaluado: ${fmtNum(actual)} ${unit}. Referencia previa (24 h): ${fmtNum(reference)} ${unit}.`,
      observed: pctText,
      result: `Umbral R14: ${fmtNum(boundary)} ${unit} (${sign > 0 ? "+" : "−"}${fmtNum(threshold, 1)}%). ${boundaryPosition} por ${fmtNum(distance)} ${unit}.`,
      referenceValue: reference,
      referenceThreshold: boundary,
      referencePct: sign * threshold,
      summary: `${pctText} vs. promedio previo de 24 h (umbral ${sign > 0 ? "+" : "−"}${fmtNum(threshold, 1)}%).`
    };
  }

  if (ruleId === "R14" && system === "PCP" && c.tipo_condicion === "ESTABILIDAD"
      && num(c.valor_min) !== null && num(c.valor_max) !== null && pct !== null) {
    const tolerance = criterionPct === null ? 2 : criterionPct;
    return {
      idVariable: c.id_variable,
      type: c.tipo_condicion,
      variable: c.variable,
      condition: `Variación ≤${fmtNum(tolerance, 1)}% · 30 min`,
      comparison: `Cálculo: (máx. − mín.) ÷ promedio de la ventana. Rango: ${fmtNum(c.valor_min)}–${fmtNum(c.valor_max)} ${unit}.`,
      observed: `${fmtNum(pct, 1)}%`,
      result: `Dentro del máximo de ${fmtNum(tolerance, 1)}%: estable.`,
      tolerancePct: tolerance
    };
  }

  if (num(c.valor_anterior) !== null && num(c.valor_actual) !== null) {
    observed = `${fmtNum(c.valor_anterior)} a ${fmtNum(c.valor_actual)}${pctText ? `, ${pctText}` : ""}`;
  } else if (num(c.ratio_setpoint) !== null) {
    observed = `${fmtNum(c.ratio_setpoint * 100, 1)}% del limite (${fmtNum(c.valor_actual)} / ${fmtNum(c.valor_setpoint)})`;
  } else if (num(c.minutos_sin_datos) !== null) {
    observed = `${fmtNum(c.minutos_sin_datos, 0)} min sin datos`;
  } else if (pct !== null) {
    observed = `variacion ${pctText}${num(c.valor_actual) !== null ? ` (valor ${fmtNum(c.valor_actual)})` : ""}`;
  } else {
    observed = fmtNum(c.valor_actual);
  }
  return {
    idVariable: c.id_variable,
    type: c.tipo_condicion,
    variable: c.variable,
    condition: expected,
    comparison: "",
    observed,
    result: ""
  };
}

function conditionSummary(ruleId, system, evidence) {
  if (ruleId !== "R14" || system !== "PCP") return "";
  const torque = evidence.find((item) => item.type === "DESVIACION");
  const frequency = evidence.find((item) => item.type === "ESTABILIDAD");
  if (!torque || !frequency) return "";
  return `R14 se activa si el torque se desvía más del ${fmtNum(Math.abs(torque.referencePct), 1)}% de su promedio previo de 24 h y la frecuencia permanece estable (variación ≤${fmtNum(frequency.tolerancePct, 1)}%) durante 30 min. En esta alerta: torque ${torque.observed}; frecuencia ${frequency.observed}.`;
}

function mapApiAlert(a, all) {
  const sys = a.sistema || "-";
  const pump = pumpTypes[sys] || [sys, sys];
  const attrs = (a.pozo && a.pozo.atributos) || {};
  const regla = a.regla || {};
  const alertDetails = a.condiciones_disparadas || {};
  const conds = alertDetails.condiciones || [];
  const evidence = conds.map((condition) => evidenceRow(condition, a.id_regla, sys));
  const telemetryEvidence = evidence.map((item, index) => ({
    idVariable: item.idVariable,
    value: num(conds[index].valor_actual),
    threshold: num(conds[index].valor_setpoint),
    reference: num(item.referenceValue),
    referenceThreshold: num(item.referenceThreshold),
    referencePct: num(item.referencePct)
  })).filter((item) => item.idVariable
    && (item.value !== null || item.threshold !== null || item.reference !== null));
  const lon = num(attrs.lon ?? attrs.longitud);
  const lat = num(attrs.lat ?? attrs.latitud);
  const variableLabel = a.id_variable && a.id_variable !== "TODAS" && conds[0] ? ` (${conds[0].variable})` : "";
  const history = all
    .filter((o) => o.id_pozo === a.id_pozo && o.id_alerta !== a.id_alerta)
    .slice(0, 3)
    .map((o) => [`Alerta ${o.id_regla}`, `${fmtTime(o.fecha_inicio_evento)} · ${o.severidad} · ${o.estado}`]);
  history.push(["Batch", `${a.id_ejecucion_batch} · version regla ${String(a.id_version_regla || "").slice(0, 10)}`]);
  if (a.reconocida_por || a.fecha_reconocimiento) {
    history.push(["Reconocida", `${a.reconocida_por || "-"} · ${fmtTime(a.fecha_reconocimiento)}`]);
  }
  if (a.notas_resolucion) history.push(["Resolucion", a.notas_resolucion]);
  return {
    id: a.id_alerta,
    pozoId: a.id_pozo,
    severity: a.severidad,
    system: sys,
    state: a.estado,
    title: `${sys}: ${regla.nombre || a.id_regla}${variableLabel}`,
    rule: a.id_regla,
    ruleName: regla.nombre || a.id_regla,
    window: regla.ventana || "-",
    generated: fmtTime(a.fecha_inicio_evento),
    eventTime: a.fecha_inicio_evento,
    eventWindow: [a.fecha_inicio_evento, a.fecha_fin_evento],
    pumpType: pump[0],
    pumpLabel: pump[1],
    description: regla.descripcion || "",
    action: [regla.categoria || "Accion sugerida", regla.accion_recomendada || "-"],
    well: {
      name: (a.pozo && a.pozo.nombre) || a.id_pozo,
      uwi: attrs.uwi || a.id_pozo,
      area: attrs.area || "-",
      cateo: attrs.cateo || "Sin cateo",
      field: attrs.yacimiento || "-",
      battery: attrs.bateria || "-",
      status: attrs.estado || "-",
      lastComms: fmtTime(a.fecha_fin_evento),
      system: sys,
      status: attrs.estado || "-",
      depth: attrs.profundidad || "-",
      grossOil: num(attrs.bruta_petroleo),
      netOil: num(attrs.neta_petroleo),
      lastControl: attrs.fecha_control || null,
      map: lon !== null && lat !== null ? [lon, lat] : null
    },
    telemetry: null,
    telemetryEvidence,
    telemetrySnapshotTime: alertDetails.instante_deteccion || a.fecha_inicio_evento || a.fecha_generacion,
    evidence,
    evidenceSummary: conditionSummary(a.id_regla, sys, evidence),
    history,
    fromApi: true
  };
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

async function loadWellMapBoundaries() {
  try {
    const data = await fetchJson(new URL("limites_cateos_diadema.geojson?v=22", WELLIX_ASSET_BASE));
    if (data.type !== "FeatureCollection" || !Array.isArray(data.features)) {
      throw new Error("El archivo de límites no tiene un FeatureCollection válido.");
    }
    const invalidFeature = data.features.find((feature) => {
      const rings = feature.geometry?.coordinates;
      return feature.type !== "Feature"
        || feature.geometry?.type !== "Polygon"
        || !["cateo", "other", "mine", "pampa"].includes(feature.properties?.kind)
        || !Array.isArray(rings)
        || !rings.length
        || rings.some((ring) => !Array.isArray(ring)
          || ring.length < 4
          || ring.some((point) => !Array.isArray(point)
            || !Number.isFinite(point[0])
            || !Number.isFinite(point[1])));
    });
    if (invalidFeature) {
      throw new Error(`Geometría inválida para ${invalidFeature.properties?.name || "un límite"}.`);
    }
    const excludedNames = new Set(["LA ARGENTINA", "LA ILUSION", "MINA RESERVA", "SINDICATO", "GEMELOS"]);
    mapBoundaries = data.features.filter((feature) =>
      !excludedNames.has(normalizeMapName(feature.properties.name))
    );
    mapBoundaryError = null;
    if (activeTab === "wells") renderWellMap();
  } catch (error) {
    mapBoundaryError = error;
    console.error("No se pudieron cargar los límites geográficos del mapa.", error);
    els.liveRegion.textContent = `No se pudieron cargar los límites geográficos: ${error.message}`;
    if (activeTab === "wells") renderWellMap();
  }
}

function mapApiWell(well) {
  const attrs = well.atributos || {};
  const lon = num(attrs.lon ?? attrs.longitud);
  const lat = num(attrs.lat ?? attrs.latitud);
  return {
    id: well.id_pozo,
    name: well.nombre || well.id_pozo,
    uwi: attrs.uwi || well.id_pozo,
    cateo: String(attrs.cateo || "").trim() || "Sin cateo",
    area: attrs.area || "-",
    field: attrs.yacimiento || "",
    system: normalizePumpType(well.sistema),
    status: attrs.estado || "-",
    grossOil: num(attrs.bruta_petroleo),
    netOil: num(attrs.neta_petroleo),
    lastControl: attrs.fecha_control || null,
    map: lon !== null && lat !== null ? [lon, lat] : null
  };
}

function normalizePumpType(value) {
  const system = String(value || "").trim().toUpperCase();
  if (!system || system === "-") return "SIN_CLASIFICAR";
  if (system === "BM" || system === "BME") return "AIB";
  if (system === "ECS") return "BES";
  return system;
}

function yacimientoKey(well) {
  const field = normalizeMapSearch(well.field || well.yacimiento || "");
  const area = normalizeMapSearch(well.area || "");
  if (field.includes("PAMPA") || field.includes("GUITARRA") || area.includes("PAMPA")) return "PAMPA";
  if (field.includes("DIADEMA") || area === "DA") return "DIADEMA";
  if (field.includes("KM") || area === "KM") return "KM20";
  return "OTROS";
}

function boundaryYacimientoKey(feature) {
  if (feature.properties?.kind === "pampa") return "PAMPA";
  if (feature.properties?.kind === "mine") return "KM20";
  return "DIADEMA";
}

function mapPampaWell(feature) {
  const properties = feature.properties || {};
  const [lon, lat] = feature.geometry.coordinates;
  const id = String(properties.id_pozo || properties.nombre || "").trim();
  return {
    id,
    name: String(properties.nombre || id),
    uwi: String(properties.uwi || id),
    cateo: String(properties.cateo || properties.yacimiento || "").trim() || "Sin cateo",
    area: properties.area || "-",
    field: String(properties.yacimiento || ""),
    system: normalizePumpType(properties.sistema),
    status: properties.estado || "-",
    grossOil: num(properties.bruta_petroleo),
    netOil: num(properties.neta_petroleo),
    lastControl: properties.fecha_control || null,
    map: num(lon) !== null && num(lat) !== null ? [num(lon), num(lat)] : null
  };
}

function wellsFromAlerts(items) {
  const unique = new Map();
  items.forEach((alert) => {
    if (unique.has(alert.pozoId)) return;
    unique.set(alert.pozoId, {
      id: alert.pozoId,
      name: alert.well.name,
      uwi: alert.well.uwi,
      cateo: alert.well.cateo || "Sin cateo",
      area: alert.well.area,
      field: alert.well.field || "",
      system: alert.system,
      status: alert.well.status,
      grossOil: alert.well.grossOil,
      netOil: alert.well.netOil,
      lastControl: alert.well.lastControl,
      map: alert.well.map
    });
  });
  return [...unique.values()];
}

async function loadPampaWells() {
  try {
    const data = await fetchJson(new URL("pozos_pampa.geojson?v=1", WELLIX_ASSET_BASE));
    if (data.type !== "FeatureCollection" || !Array.isArray(data.features)) {
      throw new Error("El archivo de pozos de Pampa no tiene un FeatureCollection válido.");
    }
    pampaWells = data.features.map((feature) => {
      if (feature.geometry?.type !== "Point" || !Array.isArray(feature.geometry.coordinates)) {
        throw new Error("El archivo de pozos de Pampa contiene una geometría inválida.");
      }
      const well = mapPampaWell(feature);
      if (!well.id || !well.map) throw new Error("El archivo de pozos de Pampa contiene un pozo sin ID o coordenadas.");
      return well;
    });
    if (activeTab === "wells") renderWellMap();
  } catch (error) {
    console.error("No se pudieron cargar los pozos de Pampa.", error);
    els.liveRegion.textContent = `No se pudieron cargar los pozos de Pampa: ${error.message}`;
    if (activeTab === "wells") renderWellMap();
  }
}

async function loadAlerts() {
  telemetryCache.clear();
  mapLoading = true;
  if (activeTab === "wells") renderWellMap();
  let wellsLoaded = false;
  const alertParams = new URLSearchParams({ limite: "5000" });
  if (els.alertPeriodFrom.value) {
    alertParams.set("desde", formatApiTimestamp(new Date(els.alertPeriodFrom.value)));
  }
  if (els.alertPeriodTo.value) {
    alertParams.set("hasta", formatApiTimestamp(new Date(els.alertPeriodTo.value)));
  }
  if (!els.alertPeriodFrom.value && !els.alertPeriodTo.value) alertParams.set("ultimas_horas", "48");
  const alertsPromise = fetchJson(`${API_BASE}/alertas?${alertParams}`).then((data) => {
    alerts = data.map((a) => mapApiAlert(a, data));
    updateTypeFilter();
    if (!alerts.some((alert) => alert.id === selectedId)) selectedId = alerts[0] ? alerts[0].id : null;
    if (activeTab === "wells") renderWellMap();
    void prefetchAlertTelemetry(alerts);
  }).catch((error) => {
    console.warn("No se pudieron cargar las alertas; se usaran los datos de ejemplo.", error);
    alerts = mockAlerts;
    updateTypeFilter();
    if (!alerts.some((alert) => alert.id === selectedId)) selectedId = alerts[0] ? alerts[0].id : null;
    if (activeTab === "wells") renderWellMap();
  });
  const wellsPromise = fetchJson(`${API_BASE}/pozos`).then((data) => {
    wells = data.map(mapApiWell);
    wellsLoaded = true;
    if (activeTab === "wells") renderWellMap();
  }).catch((error) => {
    console.warn("No se pudo cargar el listado completo de pozos.", error);
  });
  await Promise.all([alertsPromise, wellsPromise]);
  if (!wellsLoaded && !wells.length) {
    wells = wellsFromAlerts(alerts);
  }
  mapLoading = false;
  updateTypeFilter();
  if (!alerts.some((alert) => alert.id === selectedId)) selectedId = alerts[0] ? alerts[0].id : null;
  renderSidebarAlertList();
  if (emailAlertId) {
    const emailAlert = alerts.find((alert) => alert.id === emailAlertId);
    if (emailAlert) {
      if (isCommunicationAlert(emailAlert)) {
        showCommunicationAlerts = true;
        els.showCommunicationAlerts.checked = true;
      }
      selectWellOnAlerts(emailAlert.pozoId, emailAlert.id);
      return;
    }
    els.liveRegion.textContent = "No se encontró la alerta del enlace en el período consultado.";
  }
  render();
}

async function loadRules() {
  if (rulesLoaded || rulesLoading) return;
  rulesLoading = true;
  rulesError = null;
  renderRules();
  try {
    const data = await fetchJson(`${API_BASE}/reglas`);
    catalogRules = data;
    rulesLoaded = true;
  } catch (error) {
    rulesError = error;
    console.warn("No se pudieron cargar las reglas activas.", error);
  } finally {
    rulesLoading = false;
    if (activeTab === "rules") renderRules();
  }
}

function renderRules() {
  if (!els.rulesList) return;
  const activeCount = catalogRules.filter((rule) => rule.activa).length;
  els.rulesCount.textContent = rulesLoaded ? `${activeCount} activas · ${catalogRules.length} total` : "-";
  if (rulesLoading) {
    els.rulesStatus.textContent = "Cargando reglas activas...";
    els.rulesList.innerHTML = "";
    return;
  }
  if (rulesError) {
    els.rulesStatus.textContent = `No se pudieron cargar las reglas: ${rulesError.message}`;
    els.rulesList.innerHTML = "";
    return;
  }
  if (!rulesLoaded) {
    els.rulesStatus.textContent = "Seleccioná Reglas para cargar el listado.";
    els.rulesList.innerHTML = "";
    return;
  }
  if (!catalogRules.length) {
    els.rulesStatus.textContent = "No hay reglas cargadas.";
    els.rulesList.innerHTML = "";
    return;
  }
  els.rulesStatus.textContent = "Las reglas deshabilitadas se muestran, pero no se evalúan.";
  els.rulesList.innerHTML = catalogRules.map((rule) => {
    const severity = String(rule.severidad || "MEDIA").toUpperCase();
    const systems = (rule.sistemas_activos || []).join(", ") || "-";
    const active = Boolean(rule.activa);
    return `<tr>
      <td><strong>${escapeHtml(rule.id_regla)}</strong><span>${escapeHtml(rule.nombre || "-")}</span></td>
      <td>${escapeHtml(systems)}</td>
      <td>${escapeHtml(rule.condicion_texto || rule.descripcion || "-")}</td>
      <td>${escapeHtml(rule.ventana_texto || "-")}</td>
      <td><span class="status-pill ${severityClass(severity)}">${escapeHtml(severity)}</span></td>
      <td><span class="status-pill ${active ? "ok" : "inactive"}">${active ? "Activa" : "Deshabilitada"}</span></td>
    </tr>`;
  }).join("");
}

function buildTelemetry(payload) {
  const nonTelemetryIds = new Set(["CALIDAD", "MARCHA"]);
  const series = payload.series
    .filter((item) => !nonTelemetryIds.has(String(item.id_variable || "").toUpperCase()))
    .slice(0, 3);
  const keys = ["a", "b", "c"];
  const stamps = [...new Set(series.flatMap((s) => s.puntos.map((p) => p[0])))].sort();
  const valuesByKey = {};
  keys.forEach((key, i) => {
    const s = series[i];
    const byTime = new Map(s ? s.puntos : []);
    valuesByKey[key] = stamps.map((t) => (byTime.has(t) ? byTime.get(t) : null));
  });
  return {
    threshold: null,
    thresholds: {},
    variableIds: keys.map((_, i) => (series[i] ? series[i].id_variable : null)),
    labels: keys.map((_, i) => (series[i] ? series[i].nombre : "-")),
    units: keys.map((_, i) => (series[i] && series[i].unidad) || ""),
    series: valuesByKey,
    raw: valuesByKey,
    timestamps: stamps,
    window: payload.ventana_alerta || null
  };
}

function telemetryWithAlertThresholds(telemetry, alert) {
  const evidenceById = new Map((alert.telemetryEvidence || []).map((item) => [item.idVariable, item]));
  const thresholds = {};
  const references = {};
  const ruleThresholds = {};
  const referencePcts = {};
  ["a", "b", "c"].forEach((key, index) => {
    const id = telemetry.variableIds[index];
    const evidence = id ? evidenceById.get(id) : null;
    if (!evidence) return;
    if (evidence.threshold !== null) thresholds[key] = evidence.threshold;
    if (evidence.reference !== null) references[key] = evidence.reference;
    if (evidence.referenceThreshold !== null) ruleThresholds[key] = evidence.referenceThreshold;
    if (evidence.referencePct !== null) referencePcts[key] = evidence.referencePct;
  });
  return { ...telemetry, thresholds, references, ruleThresholds, referencePcts };
}

function telemetryWithAlertEvidence(telemetry, alert) {
  const snapshotTime = alert.telemetrySnapshotTime ? new Date(alert.telemetrySnapshotTime).getTime() : NaN;
  const sampleTimes = (telemetry.timestamps || []).map((timestamp) => new Date(timestamp).getTime());
  if (!Number.isFinite(snapshotTime) || !sampleTimes.length) return telemetry;
  const rangeStart = Math.min(...sampleTimes);
  const rangeEnd = Math.max(...sampleTimes);
  if (snapshotTime < rangeStart || snapshotTime > rangeEnd) return telemetry;

  const evidence = new Map((alert.telemetryEvidence || []).map((item) => [item.idVariable, item.value]));
  const keys = ["a", "b", "c"];
  const snapshot = keys.map((key, index) => {
    const id = telemetry.variableIds[index];
    return id ? num(evidence.get(id)) : null;
  });
  if (!snapshot.some((value) => value !== null)) return telemetry;

  const series = Object.fromEntries(keys.map((key, index) => [key, [snapshot[index]]]));
  return {
    ...telemetry,
    series,
    raw: series,
    timestamps: alert.telemetrySnapshotTime ? [alert.telemetrySnapshotTime] : null,
    window: null,
    snapshotOnly: true
  };
}

function formatTelemetryPeriod(hours) {
  if (hours < 24) return `${hours} ${hours === 1 ? "hora" : "horas"}`;
  if (hours % 24 === 0) {
    const days = hours / 24;
    return `${days} ${days === 1 ? "dia" : "dias"}`;
  }
  return `${hours} h`;
}

function telemetryForDisplay(telemetry) {
  const timestamps = telemetry && telemetry.timestamps;
  if (!Array.isArray(timestamps) || !timestamps.length || telemetry.snapshotOnly) return telemetry;
  const end = new Date(timestamps[timestamps.length - 1]).getTime();
  if (!Number.isFinite(end)) return telemetry;
  const start = end - telemetryPeriodHours * 60 * 60 * 1000;
  let firstIndex = timestamps.findIndex((timestamp) => new Date(timestamp).getTime() >= start);
  if (firstIndex < 0) firstIndex = timestamps.length - 1;
  const sliceSeries = (series) => Object.fromEntries(
    Object.entries(series || {}).map(([key, values]) => [key, values.slice(firstIndex)])
  );
  return {
    ...telemetry,
    timestamps: timestamps.slice(firstIndex),
    series: sliceSeries(telemetry.series),
    raw: sliceSeries(telemetry.raw || telemetry.series)
  };
}

function updateTelemetryRangeControl(telemetry) {
  els.telemetryRange.value = String(telemetryPeriodHours);
  els.telemetryRangeValue.textContent = formatTelemetryPeriod(telemetryPeriodHours);
  els.telemetryRange.setAttribute("aria-valuetext", formatTelemetryPeriod(telemetryPeriodHours));
  els.telemetryRange.disabled = !telemetry
    || !Array.isArray(telemetry.timestamps)
    || telemetry.timestamps.length < 2
    || telemetry.snapshotOnly;
}

async function ensureTelemetry(alert) {
  if (!alert || !alert.fromApi) return;
  const key = telemetryCacheKey(alert.id);
  if (telemetryCache.has(key)) {
    alert.telemetry = telemetryCache.get(key);
    return;
  }
  let request = telemetryRequests.get(key);
  try {
    if (!request) {
      if (alert.system === "PCP" && alert.rule === "R14") {
        const detection = new Date(alert.telemetrySnapshotTime || alert.eventTime);
        if (Number.isNaN(detection.getTime())) throw new Error("La alerta no tiene una fecha de detección válida.");
        const variableIds = [...new Set((alert.telemetryEvidence || [])
          .map((item) => item.idVariable)
          .filter(Boolean))];
        if (!variableIds.length) variableIds.push("V02", "V01");
        const params = new URLSearchParams({
          modo: "actual",
          rango: "30d",
          variables: variableIds.join(",")
        });
        request = fetchJson(`${API_BASE}/alertas/${encodeURIComponent(alert.id)}/telemetria?${params}`)
          .then((payload) => ({ ...buildTelemetry(payload), window: alert.eventWindow || null }));
      } else {
        const params = new URLSearchParams({ modo: "actual", rango: "30d" });
        if (alert.system === "PCP" && alert.rule === "R06") {
          params.set("variables", "V03,V02,V01");
        }
        request = fetchJson(`${API_BASE}/alertas/${encodeURIComponent(alert.id)}/telemetria?${params}`)
          .then((payload) => ({ ...buildTelemetry(payload), window: alert.eventWindow || null }));
      }
      telemetryRequests.set(key, request);
    }
    const telemetry = telemetryWithAlertThresholds(await request, alert);
    const hasSamples = Object.values(telemetry.series)
      .some((series) => series.some((value) => num(value) !== null));
    telemetryCache.set(key, hasSamples ? telemetry : telemetryWithAlertEvidence(telemetry, alert));
  } catch (error) {
    telemetryCache.delete(key);
    console.warn(`No se pudo cargar la telemetría de la alerta ${alert.id}.`, error);
  } finally {
    if (request && telemetryRequests.get(key) === request) telemetryRequests.delete(key);
  }
  alert.telemetry = telemetryCache.get(key);
  if (alert.id === selectedId) {
    setTelemetryLoading(false);
    renderSelected(alert);
    renderChart(alert);
  }
}

async function prefetchAlertTelemetry(alertsToPrefetch) {
  const pendingAlerts = [];
  const seen = new Set();
  for (const alert of alertsToPrefetch) {
    if (!alert?.fromApi) continue;
    const key = telemetryCacheKey(alert.id);
    if (seen.has(key) || telemetryCache.has(key) || telemetryRequests.has(key)) continue;
    seen.add(key);
    pendingAlerts.push(alert);
  }

  let nextIndex = 0;
  const worker = async () => {
    while (nextIndex < pendingAlerts.length) {
      const alert = pendingAlerts[nextIndex];
      nextIndex += 1;
      try {
        await ensureTelemetry(alert);
      } catch (error) {
        console.warn(`No se pudo precargar la telemetría de la alerta ${alert.id}.`, error);
      }
    }
  };
  const workerCount = Math.min(TELEMETRY_PREFETCH_CONCURRENCY, pendingAlerts.length);
  await Promise.all(Array.from({ length: workerCount }, () => worker()));
}

async function changeState(state) {
  const alert = alerts.find((a) => a.id === selectedId);
  if (!alert || !alert.fromApi) return;
  let notas = null;
  if (state === "RESUELTA" || state === "FALSO_POSITIVO") {
    notas = window.prompt("Notas de resolucion (opcional)") || null;
  }
  try {
    await fetchJson(`${API_BASE}/alertas/${encodeURIComponent(alert.id)}/estado`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estado: state, usuario: "web", notas })
    });
    await loadAlerts();
  } catch (error) {
    els.liveRegion.textContent = `No se pudo actualizar la alerta: ${error.message}`;
  }
}

const els = {
  list: document.querySelector("#alert-list"),
  systemFilter: document.querySelector("#system-filter"),
  severityFilter: document.querySelector("#severity-filter"),
  stateFilter: document.querySelector("#state-filter"),
  typeOptions: document.querySelector("#type-options"),
  typeSelectionCount: document.querySelector("#type-selection-count"),
  clearFilters: document.querySelector("#clear-filters"),
  alertCount: document.querySelector("#alert-count"),
  selectedWellNet: document.querySelector("#selected-well-net"),
  selectedSeverity: document.querySelector("#selected-severity"),
  selectedTitle: document.querySelector("#selected-title"),
  selectedDescription: document.querySelector("#selected-description"),
  selectedPump: document.querySelector("#selected-pump"),
  selectedNet: document.querySelector("#selected-net"),
  selectedRule: document.querySelector("#selected-rule"),
  selectedWindow: document.querySelector("#selected-window"),
  selectedState: document.querySelector("#selected-state"),
  selectedTime: document.querySelector("#selected-time"),
  actionTitle: document.querySelector("#selected-action-title"),
  actionBody: document.querySelector("#selected-action-body"),
  chartAxisHelp: document.querySelector("#chart-axis-help"),
  telemetryRange: document.querySelector("#telemetry-range"),
  telemetryRangeValue: document.querySelector("#telemetry-range-value"),
  legendA: document.querySelector("#legend-a"),
  legendB: document.querySelector("#legend-b"),
  legendC: document.querySelector("#legend-c"),
  telemetryPanel: document.querySelector(".telemetry-panel"),
  chart: document.querySelector("#telemetry-chart"),
  telemetryLoading: document.querySelector("#telemetry-loading"),
  chartTooltip: document.querySelector("#chart-tooltip"),
  legendThreshold: document.querySelector("#legend-threshold"),
  legendReference: document.querySelector("#legend-reference"),
  legendRuleThreshold: document.querySelector("#legend-rule-threshold"),
  legendGap: document.querySelector("#legend-gap"),
  chartExpand: document.querySelector("#chart-expand"),
  backToMap: document.querySelector("#back-to-well-map"),
  alertsView: document.querySelector("#alerts-view"),
  wellsView: document.querySelector("#wells-view"),
  aibView: document.querySelector("#aib-view"),
  pageTitle: document.querySelector("#page-title"),
  configurationView: document.querySelector("#configuration-view"),
  configurationFrame: document.querySelector("#configuration-frame"),
  simulationNotice: document.querySelector("#simulation-notice"),
  selectedWellFilter: document.querySelector("#selected-well-filter"),
  selectedWellFilterLabel: document.querySelector("#selected-well-filter-label"),
  clearSelectedWell: document.querySelector("#clear-selected-well"),
  alertPeriodForm: document.querySelector("#alert-period-form"),
  alertPeriodFrom: document.querySelector("#alert-period-from"),
  alertPeriodTo: document.querySelector("#alert-period-to"),
  alertPeriodError: document.querySelector("#alert-period-error"),
  pumpTypeFilter: document.querySelector("#pump-type-filter"),
  yacimientoFilterButtons: document.querySelector("#yacimiento-filter-buttons"),
  wellSearchFilter: document.querySelector("#well-map-search"),
  wellMap: document.querySelector("#well-map"),
  wellMapCount: document.querySelector("#well-map-count"),
  wellMapAlertCount: document.querySelector("#well-map-alert-count strong"),
  wellMapLoading: document.querySelector("#well-map-loading"),
  sidebarAlertList: document.querySelector("#sidebar-alert-list"),
  sidebarAlertCount: document.querySelector("#sidebar-alert-count"),
  showCommunicationAlerts: document.querySelector("#show-communication-alerts"),
  evidence: document.querySelector("#evidence-list"),
  evidenceCount: document.querySelector("#evidence-count"),
  evidenceSummary: document.querySelector("#evidence-summary"),
  actionList: document.querySelector("#action-list"),
  wellSystem: document.querySelector("#well-system"),
  wellName: document.querySelector("#well-name"),
  wellUwi: document.querySelector("#well-uwi"),
  wellGross: document.querySelector("#well-gross"),
  wellNet: document.querySelector("#well-net"),
  wellDetails: document.querySelector("#well-details"),
  wellDatabricksDetails: document.querySelector("#well-databricks-details"),
  wellDatabricksStatus: document.querySelector("#well-databricks-status"),
  wellDatabricksContent: document.querySelector("#well-databricks-content"),
  rulesView: document.querySelector("#rules-view"),
  rulesCount: document.querySelector("#rules-count"),
  rulesStatus: document.querySelector("#rules-status"),
  rulesList: document.querySelector("#rules-list"),
  liveRegion: document.querySelector("#live-region")
};

async function initializeDashboard() {
  let periodEnd = new Date();
  try {
    const health = await fetchJson(`${API_BASE}/salud`);
    const reference = new Date(health.fecha_referencia || health.hora);
    if (!Number.isNaN(reference.getTime())) periodEnd = reference;
    if (health.simulacion_activa) {
      const label = periodEnd.toLocaleString("es-AR", {
        year: "numeric", month: "2-digit", day: "2-digit",
        hour: "2-digit", minute: "2-digit"
      });
      els.simulationNotice.textContent = `Simulacion activa · corte de telemetria: ${label}`;
      els.simulationNotice.hidden = false;
    }
  } catch (error) {
    console.warn("No se pudo consultar la fecha de referencia de la API.", error);
  }
  const dateParts = /^(\d{4})-(\d{2})-(\d{2})$/.exec(emailAlertDate || "");
  const linkedDate = dateParts
    ? new Date(Number(dateParts[1]), Number(dateParts[2]) - 1, Number(dateParts[3]))
    : null;
  const validLinkedDate = linkedDate
    && linkedDate.getFullYear() === Number(dateParts[1])
    && linkedDate.getMonth() === Number(dateParts[2]) - 1
    && linkedDate.getDate() === Number(dateParts[3]);
  if (emailAlertId && validLinkedDate) {
    els.alertPeriodFrom.value = `${emailAlertDate}T00:00`;
    els.alertPeriodTo.value = `${emailAlertDate}T23:59`;
  } else {
    const periodStart = new Date(periodEnd.getTime() - 48 * 60 * 60 * 1000);
    els.alertPeriodFrom.value = formatApiTimestamp(periodStart).slice(0, 16);
    els.alertPeriodTo.value = formatApiTimestamp(periodEnd).slice(0, 16);
  }
  loadAlerts();
}

function setTelemetryLoading(loading) {
  els.telemetryLoading.hidden = !loading;
  els.chart.setAttribute("aria-busy", String(loading));
}

function severityClass(severity) {
  if (severity === "CRITICA") return "critical";
  if (severity === "ALTA") return "high";
  if (severity === "MEDIA") return "medium";
  return "ok";
}

function stateLabel(state) {
  if (state === "FALSO_POSITIVO") return "Falso positivo";
  return state.charAt(0) + state.slice(1).toLocaleLowerCase("es");
}

function withUnit(value, unit) {
  return `${value} ${unit}`;
}

function isCommunicationAlert(alert) {
  const alertText = normalizeMapName(`${alert.ruleName || ""} ${alert.title || ""}`);
  return String(alert.rule || "").toUpperCase() === "R03" || alertText.includes("SIN COMUNICACION");
}

function alertsVisibleInSidebar() {
  return alerts.filter((alert) => showCommunicationAlerts || !isCommunicationAlert(alert));
}

function filteredAlerts() {
  return alerts.filter((alert) => {
    const systemOk = systemFilter === "TODOS" || alert.system === systemFilter;
    const severityOk = severityFilter === "TODAS" || alert.severity === severityFilter;
    const stateOk = stateFilter === "TODOS" || alert.state === stateFilter;
    const wellOk = !selectedWellId || alert.pozoId === selectedWellId;
    const communicationOk = showCommunicationAlerts || !isCommunicationAlert(alert);
    return systemOk && severityOk && stateOk && wellOk && selectedTypes.has(alert.rule) && communicationOk;
  });
}

function renderTypeFilters() {
  const options = filterOptions.type;
  const container = els.typeOptions;
  container.replaceChildren();

  const allButton = document.createElement("button");
  allButton.type = "button";
  allButton.className = "type-filter-button type-filter-all";
  allButton.textContent = "Todos";
  allButton.disabled = options.length === 0;
  allButton.setAttribute("aria-pressed", String(options.length > 0 && selectedTypes.size === options.length));
  allButton.addEventListener("click", () => {
    selectedTypes.clear();
    options.forEach((option) => selectedTypes.add(option.value));
    renderTypeFilters();
    render();
  });
  container.appendChild(allButton);

  const noneButton = document.createElement("button");
  noneButton.type = "button";
  noneButton.className = "type-filter-button type-filter-all";
  noneButton.textContent = "Ninguno";
  noneButton.disabled = options.length === 0;
  noneButton.setAttribute("aria-pressed", String(options.length > 0 && selectedTypes.size === 0));
  noneButton.addEventListener("click", () => {
    selectedTypes.clear();
    renderTypeFilters();
    render();
  });
  container.appendChild(noneButton);

  if (!options.length) {
    const empty = document.createElement("span");
    empty.className = "type-filter-empty";
    empty.textContent = "No hay tipos disponibles";
    container.appendChild(empty);
  }

  options.forEach((option) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "type-filter-button";
    button.setAttribute("aria-pressed", String(selectedTypes.has(option.value)));
    const typeName = option.label.replace(`${option.value} · `, "");
    button.title = typeName;
    const name = document.createElement("span");
    name.className = "type-filter-name";
    name.textContent = typeName;
    button.appendChild(name);
    container.appendChild(button);

    button.addEventListener("click", () => {
      if (selectedTypes.has(option.value)) selectedTypes.delete(option.value);
      else selectedTypes.add(option.value);
      renderTypeFilters();
      render();
    });
  });
  const selectedCount = selectedTypes.size;
  if (options.length === 0) {
    els.typeSelectionCount.textContent = "Sin tipos disponibles";
  } else if (selectedCount === options.length) {
    els.typeSelectionCount.textContent = "Todos seleccionados";
  } else if (selectedCount === 0) {
    els.typeSelectionCount.textContent = "Ninguno seleccionado";
  } else {
    els.typeSelectionCount.textContent = `${selectedCount} de ${options.length} seleccionados`;
  }
}

function updateTypeFilter() {
  const types = new Map();
  alerts.forEach((alert) => {
    if (!alert.rule) return;
    const label = alert.ruleName || alert.title.replace(/^[^:]+:\s*/, "");
    if (!types.has(alert.rule)) types.set(alert.rule, label);
  });
  const oldOptions = filterOptions.type;
  const selectedAll = !typeFilterInitialized
    || (oldOptions.length > 0 && selectedTypes.size === oldOptions.length);
  filterOptions.type = [...types.entries()]
    .map(([value, name]) => ({ value, label: `${value} · ${name}` }))
    .sort((a, b) => a.label.localeCompare(b.label, "es", { sensitivity: "base" }));

  if (selectedAll) {
    selectedTypes.clear();
    filterOptions.type.forEach((option) => selectedTypes.add(option.value));
  } else {
    const available = new Set(filterOptions.type.map((option) => option.value));
    [...selectedTypes].forEach((value) => {
      if (!available.has(value)) selectedTypes.delete(value);
    });
  }
  typeFilterInitialized = true;
  renderTypeFilters();
}

function renderAlertList(items = filteredAlerts()) {
  if (!items.some((alert) => alert.id === selectedId)) selectedId = items[0]?.id || null;

  els.alertCount.textContent = `${items.length} ${items.length === 1 ? "alerta" : "alertas"}`;
  els.list.innerHTML = "";

  if (!items.length) {
    els.list.innerHTML = '<p class="meta">No hay alertas para los filtros seleccionados.</p>';
    return;
  }

  items.forEach((alert) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "alert-card";
    button.dataset.severityLevel = alert.severity;
    button.setAttribute("role", "option");
    button.setAttribute("aria-selected", String(alert.id === selectedId));
    button.innerHTML = `
      <span class="alert-card-head">
        <strong>${escapeHtml(alert.well.name)}</strong>
        <span class="status-pill ${severityClass(alert.severity)}">${alert.severity}</span>
      </span>
      <span class="alert-card-title">
        ${escapeHtml(alert.title)}
      </span>
      <span class="alert-card-footer">
        <span>${alert.rule} · ${alert.window}</span>
        <span>${stateLabel(alert.state)}</span>
        <time>${alert.generated}</time>
      </span>
    `;
    button.addEventListener("click", () => {
      selectedId = alert.id;
      if (activeTab === "wells") {
        returnToMap = true;
        activateTab("alerts");
      } else {
        render();
      }
    });
    els.list.appendChild(button);
  });
}

function renderSelected(alert) {
  const netOil = fmtNum(alert.well.netOil, 1);
  els.selectedWellNet.textContent = `${netOil} m3/d neta`;
  els.selectedSeverity.className = `status-pill ${severityClass(alert.severity)}`;
  els.selectedSeverity.textContent = alert.severity;
  els.selectedTitle.textContent = alert.title;
  els.selectedDescription.textContent = alert.description;
  els.selectedPump.textContent = alert.pumpType.split("·")[0].trim();
  els.selectedNet.textContent = `${netOil} m3/d`;
  els.selectedRule.textContent = alert.rule;
  els.selectedWindow.textContent = alert.window;
  els.selectedState.textContent = alert.state;
  els.selectedTime.textContent = alert.generated;
  els.actionTitle.textContent = alert.action[0];
  els.actionBody.textContent = alert.action[1];
  els.wellName.hidden = false;
  const includesRuleReference = alert.system === "PCP" && alert.rule === "R14";
  const eventTime = alert.telemetrySnapshotTime || alert.eventTime;
  const eventDate = eventTime ? new Date(eventTime) : null;
  const telemetryStart = eventDate && !Number.isNaN(eventDate.getTime())
    ? new Date(eventDate.getTime() - (includesRuleReference ? 26 : 2) * 60 * 60 * 1000)
    : null;

  const evidence = (alert.evidence || []).map((row) => (Array.isArray(row)
    ? { variable: row[0], condition: row[1], comparison: "", observed: row[2], result: "" }
    : row));
  els.evidenceCount.textContent = `${evidence.length} ${evidence.length === 1 ? "condición" : "condiciones"}`;
  els.evidenceSummary.textContent = alert.evidenceSummary || "";
  els.evidenceSummary.hidden = !alert.evidenceSummary;
  els.evidence.innerHTML = evidence.length
    ? evidence.map((row) => `
      <article class="condition-card">
        <div class="condition-variable">
          <span>Variable</span>
          <strong>${escapeHtml(row.variable || "-")}</strong>
        </div>
        <div class="condition-trigger">
          <span>Criterio y comparación</span>
          <strong>${escapeHtml(row.condition || "-")}</strong>
          ${row.comparison ? `<p>${escapeHtml(row.comparison)}</p>` : ""}
        </div>
        <div class="condition-observed">
          <span>Resultado observado</span>
          <strong>${escapeHtml(row.observed || "-")}</strong>
          ${row.result ? `<p>${escapeHtml(row.result)}</p>` : ""}
        </div>
      </article>
    `).join("")
    : '<p class="condition-empty">No se informaron condiciones para esta alerta.</p>';

  els.actionList.innerHTML = alert.history
    .map((item) => `<div class="action-item"><strong>${escapeHtml(item[0])}</strong><p>${escapeHtml(item[1])}</p></div>`)
    .join("");

  els.wellSystem.textContent = alert.system;
  els.wellName.textContent = alert.well.name;
  els.wellUwi.textContent = `UWI ${alert.well.uwi}`;
  els.wellGross.textContent = alert.well.grossOil === null ? "—" : `${fmtNum(alert.well.grossOil, 1)} m3/d`;
  els.wellNet.textContent = `${netOil} m3/d`;
  const details = [
    ["Area", alert.well.area],
    ["Yacimiento", alert.well.field],
    ["Bateria", alert.well.battery],
    ["Neta petroleo (ultimo control)", `${netOil} m3/d`],
    ["Fecha ultimo control", alert.well.lastControl ? fmtTime(alert.well.lastControl) : "—"],
    ["Bomba", alert.pumpType],
    ["Estado actual (SGP)", alert.well.status],
    ["Ultima comm.", alert.well.lastComms],
    ["Profundidad", alert.well.depth]
  ];

  els.wellDetails.innerHTML = details
    .map(([label, value]) => `<div><dt>${label}</dt><dd>${escapeHtml(value)}</dd></div>`)
    .join("");

  const wellId = String(alert.pozoId || "");
  if (els.wellDatabricksDetails.dataset.pozoId !== wellId) {
    wellSummaryRequestId += 1;
    els.wellDatabricksDetails.dataset.pozoId = wellId;
    els.wellDatabricksDetails.dataset.summaryState = "idle";
    els.wellDatabricksDetails.open = false;
    els.wellDatabricksStatus.textContent = "";
    els.wellDatabricksContent.replaceChildren();
  }
  els.wellDatabricksDetails.hidden = !alert.fromApi || !wellId;
  if (!els.wellDatabricksDetails.hidden
    && els.wellDatabricksDetails.dataset.summaryState === "idle") {
    void loadWellDatabricksSummary();
  }

  els.liveRegion.textContent = `Alerta seleccionada ${alert.id}, pozo ${alert.well.name}`;
}

function renderWellDatabricksSummary(data) {
  const pozo = data.pozo || {};
  const controles = Array.isArray(data.controles) ? data.controles : [];
  const operaciones = Array.isArray(data.operaciones_recientes) ? data.operaciones_recientes : [];
  const caudal = (value) => {
    const number = num(value);
    return number === null ? "—" : `${fmtNum(number, 1)} m3/d`;
  };
  const controlRows = controles.map((control) => `
    <tr>
      <td>${escapeHtml(fmtTime(control.fecha_control))}</td>
      <td>${escapeHtml(caudal(control.neta_m3_d))}</td>
      <td>${escapeHtml(caudal(control.bruta_m3_d))}</td>
    </tr>
  `).join("");
  const controlsMarkup = controlRows
    ? `
      <div class="well-summary-table-wrap">
        <table class="well-summary-table">
          <thead><tr><th>Fecha del control</th><th>Neta</th><th>Bruta</th></tr></thead>
          <tbody>${controlRows}</tbody>
        </table>
      </div>
    `
    : '<p class="well-summary-empty">No hay controles registrados.</p>';
  const operationsMarkup = operaciones.length
    ? operaciones.map((operation) => {
      const description = [operation.evento, operation.objetivo, operation.motivo]
        .filter(Boolean)
        .join(" · ");
      return `
        <article class="well-summary-operation">
          <div class="well-summary-operation-head">
            <strong>${escapeHtml(operation.tipo || "Operación")}</strong>
            <time>${escapeHtml(fmtDate(operation.fecha_inicio))}</time>
          </div>
          <span>${escapeHtml(operation.estado || "Estado no informado")}</span>
          ${description ? `<p>${escapeHtml(description)}</p>` : ""}
          ${operation.observaciones ? `<p class="well-summary-observation">${escapeHtml(operation.observaciones)}</p>` : ""}
        </article>
      `;
    }).join("")
    : '<p class="well-summary-empty">No hay operaciones o intervenciones registradas.</p>';

  els.wellDatabricksContent.innerHTML = `
    <section class="well-summary-section">
      <h3>Estado actual</h3>
      <p class="well-summary-state"><strong>${escapeHtml(pozo.estado || "Sin estado")}</strong>
        ${pozo.motivo_estado ? ` · ${escapeHtml(pozo.motivo_estado)}` : ""}
      </p>
    </section>
    <section class="well-summary-section">
      <h3>Controles reales</h3>
      ${controlsMarkup}
    </section>
    <section class="well-summary-section">
      <h3>Operaciones e intervenciones recientes</h3>
      <div class="well-summary-operations">${operationsMarkup}</div>
    </section>
  `;
}

async function loadWellDatabricksSummary() {
  const wellId = els.wellDatabricksDetails.dataset.pozoId;
  if (!wellId) return;
  const summaryState = els.wellDatabricksDetails.dataset.summaryState;
  if (summaryState === "loading" || summaryState === "loaded") return;
  const requestId = ++wellSummaryRequestId;
  els.wellDatabricksDetails.dataset.summaryState = "loading";
  els.wellDatabricksStatus.textContent = "Consultando Databricks...";
  els.wellDatabricksContent.replaceChildren();
  try {
    const data = await fetchJson(`${API_BASE}/pozos/${encodeURIComponent(wellId)}/resumen`);
    if (requestId !== wellSummaryRequestId || els.wellDatabricksDetails.dataset.pozoId !== wellId) return;
    renderWellDatabricksSummary(data);
    els.wellDatabricksDetails.dataset.summaryState = "loaded";
    els.wellDatabricksStatus.textContent = "Datos actualizados desde Databricks.";
  } catch (error) {
    if (requestId !== wellSummaryRequestId || els.wellDatabricksDetails.dataset.pozoId !== wellId) return;
    els.wellDatabricksDetails.dataset.summaryState = "error";
    els.wellDatabricksStatus.textContent = `No se pudieron consultar los datos: ${error.message}`;
  }
}

function renderChart(alert) {
  const svg = els.chart;
  const width = 900;
  let height = 360;
  const tel = telemetryForDisplay(alert.telemetry);
  const keys = ["a", "b", "c"];
  updateTelemetryRangeControl(alert.telemetry);
  if (!tel || !tel.series || !tel.series.a || tel.series.a.length < 1) {
    [els.legendA, els.legendB, els.legendC].forEach((legend) => {
      legend.hidden = false;
      legend.textContent = "-";
    });
    els.legendThreshold.hidden = true;
    els.legendReference.hidden = true;
    els.legendRuleThreshold.hidden = true;
    els.legendGap.hidden = true;
    els.chartTooltip.hidden = true;
    svg.onmousemove = null;
    svg.innerHTML = `<text x="${width / 2}" y="${height / 2}" text-anchor="middle" fill="currentColor" font-size="14">Sin telemetria para el rango seleccionado</text>`;
    return;
  }
  const data = tel.series;
  const raw = tel.raw || data;
  const variableIds = Array.isArray(tel.variableIds) ? tel.variableIds : [];
  const labels = tel.labels.map(escapeHtml);
  const units = tel.units.map(escapeHtml);
  const nonTelemetrySeries = new Set(["CALIDAD", "MARCHA"]);
  const isHiddenSeries = (index) => nonTelemetrySeries.has(
    String(variableIds[index] || "").toUpperCase()
  );
  const activeKeys = keys.filter((key, index) => !isHiddenSeries(index)
    && data[key].some((value) => num(value) !== null));
  const missingUnitLabels = activeKeys
    .map((key) => keys.indexOf(key))
    .filter((index) => !tel.units[index])
    .map((index) => tel.labels[index]);
  const axisHelp = missingUnitLabels.length
    ? `Series con escala independiente. El catalogo no informa unidades para: ${missingUnitLabels.join(", ")}.`
    : "Cada serie tiene escala independiente; la unidad aparece junto al nombre cuando esta disponible.";
  els.chartAxisHelp.textContent = axisHelp;
  if (!activeKeys.length) {
    [els.legendA, els.legendB, els.legendC].forEach((element, index) => {
      element.hidden = isHiddenSeries(index);
      element.textContent = "-";
    });
    els.legendThreshold.hidden = true;
    els.legendReference.hidden = true;
    els.legendRuleThreshold.hidden = true;
    els.legendGap.hidden = true;
    els.chartTooltip.hidden = true;
    svg.onmousemove = null;
    svg.innerHTML = `<text x="${width / 2}" y="${height / 2}" text-anchor="middle" fill="currentColor" font-size="14">Sin telemetria para el rango seleccionado</text>`;
    return;
  }
  height = activeKeys.length > 1 ? 450 : 360;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const margin = { left: 68, right: 24, top: 26, bottom: 40 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const stamps = tel.timestamps || null;
  const n = data.a.length;
  const times = stamps ? stamps.map((t) => new Date(t).getTime()) : null;
  const t0 = times ? times[0] : 0;
  const span = times ? Math.max(1, times[n - 1] - t0) : 1;
  const xt = (t) => n === 1
    ? margin.left + plotW / 2
    : margin.left + Math.min(1, Math.max(0, (t - t0) / span)) * plotW;
  const x = (index) => (n === 1
    ? margin.left + plotW / 2
    : times ? xt(times[index]) : margin.left + (index / (n - 1)) * plotW);
  const timeSpan = times ? Math.max(0, times[n - 1] - t0) : 0;
  const allSignalsMissingAt = (index) => activeKeys.every((key) => num(data[key][index]) === null);
  const collectMissingPeriods = (isMissing, key = null) => {
    const periods = [];
    let missingStart = null;
    for (let index = 0; index <= n; index += 1) {
      const missing = index < n && isMissing(index);
      if (missing && missingStart === null) missingStart = index;
      if (!missing && missingStart !== null) {
        const start = times[missingStart];
        const end = index < n ? times[index] : times[n - 1] + (times[n - 1] - times[n - 2]);
        if (end > start) periods.push({ start, end, duration: end - start, key });
        missingStart = null;
      }
    }
    return periods;
  };
  const missingPeriods = [];
  const partialMissingPeriods = [];
  if (times && n > 1) {
    missingPeriods.push(...collectMissingPeriods(allSignalsMissingAt));
    activeKeys.forEach((key) => {
      partialMissingPeriods.push(...collectMissingPeriods(
        (index) => num(data[key][index]) === null && !allSignalsMissingAt(index),
        key
      ));
    });
  }
  const formatGapDuration = (duration) => {
    const minutes = Math.round(duration / 60000);
    if (minutes >= 60) {
      const hours = minutes / 60;
      return `${fmtNum(hours, hours % 1 ? 1 : 0)} h`;
    }
    return `${minutes} min`;
  };
  const detectionTime = alert.telemetrySnapshotTime || alert.eventTime;
  const detectionTimestamp = detectionTime ? new Date(detectionTime).getTime() : NaN;
  const hasDetectionMarker = Boolean(times
    && Number.isFinite(detectionTimestamp)
    && detectionTimestamp >= times[0]
    && detectionTimestamp <= times[n - 1]);
  const detectionX = hasDetectionMarker ? xt(detectionTimestamp) : null;
  const spanHours = timeSpan / (60 * 60 * 1000);
  const tickInterval = spanHours > 72
    ? 24 * 60 * 60 * 1000
    : spanHours > 24
      ? 12 * 60 * 60 * 1000
      : spanHours > 12
        ? 4 * 60 * 60 * 1000
        : spanHours > 3
          ? 2 * 60 * 60 * 1000
          : 30 * 60 * 1000;
  const timeTicks = times ? [t0] : [];
  if (times) {
    const endTime = times[n - 1];
    const firstAlignedTick = Math.ceil(t0 / tickInterval) * tickInterval;
    for (let tick = firstAlignedTick; tick < endTime; tick += tickInterval) {
      if (tick - timeTicks[timeTicks.length - 1] > 60 * 1000) timeTicks.push(tick);
    }
    if (endTime - timeTicks[timeTicks.length - 1] > 60 * 1000) timeTicks.push(endTime);
  }
  const timeLabelIndexes = new Set();
  const minLabelSpacing = timeSpan > 24 * 60 * 60 * 1000 ? 96 : 56;
  if (timeTicks.length) {
    timeLabelIndexes.add(0);
    let lastLabelX = xt(timeTicks[0]);
    timeTicks.forEach((tick, index) => {
      if (index === 0) return;
      const tickX = xt(tick);
      if (index === timeTicks.length - 1) {
        for (const shownIndex of timeLabelIndexes) {
          if (tickX - xt(timeTicks[shownIndex]) < minLabelSpacing) timeLabelIndexes.delete(shownIndex);
        }
        timeLabelIndexes.add(index);
      } else if (tickX - lastLabelX >= minLabelSpacing) {
        timeLabelIndexes.add(index);
        lastLabelX = tickX;
      }
    });
  }
  const thresholds = { ...(tel.thresholds || {}) };
  if (num(tel.threshold) !== null && num(thresholds[activeKeys[0]]) === null) {
    thresholds[activeKeys[0]] = num(tel.threshold);
  }
  const references = { ...(tel.references || {}) };
  const ruleThresholds = { ...(tel.ruleThresholds || {}) };
  const referencePcts = { ...(tel.referencePcts || {}) };
  const hasThreshold = activeKeys.some((key) => num(thresholds[key]) !== null);
  const hasReference = activeKeys.some((key) => num(references[key]) !== null);
  const hasRuleThreshold = activeKeys.some((key) => num(ruleThresholds[key]) !== null);
  els.legendGap.hidden = missingPeriods.length + partialMissingPeriods.length === 0;
  els.legendThreshold.hidden = !hasThreshold;
  els.legendReference.hidden = !hasReference;
  els.legendRuleThreshold.hidden = !hasRuleThreshold;
  const panelGap = 8;
  const panelLabelHeight = 18;
  const panelHeight = (plotH - panelGap * (activeKeys.length - 1)) / activeKeys.length;
  const axes = {};
  activeKeys.forEach((key) => {
    const values = data[key].map(num).filter((value) => value !== null);
    [thresholds[key], references[key], ruleThresholds[key]].forEach((value) => {
      if (num(value) !== null) values.push(num(value));
    });
    let min = Math.min(...values);
    let max = Math.max(...values);
    const padding = max === min ? Math.abs(max) * 0.05 || 1 : (max - min) * 0.08;
    min -= padding;
    max += padding;
    const roughStep = (max - min) / 4;
    const magnitude = 10 ** Math.floor(Math.log10(roughStep));
    const normalizedStep = roughStep / magnitude;
    const step = (normalizedStep <= 1 ? 1 : normalizedStep <= 2 ? 2 : normalizedStep <= 5 ? 5 : 10) * magnitude;
    const tickDecimals = Math.min(4, Math.max(0, Math.ceil(-Math.log10(step)) + 1));
    const ticks = [];
    for (let tick = Math.ceil(min / step) * step; tick <= max + step * 1e-8; tick += step) {
      ticks.push(Number(tick.toPrecision(12)));
    }
    const panelIndex = activeKeys.indexOf(key);
    const panelTop = margin.top + panelIndex * (panelHeight + panelGap);
    const labelY = panelTop + 12;
    const top = panelTop + panelLabelHeight;
    const bottom = panelTop + panelHeight;
    const axisHeight = bottom - top;
    axes[key] = {
      min,
      max,
      ticks,
      tickDecimals,
      labelY,
      top,
      bottom,
      y: (value) => top + (1 - (value - min) / (max - min)) * axisHeight
    };
  });
  const gap = times ? Math.max(...times.slice(1).map((t, i) => t - times[i]).sort((a, b) => a - b).slice(0, 1), 0) * 3 : Infinity;
  const line = (key) => {
    const values = data[key];
    const axis = axes[key];
    let path = "";
    let pen = false;
    values.forEach((value, index) => {
      if (num(value) === null) {
        pen = false;
        return;
      }
      const jump = pen && times && times[index] - times[index - 1] > gap;
      path += `${pen && !jump ? "L" : "M"} ${x(index).toFixed(1)} ${axis.y(num(value)).toFixed(1)} `;
      pen = true;
    });
    return path.trim();
  };
  const fmtRaw = (value, unit) => (value === null || value === undefined ? "sin dato" : withUnit(fmtNum(value), unit));
  const dots = (key, cls, label, unit) => (n > 150 ? "" : data[key]
    .map((value, index) => (num(value) === null ? "" : `<circle cx="${x(index)}" cy="${axes[key].y(num(value))}" r="${index === n - 1 ? 4 : 2.5}" fill="currentColor" class="${cls}"><title>${label} ${fmtRaw(raw[key][index], unit)}</title></circle>`))
    .join(""));

  const legend = (i) => (tel.units[i] ? `${tel.labels[i]} (${tel.units[i]})` : tel.labels[i]);
  [els.legendA, els.legendB, els.legendC].forEach((element, index) => {
    element.hidden = isHiddenSeries(index);
    element.textContent = element.hidden ? "-" : legend(index);
  });
  const referenceKey = activeKeys.find((key) => num(references[key]) !== null);
  const ruleThresholdKey = activeKeys.find((key) => num(ruleThresholds[key]) !== null);
  if (referenceKey) {
    const index = keys.indexOf(referenceKey);
    els.legendReference.textContent = `Promedio previo 24 h: ${fmtNum(references[referenceKey])} ${tel.units[index] || ""}`.trim();
  }
  if (ruleThresholdKey) {
    const index = keys.indexOf(ruleThresholdKey);
    const pct = num(referencePcts[ruleThresholdKey]);
    const pctLabel = pct === null ? "" : ` (${pct > 0 ? "+" : ""}${fmtNum(pct, 1)}%)`;
    els.legendRuleThreshold.textContent = `Umbral R14${pctLabel}: ${fmtNum(ruleThresholds[ruleThresholdKey])} ${tel.units[index] || ""}`.trim();
  }

  let bandX = x(Math.max(0, n - 5));
  let bandW = x(n - 1) - bandX;
  let hasVisibleEventWindow = !tel.window;
  if (times && tel.window) {
    const ini = new Date(tel.window[0]).getTime();
    const fin = new Date(tel.window[1] || tel.window[0]).getTime();
    if (Number.isFinite(ini) && Number.isFinite(fin) && fin >= times[0] && ini <= times[n - 1]) {
      hasVisibleEventWindow = true;
      bandX = xt(Math.max(ini, times[0]));
      bandW = Math.max(4, xt(Math.min(fin, times[n - 1])) - bandX);
    }
  }
  const thresholdLines = activeKeys.map((key) => {
    const threshold = num(thresholds[key]);
    if (threshold === null) return "";
    const axis = axes[key];
    const y = axis.y(threshold);
    const unit = units[keys.indexOf(key)];
    const label = unit ? `Limite ${fmtNum(threshold)} ${unit}` : `Limite ${fmtNum(threshold)}`;
    return `
      <line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" class="threshold" stroke-width="2.4"></line>
      <text x="${width - margin.right - 8}" y="${Math.max(axis.top + 13, y - 7)}" text-anchor="end" fill="currentColor" font-size="11">${label}</text>
    `;
  }).join("");
  const referenceLines = activeKeys.map((key) => {
    const reference = num(references[key]);
    if (reference === null) return "";
    const axis = axes[key];
    const y = axis.y(reference);
    return `
      <line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" class="reference-line"></line>
    `;
  }).join("");
  const ruleThresholdLines = activeKeys.map((key) => {
    const threshold = num(ruleThresholds[key]);
    if (threshold === null) return "";
    const axis = axes[key];
    const y = axis.y(threshold);
    return `
      <line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" class="rule-threshold-line"></line>
    `;
  }).join("");
  const detectionMarker = hasDetectionMarker ? `
    ${activeKeys.map((key) => `<line x1="${detectionX}" y1="${axes[key].top}" x2="${detectionX}" y2="${axes[key].bottom}" class="alert-detection-marker"></line>`).join("")}
    <text x="${detectionX + (detectionX > width - margin.right - 120 ? -7 : 7)}" y="${height - margin.bottom - 8}" text-anchor="${detectionX > width - margin.right - 120 ? "end" : "start"}" class="alert-detection-label">Detección ${fmtChartHour(detectionTimestamp)}</text>
  ` : "";
  const leftLabel = stamps ? fmtTime(stamps[0]) : "inicio";
  const rightLabel = stamps ? fmtTime(stamps[n - 1]) : "ultimo dato";
  const panelBackgrounds = activeKeys.map((key) => {
    const axis = axes[key];
    const labelIndex = keys.indexOf(key);
    const unitLabel = units[labelIndex] ? ` (${units[labelIndex]})` : "";
    return `
      ${hasVisibleEventWindow ? `<rect x="${bandX}" y="${axis.top}" width="${bandW}" height="${axis.bottom - axis.top}" class="alert-band"></rect>` : ""}
      ${axis.ticks.map((tick) => `
        <line x1="${margin.left}" y1="${axis.y(tick)}" x2="${width - margin.right}" y2="${axis.y(tick)}" class="grid"></line>
        <text x="6" y="${axis.y(tick) + 4}" fill="currentColor" font-size="10">${fmtNum(tick, axis.tickDecimals)}</text>
      `).join("")}
      <text x="${margin.left + 8}" y="${axis.labelY}" fill="currentColor" font-size="11">${labels[labelIndex]}${unitLabel}</text>
      <line x1="${margin.left}" y1="${axis.top}" x2="${margin.left}" y2="${axis.bottom}" class="axis"></line>
      ${labelIndex > 0 ? `<line x1="${margin.left}" y1="${axis.top}" x2="${width - margin.right}" y2="${axis.top}" class="time-grid"></line>` : ""}
    `;
  }).join("");
  const renderMissingPeriod = ({ start, end, duration, key = null }) => {
    const bandX = xt(start);
    const bandW = Math.max(2, xt(end) - bandX);
    const bandAxes = key ? [axes[key]] : activeKeys.map((activeKey) => axes[activeKey]);
    const labelAxis = bandAxes[0];
    const keyLabel = key ? ` · ${labels[keys.indexOf(key)]}` : "";
    const label = `Sin telemetría${keyLabel} · ${formatGapDuration(duration)}`;
    return `
      ${bandAxes.map((axis) => `<rect x="${bandX}" y="${axis.top}" width="${bandW}" height="${axis.bottom - axis.top}" class="telemetry-gap-band"><title>${label} (${fmtChartHour(start)}–${fmtChartHour(end)})</title></rect>`).join("")}
      ${bandW >= 160 ? `<text x="${bandX + bandW / 2}" y="${labelAxis.top + 27}" text-anchor="middle" class="telemetry-gap-label">${label}</text>` : ""}
    `;
  };
  const missingPeriodBands = [...missingPeriods, ...partialMissingPeriods].map(renderMissingPeriod).join("");
  const paths = activeKeys.map((key) => `<path d="${line(key)}" fill="none" stroke-width="2.5" class="series-${key}"></path>${dots(key, `series-${key}`, labels[keys.indexOf(key)], units[keys.indexOf(key)])}`).join("");

  svg.innerHTML = `
    <title id="chart-title">Telemetria del pozo seleccionado</title>
    <desc id="chart-desc">${tel.snapshotOnly ? "Valores registrados al detectar la alerta, sin una serie temporal disponible en el rango." : "Valores reales de cada variable, con una escala vertical independiente y la ventana donde se disparo la alerta."}${missingPeriods.length ? " Los períodos sin datos de telemetría están sombreados." : ""}${hasReference ? " Incluye el promedio previo de 24 horas y el umbral de la regla cuando están disponibles." : ""}${hasDetectionMarker ? " La línea azul vertical marca el momento de detección." : ""}</desc>
    <defs>
      <pattern id="telemetry-gap-pattern" width="8" height="8" patternUnits="userSpaceOnUse">
        <rect width="8" height="8" class="telemetry-gap-fill"></rect>
        <path d="M-2 2L2-2M0 8L8 0M6 10L10 6" class="telemetry-gap-hatch"></path>
      </pattern>
    </defs>
    ${panelBackgrounds}
    ${missingPeriodBands}
    ${times ? timeTicks.map((tick, index) => {
      const tickX = xt(tick);
      const anchor = timeTicks.length === 1 ? "middle" : index === 0 ? "start" : index === timeTicks.length - 1 ? "end" : "middle";
      return `
        ${activeKeys.map((key) => `<line x1="${tickX}" y1="${axes[key].top}" x2="${tickX}" y2="${axes[key].bottom}" class="time-grid"></line>`).join("")}
        <line x1="${tickX}" y1="${height - margin.bottom}" x2="${tickX}" y2="${height - margin.bottom + 5}" class="axis"></line>
        ${timeLabelIndexes.has(index) ? `<text x="${tickX}" y="15" text-anchor="${anchor}" fill="currentColor" font-size="10">${fmtChartHour(tick, timeSpan > 24 * 60 * 60 * 1000)}</text>` : ""}
      `;
    }).join("") : ""}
    <line x1="${margin.left}" y1="${height - margin.bottom}" x2="${width - margin.right}" y2="${height - margin.bottom}" class="axis"></line>
    ${paths}
    ${thresholdLines}
    ${referenceLines}
    ${ruleThresholdLines}
    ${detectionMarker}
    ${!times ? `<text x="${margin.left}" y="${height - 12}" fill="currentColor" font-size="11">${leftLabel}</text>
    <text x="${width - margin.right}" y="${height - 12}" text-anchor="end" fill="currentColor" font-size="11">${rightLabel}</text>` : ""}
    ${tel.snapshotOnly || !hasVisibleEventWindow ? "" : `<text x="${width - margin.right - 8}" y="${height - 8}" text-anchor="end" fill="currentColor" font-size="10">ventana alerta</text>`}
    <line id="chart-hover-line" x1="${margin.left}" y1="${margin.top}" x2="${margin.left}" y2="${height - margin.bottom}" class="hover-line" hidden></line>
    <circle id="chart-hover-a" r="5" class="hover-dot series-a" hidden></circle>
    <circle id="chart-hover-b" r="5" class="hover-dot series-b" hidden></circle>
    <circle id="chart-hover-c" r="5" class="hover-dot series-c" hidden></circle>
    <rect x="${margin.left}" y="${margin.top}" width="${plotW}" height="${plotH}" class="chart-hit-area"></rect>
  `;

  const hoverLine = svg.querySelector("#chart-hover-line");
  const hoverDots = [
    svg.querySelector("#chart-hover-a"),
    svg.querySelector("#chart-hover-b"),
    svg.querySelector("#chart-hover-c")
  ];
  const hideTooltip = () => {
    els.chartTooltip.hidden = true;
    hoverLine.hidden = true;
    hoverDots.forEach((dot) => { dot.hidden = true; });
  };
  const showTooltip = (event) => {
    const matrix = svg.getScreenCTM();
    if (!matrix) return;
    const point = svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    const local = point.matrixTransform(matrix.inverse());
    const frac = (local.x - margin.left) / plotW;
    let index;
    if (times) {
      const target = t0 + frac * span;
      index = times.reduce((best, t, i) => (Math.abs(t - target) < Math.abs(times[best] - target) ? i : best), 0);
    } else {
      index = Math.min(n - 1, Math.max(0, Math.round(frac * (n - 1))));
    }
    const cx = x(index);
    const values = [data.a[index], data.b[index], data.c[index]];
    const rawValues = [raw.a[index], raw.b[index], raw.c[index]];

    hoverLine.hidden = false;
    hoverLine.setAttribute("x1", cx);
    hoverLine.setAttribute("x2", cx);
    hoverDots.forEach((dot, dotIndex) => {
      const v = values[dotIndex];
      const key = keys[dotIndex];
      dot.hidden = v === null || v === undefined || !axes[key];
      dot.setAttribute("cx", cx);
      if (!dot.hidden) dot.setAttribute("cy", axes[key].y(num(v)));
    });

    els.chartTooltip.hidden = false;
    const tooltipValues = activeKeys.map((key) => {
      const i = keys.indexOf(key);
      return `<span class="${["amber", "blue", "purple"][i]}">${labels[i]}: ${fmtRaw(rawValues[i], units[i])}</span>`;
    }).join("");
    const comparisonValues = activeKeys.flatMap((key) => {
      const i = keys.indexOf(key);
      const items = [];
      if (num(references[key]) !== null) {
        items.push(`<span class="reference">Promedio previo 24 h: ${fmtRaw(references[key], units[i])}</span>`);
      }
      if (num(ruleThresholds[key]) !== null) {
        items.push(`<span class="red">Umbral R14: ${fmtRaw(ruleThresholds[key], units[i])}</span>`);
      }
      return items;
    }).join("");
    els.chartTooltip.innerHTML = `
      <strong>${stamps ? fmtTime(stamps[index]) : `Punto ${index + 1}/${n}`}</strong>
      ${tooltipValues}
      ${comparisonValues}
      <span>Neta pozo: ${fmtNum(alert.well.netOil, 1)} m3/d</span>
    `;

    const panelRect = els.telemetryPanel.getBoundingClientRect();
    const tooltipX = event.clientX - panelRect.left + 14;
    const tooltipY = event.clientY - panelRect.top + 14;
    els.chartTooltip.style.left = `${Math.min(tooltipX, panelRect.width - 190)}px`;
    els.chartTooltip.style.top = `${Math.max(tooltipY, 58)}px`;
  };

  svg.onmousemove = showTooltip;
  svg.onmouseleave = hideTooltip;
  svg.ontouchmove = (event) => {
    if (event.touches[0]) showTooltip(event.touches[0]);
  };
  svg.ontouchend = hideTooltip;
}

function openAlertsForWell(id) {
  return alerts.filter((alert) =>
    alert.pozoId === id && ["ACTIVA", "RECONOCIDA"].includes(alert.state)
  );
}

function mapWellState(well) {
  const active = openAlertsForWell(well.id);
  if (active.some((alert) => ["CRITICA", "ALTA"].includes(alert.severity))) return "critical";
  if (active.some((alert) => alert.severity === "MEDIA")) return "medium";
  return "clear";
}

function createWellMapProjection(coordinates) {
  const width = 1200;
  const height = 700;
  const padding = 64;
  const projected = coordinates;
  const minX = Math.min(...projected.map(([x]) => x));
  const maxX = Math.max(...projected.map(([x]) => x));
  const minY = Math.min(...projected.map(([, y]) => y));
  const maxY = Math.max(...projected.map(([, y]) => y));
  const spanX = Math.max(maxX - minX, 0.001);
  const spanY = Math.max(maxY - minY, 0.001);
  const scale = Math.min((width - padding * 2) / spanX, (height - padding * 2) / spanY);
  const offsetX = (width - spanX * scale) / 2;
  const offsetY = (height - spanY * scale) / 2;

  return ([lon, lat]) => [
    offsetX + (lon - minX) * scale,
    height - offsetY - (lat - minY) * scale
  ];
}

function normalizeMapName(value) {
  return String(value || "")
    .trim()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleUpperCase("es");
}

function normalizeMapSearch(value) {
  return normalizeMapName(value).replace(/[^A-Z0-9]/g, "");
}

function getRingCentroid(ring) {
  const points = ring.slice(0, -1);
  let doubleArea = 0;
  let x = 0;
  let y = 0;
  points.forEach((point, index) => {
    const next = points[(index + 1) % points.length];
    const cross = point[0] * next[1] - next[0] * point[1];
    doubleArea += cross;
    x += (point[0] + next[0]) * cross;
    y += (point[1] + next[1]) * cross;
  });
  if (Math.abs(doubleArea) < 1e-12) {
    return points.reduce((center, point) => [center[0] + point[0] / points.length, center[1] + point[1] / points.length], [0, 0]);
  }
  return [x / (3 * doubleArea), y / (3 * doubleArea)];
}

function selectWellOnAlerts(id, preferredAlertId = null) {
  selectedWellId = id;
  returnToMap = true;
  systemFilter = "TODOS";
  severityFilter = "TODAS";
  stateFilter = "TODOS";
  els.systemFilter.value = systemFilter;
  els.severityFilter.value = severityFilter;
  els.stateFilter.value = stateFilter;
  selectedTypes.clear();
  filterOptions.type.forEach((option) => selectedTypes.add(option.value));

  const severityOrder = { CRITICA: 0, ALTA: 1, MEDIA: 2 };
  const matches = alerts.filter((alert) => alert.pozoId === id);
  const open = openAlertsForWell(id).sort((a, b) =>
    (severityOrder[a.severity] ?? 3) - (severityOrder[b.severity] ?? 3)
    || new Date(b.eventTime || 0) - new Date(a.eventTime || 0)
  );
  selectedId = matches.find((alert) => alert.id === preferredAlertId)?.id
    || open[0]?.id || matches[0]?.id || null;
  renderTypeFilters();
  activateTab("alerts");
}

function renderSidebarAlertList() {
  const severityOrder = { CRITICA: 0, ALTA: 1, MEDIA: 2 };
  const items = alertsVisibleInSidebar().sort((a, b) =>
    (severityOrder[a.severity] ?? 3) - (severityOrder[b.severity] ?? 3)
    || new Date(b.eventTime || 0) - new Date(a.eventTime || 0)
  );
  els.sidebarAlertCount.textContent = String(items.length);
  els.sidebarAlertList.replaceChildren();

  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "sidebar-alert-empty";
    empty.textContent = "No hay alertas en el período consultado.";
    els.sidebarAlertList.appendChild(empty);
    return;
  }

  items.forEach((alert) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `sidebar-alert-item ${severityClass(alert.severity)}`;
    button.setAttribute(
      "aria-label",
      `${alert.well.name}, ${alert.title}, severidad ${alert.severity}, estado ${stateLabel(alert.state || "-")}`
    );
    button.innerHTML = `
      <span class="sidebar-alert-item-head">
        <strong>${escapeHtml(alert.well.name)}</strong>
        <span class="status-pill ${severityClass(alert.severity)}">${escapeHtml(alert.severity)}</span>
      </span>
      <span class="sidebar-alert-item-title">${escapeHtml(alert.title)}</span>
      <span class="sidebar-alert-item-footer">${escapeHtml(alert.rule)} · ${escapeHtml(stateLabel(alert.state || "-"))}</span>
    `;
    button.addEventListener("click", () => selectWellOnAlerts(alert.pozoId, alert.id));
    els.sidebarAlertList.appendChild(button);
  });
}

function renderWellMap() {
  const pumpType = els.pumpTypeFilter.value;
  const search = normalizeMapSearch(els.wellSearchFilter.value);
  const visibleAlerts = alertsVisibleInSidebar();
  const visibleAlertWellIds = new Set(visibleAlerts.map((alert) => String(alert.pozoId)));
  const mapWellsById = new Map(pampaWells.map((well) => [String(well.id), well]));
  wells.forEach((well) => mapWellsById.set(String(well.id), well));
  wellsFromAlerts(visibleAlerts).forEach((well) => {
    const existing = mapWellsById.get(String(well.id));
    if (!existing || (!existing.map && well.map)) mapWellsById.set(String(well.id), well);
  });
  const filtered = [...mapWellsById.values()].filter((well) => {
    const hasVisibleAlert = visibleAlertWellIds.has(String(well.id));
    const matchesPumpType = !pumpType || normalizePumpType(well.system) === pumpType;
    const matchesYacimiento = yacimientoFilter === "TODOS" || yacimientoKey(well) === yacimientoFilter;
    const matchesSearch = !search || [well.name, well.id, well.uwi]
      .some((value) => normalizeMapSearch(value).includes(search));
    return hasVisibleAlert && matchesPumpType && matchesYacimiento && matchesSearch;
  });
  const located = filtered.filter((well) => well.map);
  const locatedWellIds = new Set(located.map((well) => String(well.id)));
  const mapAlerts = visibleAlerts.filter((alert) => locatedWellIds.has(String(alert.pozoId)));
  const openAlertCount = mapAlerts.filter((alert) => ["ACTIVA", "RECONOCIDA"].includes(alert.state)).length;
  const visibleBoundaries = mapBoundaries.filter((feature) =>
    yacimientoFilter === "TODOS" || boundaryYacimientoKey(feature) === yacimientoFilter
  );
  els.wellMapAlertCount.textContent = String(mapAlerts.length);
  const openAlertLabel = `${openAlertCount} ${openAlertCount === 1 ? "alerta abierta" : "alertas abiertas"}`;
  els.wellMapCount.textContent = `${openAlertLabel}${mapBoundaryError ? " · Mapa incompleto" : ""}`;
  els.wellMapLoading.hidden = !mapLoading;
  els.wellMap.setAttribute("aria-busy", String(mapLoading));
  els.wellMap.setAttribute(
    "viewBox",
    `${wellMapViewBox.x} ${wellMapViewBox.y} ${wellMapViewBox.width} ${wellMapViewBox.height}`
  );
  const annotationScale = wellMapViewBox.width / WELL_MAP_VIEWBOX.width;
  const showPampaLabels = wellMapViewBox.width < WELL_MAP_VIEWBOX.width * 0.5;

  const background = `
    <defs>
      <pattern id="well-map-grid" width="56" height="56" patternUnits="userSpaceOnUse">
        <path d="M 56 0 L 0 0 0 56" class="well-map-grid-line"></path>
      </pattern>
    </defs>
    <rect width="1200" height="700" class="well-map-background"></rect>
    <rect width="1200" height="700" fill="url(#well-map-grid)"></rect>
  `;
  const boundaryCoordinates = visibleBoundaries.flatMap((feature) =>
    feature.geometry.coordinates.flatMap((ring) => ring)
  );
  const coordinates = [...located.map((well) => well.map), ...boundaryCoordinates];
  if (!coordinates.length) {
    els.wellMap.innerHTML = `${background}
      <text x="600" y="350" text-anchor="middle" class="well-map-empty">
        ${filtered.length ? "No hay coordenadas disponibles para los pozos encontrados." : search ? "No hay pozos que coincidan con la búsqueda." : "No hay pozos que coincidan con los filtros seleccionados."}
      </text>`;
    return;
  }

  const project = createWellMapProjection(coordinates);
  const boundaries = visibleBoundaries.map((feature) => {
    const name = String(feature.properties.name || "Límite");
    const kind = feature.properties.kind;
    const path = feature.geometry.coordinates.map((ring) => ring.map((point, index) => {
      const [x, y] = project(point);
      return `${index ? "L" : "M"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    }).join(" ") + " Z").join(" ");
    const [labelX, labelY] = project(getRingCentroid(feature.geometry.coordinates[0]));
    const labelSize = (kind === "pampa" ? 10 : 12) * annotationScale;
    const showBoundaryLabel = kind !== "mine" && kind !== "cateo" && (kind !== "pampa" || showPampaLabels);
    const label = showBoundaryLabel
      ? `<text x="${labelX.toFixed(1)}" y="${labelY.toFixed(1)}" class="well-map-boundary-label ${kind}" style="font-size:${labelSize.toFixed(2)}px">${escapeHtml(name)}</text>`
      : "";
    return `
      <g class="well-map-boundary-group ${kind}">
        <path class="well-map-boundary ${kind}" d="${path}" fill-rule="evenodd">
          <title>${escapeHtml(name)}</title>
        </path>
        ${label}
      </g>
    `;
  }).join("");
  const markerPoints = located.map((well) => {
    const [x, y] = project(well.map);
    return { id: String(well.id), x, y };
  });
  const labelBoxes = [];
  const labelDirections = [
    { dx: 11, dy: -10, anchor: "start" },
    { dx: 11, dy: 18, anchor: "start" },
    { dx: -11, dy: -10, anchor: "end" },
    { dx: -11, dy: 18, anchor: "end" },
    { dx: 0, dy: -16, anchor: "middle" },
    { dx: 0, dy: 24, anchor: "middle" },
  ];
  const placeWellLabel = (well, cx, cy) => {
    const fontSize = 13 * annotationScale;
    const textWidth = Math.max(fontSize * 1.5, well.name.length * fontSize * 0.62);
    const textHeight = fontSize * 1.25;
    const gap = 4 * annotationScale;
    for (const spread of [1, 1.5, 2, 2.5]) {
      for (const direction of labelDirections) {
        const x = cx + direction.dx * annotationScale * spread;
        const y = cy + direction.dy * annotationScale * spread;
        const left = direction.anchor === "end" ? x - textWidth
          : direction.anchor === "middle" ? x - textWidth / 2
            : x;
        const box = { left, right: left + textWidth, top: y - fontSize, bottom: y + textHeight * 0.2 };
        const insideMap = box.left >= 0 && box.right <= 1200 && box.top >= 0 && box.bottom <= 700;
        const overlapsLabel = labelBoxes.some((placed) =>
          box.left < placed.right + gap && box.right + gap > placed.left
          && box.top < placed.bottom + gap && box.bottom + gap > placed.top
        );
        const markerRadius = 9 * annotationScale;
        const overlapsMarker = markerPoints.some((marker) =>
          marker.id !== String(well.id)
          && marker.x + markerRadius > box.left && marker.x - markerRadius < box.right
          && marker.y + markerRadius > box.top && marker.y - markerRadius < box.bottom
        );
        if (insideMap && !overlapsLabel && !overlapsMarker) {
          labelBoxes.push(box);
          return { x, y, anchor: direction.anchor, fontSize };
        }
      }
    }

    const direction = labelDirections[0];
    const x = cx + direction.dx * annotationScale;
    const y = cy + direction.dy * annotationScale;
    const left = direction.anchor === "end" ? x - textWidth
      : direction.anchor === "middle" ? x - textWidth / 2
        : x;
    labelBoxes.push({ left, right: left + textWidth, top: y - fontSize, bottom: y + textHeight * 0.2 });
    return { x, y, anchor: direction.anchor, fontSize };
  };
  const markers = located.map((well) => {
    const [cx, cy] = project(well.map);
    const state = mapWellState(well);
    const currentAlerts = openAlertsForWell(well.id);
    const alertText = currentAlerts.length
      ? currentAlerts.map((alert) => `${alert.ruleName || alert.title || alert.rule} · ${alert.severity}`).join("\n")
      : "Sin alerta abierta";
    const [longitude, latitude] = well.map;
    const description = `Pozo: ${well.name}\nLatitud: ${fmtNum(latitude, 6)}\nLongitud: ${fmtNum(longitude, 6)}\n${alertText}`;
    const selected = well.id === selectedWellId;
    const labelPosition = placeWellLabel(well, cx, cy);
    const label = `<text x="${labelPosition.x.toFixed(1)}" y="${labelPosition.y.toFixed(1)}" text-anchor="${labelPosition.anchor}" class="well-map-label" style="font-size:${labelPosition.fontSize.toFixed(2)}px">${escapeHtml(well.name)}</text>`;
    return `
      <g class="well-map-marker ${state} ${selected ? "selected" : ""}" data-well-id="${escapeHtml(well.id)}"
         tabindex="0" role="button" aria-label="${escapeHtml(description)}">
        <title>${escapeHtml(description)}</title>
        <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(13 * annotationScale).toFixed(2)}" class="well-map-hit"></circle>
        <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(7 * annotationScale).toFixed(2)}" class="well-map-dot"></circle>
        ${label}
      </g>
    `;
  }).join("");

  els.wellMap.innerHTML = `
    <title>Mapa de pozos</title>
    <desc>Pozo rojo: alerta alta o critica; amarillo: alerta media; verde: sin alerta abierta. Selecciona un pozo para ver sus alertas.</desc>
    ${background}
    ${boundaries}
    ${markers}
    ${located.length ? "" : `<text x="600" y="680" text-anchor="middle" class="well-map-empty">${filtered.length ? "No hay pozos georreferenciados para los filtros seleccionados." : search ? "No hay pozos que coincidan con la búsqueda y el tipo de bomba seleccionado." : "No hay pozos que coincidan con los filtros seleccionados."}</text>`}
  `;
  els.wellMap.querySelectorAll("[data-well-id]").forEach((marker) => {
    const select = () => selectWellOnAlerts(marker.getAttribute("data-well-id"));
    marker.addEventListener("click", select);
    marker.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        select();
      }
    });
  });
}

function setWellMapViewBox(viewBox) {
  wellMapViewBox = viewBox;
  els.wellMap.setAttribute(
    "viewBox",
    `${viewBox.x} ${viewBox.y} ${viewBox.width} ${viewBox.height}`
  );
}

function resetWellMapZoom() {
  setWellMapViewBox({ ...WELL_MAP_VIEWBOX });
  renderWellMap();
}

function zoomWellMap(factor, anchor) {
  const current = wellMapViewBox;
  const width = Math.min(
    WELL_MAP_VIEWBOX.width,
    Math.max(WELL_MAP_VIEWBOX.width / 10, current.width * factor)
  );
  const height = width * WELL_MAP_VIEWBOX.height / WELL_MAP_VIEWBOX.width;
  const center = anchor || {
    x: current.x + current.width / 2,
    y: current.y + current.height / 2
  };
  const xRatio = (center.x - current.x) / current.width;
  const yRatio = (center.y - current.y) / current.height;
  const x = Math.min(WELL_MAP_VIEWBOX.width - width, Math.max(0, center.x - xRatio * width));
  const y = Math.min(WELL_MAP_VIEWBOX.height - height, Math.max(0, center.y - yRatio * height));
  setWellMapViewBox({ x, y, width, height });
  renderWellMap();
}

function wellMapPointFromPointer(event) {
  const matrix = els.wellMap.getScreenCTM();
  if (!matrix) return null;
  const point = els.wellMap.createSVGPoint();
  point.x = event.clientX;
  point.y = event.clientY;
  return point.matrixTransform(matrix.inverse());
}

function activateTab(tab) {
  activeTab = tab;
  const isWells = tab === "wells";
  const isAlerts = tab === "alerts";
  const isAib = tab === "aib";
  const isRules = tab === "rules";
  const isConfiguration = tab === "configuration";
  els.backToMap.hidden = !(tab === "alerts" && returnToMap);
  els.alertsView.hidden = !isAlerts;
  els.wellsView.hidden = !isWells;
  els.aibView.hidden = !isAib;
  els.rulesView.hidden = !isRules;
  els.configurationView.hidden = !isConfiguration;
  els.pageTitle.textContent = isWells
    ? "Mapa de pozos"
    : isAib
      ? "Bombas AIB"
      : isRules
        ? "Reglas"
        : isConfiguration
          ? "Configuración"
          : "Alertas de pozos";
  document.querySelectorAll("[data-app-tab]").forEach((link) => {
    const active = link.dataset.appTab === tab;
    link.classList.toggle("active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (isAib) {
    window.WellixAib.activate();
    return;
  }
  if (isConfiguration) {
    if (!els.configurationFrame.dataset.loaded) {
      els.configurationFrame.src = els.configurationFrame.dataset.src;
      els.configurationFrame.dataset.loaded = "true";
    }
    return;
  }
  if (isRules) {
    renderRules();
    if (!rulesLoaded) loadRules();
  } else render();
}

function render() {
  if (activeTab === "aib" || activeTab === "configuration") return;
  if (activeTab === "wells") {
    renderWellMap();
    renderAlertList(filteredAlerts());
    return;
  }
  if (activeTab === "rules") {
    renderRules();
    return;
  }
  const items = filteredAlerts();
  renderAlertList(items);
  const selectedWell = wells.find((well) => well.id === selectedWellId);
  els.selectedWellFilter.hidden = !selectedWellId;
  els.selectedWellFilterLabel.textContent = selectedWell
    ? `Pozo seleccionado: ${selectedWell.name}`
    : "";
  const current = items.find((alert) => alert.id === selectedId) || items[0] || null;
  document.querySelectorAll("[data-set-state]").forEach((button) => {
    button.disabled = !current || !current.fromApi || current.state === button.dataset.setState;
  });
  if (!current) {
    selectedId = null;
    updateTelemetryRangeControl(null);
    setTelemetryLoading(false);
    els.wellName.hidden = !selectedWell;
    els.selectedWellNet.textContent = "-";
    els.selectedSeverity.className = "status-pill";
    els.selectedSeverity.textContent = "-";
    els.selectedTitle.textContent = selectedWell
      ? `No hay alertas para ${selectedWell.name} con estos filtros`
      : "No hay alertas para estos filtros";
    els.selectedDescription.textContent = "";
    els.selectedPump.textContent = "-";
    els.selectedNet.textContent = "-";
    els.selectedRule.textContent = "-";
    els.selectedWindow.textContent = "-";
    els.selectedState.textContent = "-";
    els.selectedTime.textContent = "-";
    els.actionTitle.textContent = "-";
    els.actionBody.textContent = "-";
    els.chart.innerHTML = "";
    els.evidence.innerHTML = "";
    els.actionList.innerHTML = "";
    els.wellSystem.textContent = "-";
    if (selectedWell) els.wellSystem.textContent = selectedWell.system || "-";
    els.wellName.textContent = selectedWell?.name || "-";
    els.wellUwi.textContent = selectedWell ? `UWI ${selectedWell.uwi}` : "-";
    els.wellGross.textContent = selectedWell?.grossOil === null || selectedWell?.grossOil === undefined
      ? "—"
      : `${fmtNum(selectedWell.grossOil, 1)} m3/d`;
    els.wellNet.textContent = selectedWell?.netOil === null || selectedWell?.netOil === undefined
      ? "—"
      : `${fmtNum(selectedWell.netOil, 1)} m3/d`;
    els.wellDetails.innerHTML = selectedWell
      ? [
          ["Cateo", selectedWell.cateo || "Sin cateo"],
          ["Estado actual (SGP)", selectedWell.status || "-"],
          ["Fecha ultimo control", selectedWell.lastControl ? fmtTime(selectedWell.lastControl) : "—"]
        ].map(([label, value]) => `<div><dt>${label}</dt><dd>${escapeHtml(value)}</dd></div>`).join("")
      : "";
    if (activeTab === "wells") renderWellMap();
    return;
  }
  if (current.fromApi) {
    const key = telemetryCacheKey(current.id);
    const cached = telemetryCache.has(key);
    current.telemetry = cached ? telemetryCache.get(key) : null;
    current.telemetryLoading = !cached;
    setTelemetryLoading(current.telemetryLoading);
  } else {
    setTelemetryLoading(false);
  }
  renderSelected(current);
  renderChart(current);
  if (activeTab === "wells") renderWellMap();
  if (activeTab === "alerts" && current.fromApi && !telemetryCache.has(telemetryCacheKey(current.id))) {
    ensureTelemetry(current);
  }
}

function updateChartExpandButton() {
  const label = chartExpanded ? "Cerrar gráfico ampliado" : "Ampliar gráfico";
  els.chartExpand.setAttribute("aria-label", label);
  els.chartExpand.title = label;
}

document.querySelectorAll("[data-set-state]").forEach((button) => {
  button.addEventListener("click", () => changeState(button.dataset.setState));
});

document.querySelectorAll("[data-app-tab]").forEach((link) => {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    returnToMap = false;
    activateTab(link.dataset.appTab);
  });
});

els.backToMap.addEventListener("click", () => {
  returnToMap = false;
  activateTab("wells");
});

els.wellDatabricksDetails.addEventListener("toggle", () => {
  if (els.wellDatabricksDetails.open) loadWellDatabricksSummary();
});

els.pumpTypeFilter.addEventListener("change", resetWellMapZoom);
els.yacimientoFilterButtons.addEventListener("click", (event) => {
  const button = event.target.closest("[data-yacimiento-filter]");
  if (!button) return;
  yacimientoFilter = button.dataset.yacimientoFilter;
  els.yacimientoFilterButtons.querySelectorAll("[data-yacimiento-filter]").forEach((option) => {
    option.setAttribute("aria-pressed", String(option === button));
  });
  resetWellMapZoom();
});
els.wellSearchFilter.addEventListener("input", resetWellMapZoom);
els.wellMap.addEventListener("wheel", (event) => {
  if (Math.abs(event.deltaY) < Math.abs(event.deltaX)) return;
  event.preventDefault();
  const anchor = wellMapPointFromPointer(event);
  const delta = Math.min(Math.abs(event.deltaY), 200);
  const factor = Math.exp(Math.sign(event.deltaY) * delta * 0.0015);
  zoomWellMap(factor, anchor);
}, { passive: false });

els.wellMap.addEventListener("pointerdown", (event) => {
  if (event.button !== 0 || event.target.closest("[data-well-id]")) return;
  wellMapDrag = {
    pointerId: event.pointerId,
    clientX: event.clientX,
    clientY: event.clientY,
    viewBox: { ...wellMapViewBox }
  };
  els.wellMap.setPointerCapture(event.pointerId);
  els.wellMap.classList.add("is-panning");
  event.preventDefault();
});

els.wellMap.addEventListener("pointermove", (event) => {
  if (!wellMapDrag || event.pointerId !== wellMapDrag.pointerId) return;
  const rect = els.wellMap.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const start = wellMapDrag;
  const x = Math.min(
    WELL_MAP_VIEWBOX.width - start.viewBox.width,
    Math.max(0, start.viewBox.x - (event.clientX - start.clientX) * start.viewBox.width / rect.width)
  );
  const y = Math.min(
    WELL_MAP_VIEWBOX.height - start.viewBox.height,
    Math.max(0, start.viewBox.y - (event.clientY - start.clientY) * start.viewBox.height / rect.height)
  );
  setWellMapViewBox({ ...start.viewBox, x, y });
  renderWellMap();
});

function finishWellMapDrag(event) {
  if (!wellMapDrag || event.pointerId !== wellMapDrag.pointerId) return;
  wellMapDrag = null;
  els.wellMap.classList.remove("is-panning");
  if (els.wellMap.hasPointerCapture(event.pointerId)) {
    els.wellMap.releasePointerCapture(event.pointerId);
  }
}

els.wellMap.addEventListener("pointerup", finishWellMapDrag);
els.wellMap.addEventListener("pointercancel", finishWellMapDrag);

els.clearSelectedWell.addEventListener("click", () => {
  selectedWellId = null;
  render();
});

els.alertPeriodForm.addEventListener("submit", (event) => {
  event.preventDefault();
  els.alertPeriodError.textContent = "";
  const desde = new Date(els.alertPeriodFrom.value);
  const hasta = new Date(els.alertPeriodTo.value);
  if (!els.alertPeriodFrom.value || !els.alertPeriodTo.value || Number.isNaN(desde.getTime()) || Number.isNaN(hasta.getTime())) {
    els.alertPeriodError.textContent = "Seleccioná una fecha y hora de inicio y de fin.";
    return;
  }
  if (desde > hasta) {
    els.alertPeriodError.textContent = "El inicio debe ser anterior al final.";
    return;
  }
  loadAlerts();
});

els.chartExpand.addEventListener("click", () => {
  chartExpanded = !chartExpanded;
  els.telemetryPanel.classList.toggle("is-expanded", chartExpanded);
  els.chartExpand.setAttribute("aria-expanded", String(chartExpanded));
  updateChartExpandButton();
});

els.telemetryRange.addEventListener("input", () => {
  telemetryPeriodHours = Math.max(1, Math.min(
    MAX_TELEMETRY_PERIOD_HOURS,
    Math.round(Number(els.telemetryRange.value) || 24)
  ));
  els.telemetryRange.value = String(telemetryPeriodHours);
  els.telemetryRangeValue.textContent = formatTelemetryPeriod(telemetryPeriodHours);
  els.telemetryRange.setAttribute("aria-valuetext", formatTelemetryPeriod(telemetryPeriodHours));
});

els.telemetryRange.addEventListener("change", () => {
  const current = alerts.find((alert) => alert.id === selectedId);
  if (current) renderChart(current);
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && chartExpanded) {
    chartExpanded = false;
    els.telemetryPanel.classList.remove("is-expanded");
    els.chartExpand.setAttribute("aria-expanded", "false");
    updateChartExpandButton();
  }
});

els.systemFilter.addEventListener("change", () => {
  systemFilter = els.systemFilter.value;
  render();
});

els.severityFilter.addEventListener("change", () => {
  severityFilter = els.severityFilter.value;
  render();
});

els.stateFilter.addEventListener("change", () => {
  stateFilter = els.stateFilter.value;
  render();
});

els.showCommunicationAlerts.addEventListener("change", () => {
  showCommunicationAlerts = els.showCommunicationAlerts.checked;
  renderSidebarAlertList();
  renderWellMap();
  render();
});

els.clearFilters.addEventListener("click", () => {
  systemFilter = "TODOS";
  severityFilter = "TODAS";
  stateFilter = "TODOS";
  showCommunicationAlerts = true;
  els.showCommunicationAlerts.checked = true;
  renderSidebarAlertList();
  renderWellMap();
  selectedWellId = null;
  els.systemFilter.value = systemFilter;
  els.severityFilter.value = severityFilter;
  els.stateFilter.value = stateFilter;
  selectedTypes.clear();
  renderTypeFilters();
  render();
});

renderWellMap();
loadWellMapBoundaries();
loadPampaWells();
initializeDashboard();
