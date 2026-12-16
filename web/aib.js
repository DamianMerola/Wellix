(() => {
  const scriptUrl = document.currentScript ? document.currentScript.src : window.location.href;
  const appRoot = new URL(".", scriptUrl);
  const apiRoot = new URL("api/", appRoot);
  const PAGE_SIZE = 12;
  const HISTORY_PAGE_SIZE = 5;
  const chartMetrics = {
    torque_pct: { label: "Torque (%)", digits: 1 },
    caudal_m3_d: { label: "Caudal (m3/d)", digits: 1 },
    velocidad_gpm: { label: "Velocidad (GPM)", digits: 1 },
    carga_maxima_lbs: { label: "Carga máxima (lbs)", digits: 0 },
    carga_minima_lbs: { label: "Carga mínima (lbs)", digits: 0 }
  };
  const elements = {
    status: document.querySelector("#aib-status"),
    refresh: document.querySelector("#aib-refresh"),
    batterySearch: document.querySelector("#aib-battery-search"),
    batteryList: document.querySelector("#aib-battery-list"),
    search: document.querySelector("#aib-search"),
    totalWells: document.querySelector("#aib-total-wells"),
    wellsWithData: document.querySelector("#aib-wells-with-data"),
    batteryCount: document.querySelector("#aib-battery-count"),
    lastMeasurement: document.querySelector("#aib-last-measurement"),
    filteredCount: document.querySelector("#aib-filtered-count"),
    wellsList: document.querySelector("#aib-wells-list"),
    wellPageStatus: document.querySelector("#aib-well-page-status"),
    wellPrevious: document.querySelector("#aib-well-previous"),
    wellNext: document.querySelector("#aib-well-next"),
    detailTitle: document.querySelector("#aib-detail-title"),
    detailSubtitle: document.querySelector("#aib-detail-subtitle"),
    detailState: document.querySelector("#aib-detail-state"),
    wellFacts: document.querySelector("#aib-well-facts"),
    aibStateFacts: document.querySelector("#aib-aib-state"),
    measurementFacts: document.querySelector("#aib-measurement-facts"),
    chartMetric: document.querySelector("#aib-chart-metric"),
    trendChart: document.querySelector("#aib-trend-chart"),
    historyStatus: document.querySelector("#aib-history-status"),
    historyList: document.querySelector("#aib-history-list"),
    historyPageStatus: document.querySelector("#aib-history-page-status"),
    historyPrevious: document.querySelector("#aib-history-previous"),
    historyNext: document.querySelector("#aib-history-next")
  };
  const state = {
    wells: [],
    selectedBattery: "",
    selectedId: null,
    wellPage: 1,
    history: [],
    selectedMeasurement: 0,
    historyPage: 1,
    historyRequest: 0,
    loading: false,
    loaded: false,
    historyLoading: false,
    historyError: null
  };

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    })[char]);
  }

  function text(value) {
    return value === null || value === undefined || value === "" ? "—" : String(value);
  }

  function number(value, digits = 1) {
    if (value === null || value === undefined || value === "" || !Number.isFinite(Number(value))) return "—";
    return new Intl.NumberFormat("es-AR", { maximumFractionDigits: digits }).format(Number(value));
  }

  function date(value) {
    if (!value) return "Sin medición";
    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) return text(value);
    return new Intl.DateTimeFormat("es-AR", {
      dateStyle: "short",
      timeStyle: "short",
      timeZone: "America/Argentina/Buenos_Aires"
    }).format(parsed);
  }

  function shortDate(value) {
    if (!value) return "—";
    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) return text(value);
    return new Intl.DateTimeFormat("es-AR", {
      day: "2-digit",
      month: "short",
      timeZone: "America/Argentina/Buenos_Aires"
    }).format(parsed);
  }

  function requestJson(path) {
    return fetch(new URL(path, apiRoot), {
      headers: { Accept: "application/json" }
    }).then(async (response) => {
      const raw = await response.text();
      let payload;
      try {
        payload = raw ? JSON.parse(raw) : {};
      } catch {
        if (response.ok) throw new Error("La API devolvió una respuesta que no es JSON.");
        payload = { detail: raw };
      }
      if (!response.ok) {
        throw new Error(payload.detail || `La API respondió ${response.status}.`);
      }
      return payload;
    });
  }

  function batteryKey(well) {
    const value = String(well.bateria || "").trim();
    return value || "__SIN_BATERIA__";
  }

  function batteryLabel(key) {
    return key === "__SIN_BATERIA__" ? "Sin batería" : key;
  }

  function resetHistory() {
    state.historyRequest += 1;
    state.history = [];
    state.selectedMeasurement = 0;
    state.historyPage = 1;
    state.historyLoading = false;
    state.historyError = null;
  }

  function renderSummary() {
    const measured = state.wells.filter((well) => well.fecha_medicion);
    const batteries = new Set(state.wells.map((well) => String(well.bateria || "").trim()).filter(Boolean));
    const timestamps = measured
      .map((well) => new Date(well.fecha_medicion).getTime())
      .filter(Number.isFinite);
    const latest = timestamps.length ? new Date(Math.max(...timestamps)) : null;

    elements.totalWells.textContent = number(state.wells.length, 0);
    elements.wellsWithData.textContent = number(measured.length, 0);
    elements.batteryCount.textContent = number(batteries.size, 0);
    elements.lastMeasurement.textContent = latest ? date(latest) : "Sin datos";
  }

  function renderBatteries() {
    const counts = new Map();
    state.wells.forEach((well) => {
      const key = batteryKey(well);
      counts.set(key, (counts.get(key) || 0) + 1);
    });
    const query = elements.batterySearch.value.trim().toLocaleLowerCase("es");
    const batteries = [...counts.entries()]
      .sort(([left], [right]) => batteryLabel(left).localeCompare(batteryLabel(right), "es"));
    const visible = batteries.filter(([key]) => batteryLabel(key).toLocaleLowerCase("es").includes(query));
    const options = [
      `<button type="button" class="aib-battery-button${state.selectedBattery === "" ? " is-selected" : ""}" data-aib-battery="" aria-pressed="${state.selectedBattery === ""}">
        <span>Todas</span><strong>${number(state.wells.length, 0)}</strong>
      </button>`,
      ...visible.map(([key, count]) => `
        <button type="button" class="aib-battery-button${state.selectedBattery === key ? " is-selected" : ""}" data-aib-battery="${escapeHtml(key)}" aria-pressed="${state.selectedBattery === key}">
          <span>${escapeHtml(batteryLabel(key))}</span><strong>${number(count, 0)}</strong>
        </button>
      `)
    ];
    elements.batteryList.innerHTML = options.join("");
    elements.batteryList.querySelectorAll("[data-aib-battery]").forEach((button) => {
      button.addEventListener("click", () => selectBattery(button.dataset.aibBattery));
    });
  }

  function filteredWells() {
    const query = elements.search.value.trim().toLocaleLowerCase("es");
    return state.wells.filter((well) => {
      const matchesBattery = !state.selectedBattery || batteryKey(well) === state.selectedBattery;
      const searchable = [
        well.pozo,
        well.identificador,
        well.yacimiento,
        well.zona,
        well.estado
      ].join(" ").toLocaleLowerCase("es");
      return matchesBattery && (!query || searchable.includes(query));
    });
  }

  function renderWells() {
    const rows = filteredWells();
    const pageCount = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
    state.wellPage = Math.min(state.wellPage, pageCount);
    const start = (state.wellPage - 1) * PAGE_SIZE;
    const pageRows = rows.slice(start, start + PAGE_SIZE);
    const nextId = pageRows.some((well) => String(well.id_pozo) === state.selectedId)
      ? state.selectedId
      : pageRows.length ? String(pageRows[0].id_pozo) : null;
    const selectionChanged = nextId !== state.selectedId;
    if (selectionChanged) {
      state.selectedId = nextId;
      resetHistory();
    }

    elements.filteredCount.textContent = `${number(rows.length, 0)} ${rows.length === 1 ? "pozo" : "pozos"}`;
    elements.wellPageStatus.textContent = rows.length
      ? `${number(start + 1, 0)}–${number(Math.min(start + PAGE_SIZE, rows.length), 0)} de ${number(rows.length, 0)}`
      : "0 resultados";
    elements.wellPrevious.disabled = state.wellPage <= 1;
    elements.wellNext.disabled = state.wellPage >= pageCount;
    elements.wellsList.innerHTML = pageRows.length
      ? pageRows.map((well) => {
          const id = String(well.id_pozo);
          const selectedClass = id === state.selectedId ? " is-selected" : "";
          return `
            <button type="button" class="aib-well-option${selectedClass}" data-aib-id="${escapeHtml(id)}" aria-pressed="${id === state.selectedId}">
              <span class="aib-well-option-heading">
                <strong>${escapeHtml(text(well.pozo))}</strong>
                <span class="aib-state-dot" aria-hidden="true"></span>
              </span>
              <span class="aib-well-option-meta">${escapeHtml(text(well.bateria))} · ${escapeHtml(text(well.estado))}</span>
              <span class="aib-well-option-date">${escapeHtml(date(well.fecha_medicion))}</span>
            </button>`;
        }).join("")
      : `<div class="aib-empty">${state.wells.length ? "No hay pozos para esta búsqueda." : "No se encontraron pozos AIB."}</div>`;

    elements.wellsList.querySelectorAll("[data-aib-id]").forEach((button) => {
      button.addEventListener("click", () => selectWell(button.dataset.aibId));
    });
    renderWellDetail();
    if (selectionChanged && nextId !== null) loadHistory(nextId);
  }

  function fact(label, value) {
    return `<div class="aib-fact"><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(text(value))}</dd></div>`;
  }

  function measurementCard(label, value, unit = "", digits = 1) {
    const formatted = value === null || value === undefined || value === ""
      ? "—"
      : `${number(value, digits)}${unit ? ` ${unit}` : ""}`;
    return `<div class="aib-measurement-card"><span>${escapeHtml(label)}</span><strong>${escapeHtml(formatted)}</strong></div>`;
  }

  function dateMeasurementCard(value) {
    return `<div class="aib-measurement-card"><span>Fecha</span><strong>${escapeHtml(date(value))}</strong></div>`;
  }

  function measurementValue(value, unit) {
    return value === null || value === undefined || value === ""
      ? "—"
      : `${number(value)} ${unit}`;
  }

  function selectedMeasurement(well) {
    return state.history[state.selectedMeasurement] || {
      fecha: well.fecha_medicion,
      modelo_aib: well.modelo_aib,
      carrera_pulg: well.carrera_pulg,
      velocidad_gpm: well.velocidad_gpm,
      caudal_m3_d: well.caudal_m3_d,
      carga_maxima_lbs: well.carga_maxima_lbs,
      carga_minima_lbs: well.carga_minima_lbs,
      torque_pct: well.torque_pct,
      torque_b_um_pct: well.torque_b_um_pct,
      carrera_bruta_pulg: well.carrera_bruta_pulg
    };
  }

  function renderWellDetail() {
    const well = state.wells.find((item) => String(item.id_pozo) === state.selectedId);
    if (!well) {
      elements.detailTitle.textContent = "Seleccioná un pozo";
      elements.detailSubtitle.textContent = "Elegí una batería o buscá por nombre para ver el detalle.";
      elements.detailState.textContent = "";
      elements.wellFacts.innerHTML = "";
      elements.aibStateFacts.innerHTML = "";
      elements.measurementFacts.innerHTML = "";
      elements.historyStatus.textContent = "";
      elements.historyList.innerHTML = '<div class="aib-empty">Seleccioná un pozo para consultar sus mediciones.</div>';
      elements.historyPageStatus.textContent = "";
      elements.historyPrevious.disabled = true;
      elements.historyNext.disabled = true;
      elements.trendChart.innerHTML = '<div class="aib-chart-empty">El historial de mediciones aparecerá al seleccionar un pozo.</div>';
      return;
    }

    const measurement = selectedMeasurement(well);
    elements.detailTitle.textContent = well.pozo || `Pozo ${well.id_pozo}`;
    elements.detailSubtitle.textContent = `ID ${text(well.identificador)} · ${text(well.yacimiento)}`;
    elements.detailState.textContent = text(well.estado);
    elements.wellFacts.innerHTML = [
      fact("Batería", well.bateria),
      fact("Zona", well.zona),
      fact("Yacimiento", well.yacimiento),
      fact("Modelo del maestro", well.modelo_bomba),
      fact("Modelo de dinamometría", measurement.modelo_aib || well.modelo_aib)
    ].join("");
    elements.aibStateFacts.innerHTML = [
      measurementCard("Torque", measurement.torque_pct, "%"),
      measurementCard("Balance", measurement.torque_b_um_pct, "%"),
      measurementCard("Carga máxima", measurement.carga_maxima_lbs, "lbs", 0),
      measurementCard("Carga mínima", measurement.carga_minima_lbs, "lbs", 0)
    ].join("");
    elements.measurementFacts.innerHTML = [
      dateMeasurementCard(measurement.fecha || well.fecha_medicion),
      measurementCard("Velocidad", measurement.velocidad_gpm, "GPM"),
      measurementCard("Carrera", measurement.carrera_pulg, "pulg"),
      measurementCard("Caudal", measurement.caudal_m3_d, "m3/d"),
      measurementCard("Carrera bruta", measurement.carrera_bruta_pulg, "pulg")
    ].join("");
    renderHistory();
    renderTrend();
  }

  function renderHistory() {
    if (state.historyLoading) {
      elements.historyStatus.textContent = "Consultando Databricks";
      elements.historyList.innerHTML = '<div class="aib-empty">Cargando mediciones…</div>';
      elements.historyPageStatus.textContent = "";
      elements.historyPrevious.disabled = true;
      elements.historyNext.disabled = true;
      return;
    }
    if (state.historyError) {
      elements.historyStatus.textContent = "Error";
      elements.historyList.innerHTML = `<div class="aib-empty">${escapeHtml(state.historyError)}</div>`;
      elements.historyPageStatus.textContent = "";
      elements.historyPrevious.disabled = true;
      elements.historyNext.disabled = true;
      return;
    }
    if (!state.history.length) {
      elements.historyStatus.textContent = "Sin registros";
      elements.historyList.innerHTML = '<div class="aib-empty">Este pozo no tiene mediciones de dinamometría disponibles.</div>';
      elements.historyPageStatus.textContent = "";
      elements.historyPrevious.disabled = true;
      elements.historyNext.disabled = true;
      return;
    }

    const pageCount = Math.ceil(state.history.length / HISTORY_PAGE_SIZE);
    state.historyPage = Math.min(state.historyPage, pageCount);
    const start = (state.historyPage - 1) * HISTORY_PAGE_SIZE;
    const measurements = state.history.slice(start, start + HISTORY_PAGE_SIZE);
    elements.historyStatus.textContent = `${number(state.history.length, 0)} registros`;
    elements.historyPageStatus.textContent = `${number(start + 1, 0)}–${number(Math.min(start + HISTORY_PAGE_SIZE, state.history.length), 0)} de ${number(state.history.length, 0)}`;
    elements.historyPrevious.disabled = state.historyPage <= 1;
    elements.historyNext.disabled = state.historyPage >= pageCount;
    elements.historyList.innerHTML = measurements.map((item, index) => {
      const measurementIndex = start + index;
      const selectedClass = measurementIndex === state.selectedMeasurement ? " is-selected" : "";
      return `
        <button type="button" class="aib-history-option${selectedClass}" data-aib-measurement="${measurementIndex}" aria-pressed="${measurementIndex === state.selectedMeasurement}">
          <span><strong>${escapeHtml(date(item.fecha))}</strong><small>${escapeHtml(text(item.modelo_aib))}</small></span>
          <span class="aib-history-option-values">GPM ${escapeHtml(measurementValue(item.velocidad_gpm, "GPM"))} · Torque ${escapeHtml(measurementValue(item.torque_pct, "%"))}</span>
        </button>`;
    }).join("");
    elements.historyList.querySelectorAll("[data-aib-measurement]").forEach((button) => {
      button.addEventListener("click", () => {
        state.selectedMeasurement = Number(button.dataset.aibMeasurement);
        renderWellDetail();
      });
    });
  }

  function renderTrend() {
    if (state.historyLoading) {
      elements.trendChart.innerHTML = '<div class="aib-chart-empty">Cargando tendencia…</div>';
      return;
    }
    const metric = chartMetrics[elements.chartMetric.value] || chartMetrics.velocidad_gpm;
    const values = state.history
      .map((item) => {
        const rawValue = item[elements.chartMetric.value];
        return {
          value: rawValue === null || rawValue === undefined || rawValue === "" ? Number.NaN : Number(rawValue),
          date: item.fecha
        };
      })
      .filter((item) => Number.isFinite(item.value))
      .reverse();
    if (!values.length) {
      elements.trendChart.innerHTML = `<div class="aib-chart-empty">${state.historyError ? "No se pudo cargar la tendencia." : "No hay valores disponibles para esta variable."}</div>`;
      return;
    }
    if (values.length === 1) {
      elements.trendChart.innerHTML = `
        <div class="aib-single-reading">
          <strong>${escapeHtml(number(values[0].value, metric.digits))}</strong>
          <span>${escapeHtml(metric.label)}</span>
          <small>${escapeHtml(date(values[0].date))} · Se necesita más de un registro para mostrar la tendencia.</small>
        </div>`;
      return;
    }

    const width = 720;
    const height = 196;
    const left = 56;
    const right = 18;
    const top = 18;
    const bottom = 32;
    const plotWidth = width - left - right;
    const plotHeight = height - top - bottom;
    const valuesOnly = values.map((point) => point.value);
    let minValue = Math.min(...valuesOnly);
    let maxValue = Math.max(...valuesOnly);
    if (minValue === maxValue) {
      const padding = Math.max(Math.abs(minValue) * 0.08, 1);
      minValue -= padding;
      maxValue += padding;
    }
    const range = maxValue - minValue;
    const x = (index) => left + index * plotWidth / Math.max(values.length - 1, 1);
    const y = (value) => top + (maxValue - value) * plotHeight / range;
    const points = values.map((point, index) => `${x(index)},${y(point.value)}`).join(" ");
    const grid = [0, 1, 2, 3].map((step) => {
      const value = maxValue - range * step / 3;
      const lineY = top + plotHeight * step / 3;
      return `<g><line class="aib-chart-grid" x1="${left}" y1="${lineY}" x2="${width - right}" y2="${lineY}"></line><text class="aib-chart-axis" x="${left - 8}" y="${lineY + 4}" text-anchor="end">${escapeHtml(number(value, metric.digits))}</text></g>`;
    }).join("");
    const circles = values.map((point, index) => `
      <circle class="aib-chart-point" cx="${x(index)}" cy="${y(point.value)}" r="3.5">
        <title>${escapeHtml(date(point.date))}: ${escapeHtml(number(point.value, metric.digits))}</title>
      </circle>`).join("");
    const firstDate = shortDate(values[0].date);
    const lastDate = shortDate(values[values.length - 1].date);
    elements.trendChart.innerHTML = `
      <svg class="aib-chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="Tendencia de ${escapeHtml(metric.label)}">
        ${grid}
        <polyline class="aib-chart-line" points="${points}"></polyline>
        ${circles}
        <text class="aib-chart-axis" x="${left}" y="${height - 8}">${escapeHtml(firstDate)}</text>
        <text class="aib-chart-axis" x="${width - right}" y="${height - 8}" text-anchor="end">${escapeHtml(lastDate)}</text>
      </svg>`;
  }

  function loadHistory(codPozo) {
    const requestId = ++state.historyRequest;
    state.history = [];
    state.selectedMeasurement = 0;
    state.historyPage = 1;
    state.historyLoading = true;
    state.historyError = null;
    renderWellDetail();
    requestJson(`aib/${encodeURIComponent(codPozo)}/mediciones?limite=25`)
      .then((history) => {
        if (!Array.isArray(history)) throw new Error("La API devolvió un historial inválido.");
        if (requestId !== state.historyRequest) return;
        state.history = history;
      })
      .catch((error) => {
        if (requestId === state.historyRequest) state.historyError = error.message;
      })
      .finally(() => {
        if (requestId === state.historyRequest) {
          state.historyLoading = false;
          renderWellDetail();
        }
      });
  }

  function selectWell(codPozo) {
    const id = String(codPozo);
    if (id === state.selectedId) return;
    state.selectedId = id;
    resetHistory();
    renderWells();
    loadHistory(id);
  }

  function selectBattery(key) {
    if (key === state.selectedBattery) return;
    state.selectedBattery = key;
    state.wellPage = 1;
    renderBatteries();
    renderWells();
  }

  function loadInventory() {
    if (state.loading) return;
    state.loading = true;
    elements.refresh.disabled = true;
    elements.status.textContent = "Actualizando inventario desde Databricks…";
    requestJson("aib")
      .then((wells) => {
        if (!Array.isArray(wells)) throw new Error("La API devolvió un inventario inválido.");
        state.wells = wells;
        state.loaded = true;
        if (state.selectedBattery && !wells.some((well) => batteryKey(well) === state.selectedBattery)) {
          state.selectedBattery = "";
        }
        state.wellPage = 1;
        renderSummary();
        renderBatteries();
        elements.status.textContent = "Origen: oro.activo.pozo y oro.produccion_oilgas.dinamometro.";
        renderWells();
      })
      .catch((error) => {
        elements.status.textContent = `No se pudo actualizar el inventario: ${error.message}`;
        if (!state.wells.length) {
          elements.wellsList.innerHTML = `<div class="aib-empty">${escapeHtml(error.message)}</div>`;
          elements.filteredCount.textContent = "Error al cargar";
        }
      })
      .finally(() => {
        state.loading = false;
        elements.refresh.disabled = false;
      });
  }

  elements.batterySearch.addEventListener("input", renderBatteries);
  elements.search.addEventListener("input", () => {
    state.wellPage = 1;
    renderWells();
  });
  elements.wellPrevious.addEventListener("click", () => {
    state.wellPage = Math.max(1, state.wellPage - 1);
    renderWells();
  });
  elements.wellNext.addEventListener("click", () => {
    state.wellPage += 1;
    renderWells();
  });
  elements.historyPrevious.addEventListener("click", () => {
    state.historyPage = Math.max(1, state.historyPage - 1);
    renderHistory();
  });
  elements.historyNext.addEventListener("click", () => {
    state.historyPage += 1;
    renderHistory();
  });
  elements.chartMetric.addEventListener("change", renderTrend);
  elements.refresh.addEventListener("click", loadInventory);

  window.WellixAib = {
    activate() {
      if (!state.loaded && !state.loading) loadInventory();
    }
  };
})();
