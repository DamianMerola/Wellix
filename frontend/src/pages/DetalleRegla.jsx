import { useCallback, useEffect, useState } from "react";

import { api } from "../api.js";

const TIPOS_CONDICION = [
  "CONGELADA", "DESVIACION", "ESTABILIDAD", "FLUCTUACION",
  "PCT_SETPOINT", "SIN_DATOS", "TASA_CAMBIO", "UMBRAL",
];
const DIRECCIONES = [
  "BAJA", "BAJA/ESTABLE", "CUALQUIERA", "ESTABLE",
  "FLUCTUA", "SUBE", "SUBE/ESTABLE",
];
const OPERADORES = ["", "<", "<=", ">", ">=", "==", "< O >"];
const TIPOS_VENTANA = ["DENTRO_DE", "INSTANTANEA", "SOSTENIDA"];
const OPERADORES_LOGICOS = ["", "Y", "O"];
const SEVERIDADES = ["ALTA", "MEDIA", "BAJA"];
const TIPOS_ACCION = ["ALERTA"];

const NUMERICOS = [
  "orden", "ventana_min", "valor_umbral", "pct_cambio", "pct_setpoint",
  "pct_tolerancia", "ventana_referencia_min",
];

const COND_VACIA = {
  orden: 1,
  id_variable: "",
  tipo_condicion: "UMBRAL",
  direccion: "CUALQUIERA",
  operador: "",
  ventana_min: "",
  tipo_ventana: "INSTANTANEA",
  operador_logico: "",
  valor_umbral: "",
  pct_cambio: "",
  pct_setpoint: "",
  pct_tolerancia: "",
  id_variable_setpoint: "",
  ventana_referencia_min: "",
  ventana_texto: "",
};

const ACC_VACIA = {
  tipo_accion: "ALERTA",
  severidad: "MEDIA",
  canal_notificacion: "",
  destinatario: "",
};

function aPayload(form) {
  const body = {};
  for (const [k, v] of Object.entries(form)) {
    if (v === "" || v === null || v === undefined) body[k] = null;
    else body[k] = NUMERICOS.includes(k) ? Number(v) : v;
  }
  return body;
}

function Campo({ form, setForm, name, label, opciones, ...props }) {
  const onChange = (e) => setForm({ ...form, [name]: e.target.value });
  return (
    <label style={{ display: "block", marginBottom: 6 }}>
      {label}{" "}
      {opciones ? (
        <select value={form[name] ?? ""} onChange={onChange}>
          {opciones.map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
      ) : (
        <input value={form[name] ?? ""} onChange={onChange} {...props} />
      )}
    </label>
  );
}

export default function DetalleRegla({ id, estado }) {
  const [condiciones, setCondiciones] = useState([]);
  const [acciones, setAcciones] = useState([]);
  const [variables, setVariables] = useState([]);
  const [incluirInactivas, setIncluirInactivas] = useState(false);
  const [formCond, setFormCond] = useState(null);
  const [editCond, setEditCond] = useState(null);
  const [formAcc, setFormAcc] = useState(null);
  const [editAcc, setEditAcc] = useState(null);
  const [error, setError] = useState("");

  const bloqueada = estado === "ACTIVA";

  const cargar = useCallback(async () => {
    const q = `?incluir_inactivas=${incluirInactivas}`;
    try {
      const [c, a] = await Promise.all([
        api(`/reglas/${id}/condiciones${q}`),
        api(`/reglas/${id}/acciones${q}`),
      ]);
      setCondiciones(c);
      setAcciones(a);
    } catch (e) {
      setError(e.message);
    }
  }, [id, incluirInactivas]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  useEffect(() => {
    api("/variables").then(setVariables).catch(() => setVariables([]));
  }, []);

  const ejecutar = async (fn) => {
    try {
      await fn();
      setError("");
      cargar();
    } catch (e) {
      setError(e.message);
    }
  };

  const guardarCond = (e) => {
    e.preventDefault();
    ejecutar(async () => {
      const body = JSON.stringify(aPayload(formCond));
      const base = `/reglas/${id}/condiciones`;
      if (editCond) await api(`${base}/${editCond}`, { method: "PUT", body });
      else await api(base, { method: "POST", body });
      setFormCond(null);
    });
  };

  const guardarAcc = (e) => {
    e.preventDefault();
    ejecutar(async () => {
      const body = JSON.stringify(aPayload(formAcc));
      const base = `/reglas/${id}/acciones`;
      if (editAcc) await api(`${base}/${editAcc}`, { method: "PUT", body });
      else await api(base, { method: "POST", body });
      setFormAcc(null);
    });
  };

  const alternar = (tipo, item, idCampo) => {
    const activo = item.activo;
    const verbo = activo ? "desactivar" : "reactivar";
    if (!window.confirm(`¿Seguro que desea ${verbo} ${tipo} ${item[idCampo]}?`)) return;
    ejecutar(() =>
      api(`/reglas/${id}/${tipo === "la condición" ? "condiciones" : "acciones"}/${item[idCampo]}/${verbo}`, {
        method: "POST",
      })
    );
  };

  const nuevaCond = () => {
    setEditCond(null);
    setFormCond({ ...COND_VACIA, orden: "" });
    setError("");
  };

  const editarCond = (c) => {
    setEditCond(c.id_cond);
    setFormCond(Object.fromEntries(Object.keys(COND_VACIA).map((k) => [k, c[k] ?? ""])));
    setError("");
  };

  const editarAcc = (a) => {
    setEditAcc(a.id_accion);
    setFormAcc(Object.fromEntries(Object.keys(ACC_VACIA).map((k) => [k, a[k] ?? ""])));
    setError("");
  };

  const opcionesVariable = [
    { id: "", nombre: "(ninguna)" },
    { id: "TODAS", nombre: "TODAS" },
    ...variables.map((v) => ({ id: v.id_variable, nombre: `${v.id_variable} - ${v.nombre_variable}` })),
  ];

  const selectorVariable = (name, label, permitirVacio) => (
    <label style={{ display: "block", marginBottom: 6 }}>
      {label}{" "}
      <select
        value={formCond[name] ?? ""}
        required={!permitirVacio}
        onChange={(e) => setFormCond({ ...formCond, [name]: e.target.value })}
      >
        {opcionesVariable
          .filter((o) => (permitirVacio ? true : o.id !== "") && (name !== "id_variable_setpoint" || o.id !== "TODAS"))
          .map((o) => (
            <option key={o.id} value={o.id}>{o.nombre}</option>
          ))}
        {!permitirVacio && <option value="" hidden>Seleccione…</option>}
      </select>
    </label>
  );

  return (
    <div>
      {error && <p className="error">{error}</p>}
      {bloqueada && (
        <p>La regla está ACTIVA: desactívela para modificar condiciones y acciones.</p>
      )}
      <label>
        <input
          type="checkbox"
          checked={incluirInactivas}
          onChange={(e) => setIncluirInactivas(e.target.checked)}
        />{" "}
        Incluir inactivas
      </label>

      <h3>Condiciones</h3>
      <button disabled={bloqueada} onClick={nuevaCond}>Nueva condición</button>

      {formCond && (
        <div className="modal-fondo" role="presentation">
          <form
            className="modal"
            onSubmit={guardarCond}
            onClick={(e) => e.stopPropagation()}
          >
            <h4>{editCond ? `Editar condición ${editCond}` : "Nueva condición"}</h4>
            <Campo
              form={formCond}
              setForm={setFormCond}
              name="orden"
              label="Orden asignado automáticamente"
              readOnly
            />
            {selectorVariable("id_variable", "Variable", false)}
            <Campo form={formCond} setForm={setFormCond} name="tipo_condicion" label="Tipo" opciones={TIPOS_CONDICION} />
            <Campo form={formCond} setForm={setFormCond} name="direccion" label="Dirección" opciones={DIRECCIONES} />
            <Campo form={formCond} setForm={setFormCond} name="operador" label="Operador" opciones={OPERADORES} />
            <Campo form={formCond} setForm={setFormCond} name="tipo_ventana" label="Tipo ventana" opciones={TIPOS_VENTANA} />
            <Campo form={formCond} setForm={setFormCond} name="ventana_min" label="Ventana (min)" type="number" min="0" step="any" />
            <Campo form={formCond} setForm={setFormCond} name="operador_logico" label="Operador lógico" opciones={OPERADORES_LOGICOS} />
            <Campo form={formCond} setForm={setFormCond} name="valor_umbral" label="Valor umbral" type="number" step="any" />
            <Campo form={formCond} setForm={setFormCond} name="pct_cambio" label="% cambio" type="number" step="any" />
            <Campo form={formCond} setForm={setFormCond} name="pct_setpoint" label="% setpoint" type="number" step="any" />
            <Campo form={formCond} setForm={setFormCond} name="pct_tolerancia" label="% tolerancia" type="number" step="any" />
            {selectorVariable("id_variable_setpoint", "Variable setpoint", true)}
            <Campo form={formCond} setForm={setFormCond} name="ventana_referencia_min" label="Ventana referencia (min)" type="number" min="0" step="any" />
            <Campo form={formCond} setForm={setFormCond} name="ventana_texto" label="Ventana (texto)" size={60} maxLength={800} />
            <button type="submit">Guardar</button>{" "}
            <button type="button" onClick={() => setFormCond(null)}>Cancelar</button>
          </form>
        </div>
      )}

      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Orden</th>
            <th>Variable</th>
            <th>Tipo</th>
            <th>Dirección</th>
            <th>Operador</th>
            <th>Ventana (min)</th>
            <th>Tipo ventana</th>
            <th>Umbral</th>
            <th>Estado</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {condiciones.map((c) => (
            <tr key={c.id_cond} style={{ opacity: c.activo ? 1 : 0.5 }}>
              <td>{c.id_cond}</td>
              <td>{c.orden}</td>
              <td>{c.id_variable}</td>
              <td>{c.tipo_condicion}</td>
              <td>{c.direccion}</td>
              <td>{c.operador}</td>
              <td>{c.ventana_min}</td>
              <td>{c.tipo_ventana}</td>
              <td>{c.valor_umbral}</td>
              <td>{c.activo ? "Activa" : "Inactiva"}</td>
              <td>
                <button disabled={bloqueada} onClick={() => editarCond(c)}>Editar</button>{" "}
                <button disabled={bloqueada} onClick={() => alternar("la condición", c, "id_cond")}>
                  {c.activo ? "Desactivar" : "Reactivar"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Acciones</h3>
      <button
        disabled={bloqueada}
        onClick={() => {
          setEditAcc(null);
          setFormAcc({ ...ACC_VACIA });
          setError("");
        }}
      >
        Nueva acción
      </button>

      {formAcc && (
        <div className="modal-fondo" role="presentation">
          <form
            className="modal"
            onSubmit={guardarAcc}
            onClick={(e) => e.stopPropagation()}
          >
            <h4>{editAcc ? `Editar acción ${editAcc}` : "Nueva acción"}</h4>
            <Campo form={formAcc} setForm={setFormAcc} name="tipo_accion" label="Tipo" opciones={TIPOS_ACCION} />
            <Campo form={formAcc} setForm={setFormAcc} name="severidad" label="Severidad" opciones={SEVERIDADES} />
            <Campo form={formAcc} setForm={setFormAcc} name="canal_notificacion" label="Canal" required maxLength={200} size={40} />
            <Campo form={formAcc} setForm={setFormAcc} name="destinatario" label="Destinatario" size={40} />
            <button type="submit">Guardar</button>{" "}
            <button type="button" onClick={() => setFormAcc(null)}>Cancelar</button>
          </form>
        </div>
      )}

      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Tipo</th>
            <th>Severidad</th>
            <th>Canal</th>
            <th>Destinatario</th>
            <th>Estado</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {acciones.map((a) => (
            <tr key={a.id_accion} style={{ opacity: a.activo ? 1 : 0.5 }}>
              <td>{a.id_accion}</td>
              <td>{a.tipo_accion}</td>
              <td>{a.severidad}</td>
              <td>{a.canal_notificacion}</td>
              <td>{a.destinatario}</td>
              <td>{a.activo ? "Activa" : "Inactiva"}</td>
              <td>
                <button disabled={bloqueada} onClick={() => editarAcc(a)}>Editar</button>{" "}
                <button disabled={bloqueada} onClick={() => alternar("la acción", a, "id_accion")}>
                  {a.activo ? "Desactivar" : "Reactivar"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
