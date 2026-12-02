import { useCallback, useEffect, useState } from "react";

const API_URL =
  import.meta.env.VITE_API_URL ||
  `${window.location.protocol}//${window.location.hostname}:8000`;

const SISTEMAS = ["PCP", "BES", "AIB"];
const VACIO = {
  sistema: "PCP",
  prioridad: 1,
  nombre_variable: "",
  unidad: "",
  tipo_dato: "Continua",
  fuente: "",
  valor_maximo: "",
  valor_minimo: "",
  frecuencia: "",
  agrupacion: "",
  detalle: "",
  disponible: "",
  disponibilidad: "",
};

async function api(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detalle = Array.isArray(body.detail)
      ? body.detail.map((d) => `${d.loc.slice(1).join(".")}: ${d.msg}`).join("; ")
      : body.detail;
    throw new Error(detalle || `Error ${res.status}`);
  }
  return res.json();
}

export default function Variables() {
  const [variables, setVariables] = useState([]);
  const [incluirInactivas, setIncluirInactivas] = useState(false);
  const [form, setForm] = useState(null); // null = cerrado
  const [editandoId, setEditandoId] = useState(null);
  const [error, setError] = useState("");

  const cargar = useCallback(async () => {
    try {
      setVariables(await api(`/variables?incluir_inactivas=${incluirInactivas}`));
    } catch (e) {
      setError(e.message);
    }
  }, [incluirInactivas]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const abrirAlta = () => {
    setEditandoId(null);
    setForm({ ...VACIO });
    setError("");
  };

  const abrirEdicion = (v) => {
    setEditandoId(v.id_variable);
    setForm({
      sistema: v.sistema,
      prioridad: v.prioridad,
      nombre_variable: v.nombre_variable,
      unidad: v.unidad || "",
      tipo_dato: v.tipo_dato,
      fuente: v.fuente,
      valor_maximo: v.valor_maximo ?? "",
      valor_minimo: v.valor_minimo ?? "",
      frecuencia: v.frecuencia ?? "",
      agrupacion: v.agrupacion ?? "",
      detalle: v.detalle ?? "",
      disponible: v.disponible === null || v.disponible === undefined
        ? ""
        : String(v.disponible),
      disponibilidad: v.disponibilidad ?? "",
    });
    setError("");
  };

  const guardar = async (e) => {
    e.preventDefault();
    try {
      const body = JSON.stringify({
        ...form,
        prioridad: Number(form.prioridad),
        valor_maximo: Number(form.valor_maximo),
        valor_minimo: Number(form.valor_minimo),
        disponible: form.disponible === "true",
      });
      if (editandoId) {
        await api(`/variables/${editandoId}`, { method: "PUT", body });
      } else {
        await api("/variables", { method: "POST", body });
      }
      setForm(null);
      setError("");
      cargar();
    } catch (e) {
      setError(e.message);
    }
  };

  const cambiarEstado = async (v) => {
    const accion = v.activo ? "desactivar" : "reactivar";
    if (!window.confirm(`¿Seguro que desea ${accion} ${v.nombre_variable}?`)) return;
    try {
      await api(`/variables/${v.id_variable}/${accion}`, { method: "POST" });
      setError("");
      cargar();
    } catch (e) {
      setError(e.message);
    }
  };

  const campo = (name, label, props = {}) => (
    <label style={{ display: "block", marginBottom: 8 }}>
      {label}{" "}
      {props.options ? (
        <select
          value={form[name]}
          onChange={(e) => setForm({ ...form, [name]: e.target.value })}
          required={props.required}
        >
          {props.options.map(([value, text]) => (
            <option key={value} value={value}>{text}</option>
          ))}
        </select>
      ) : (
        <input
          value={form[name]}
          onChange={(e) => setForm({ ...form, [name]: e.target.value })}
          {...props}
        />
      )}
    </label>
  );

  return (
    <div>
      <h1>Variables</h1>

      <label>
        <input
          type="checkbox"
          checked={incluirInactivas}
          onChange={(e) => setIncluirInactivas(e.target.checked)}
        />{" "}
        Incluir inactivas
      </label>{" "}
      <button onClick={abrirAlta}>Nueva variable</button>

      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {form && (
        <div className="modal-fondo" role="presentation">
          <form
            className="modal"
            onSubmit={guardar}
            onClick={(e) => e.stopPropagation()}
          >
            <h2>{editandoId ? `Editar ${editandoId}` : "Nueva variable"}</h2>
          <label style={{ display: "block", marginBottom: 8 }}>
            Sistema{" "}
            <select
              value={form.sistema}
              onChange={(e) => setForm({ ...form, sistema: e.target.value })}
            >
              {SISTEMAS.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label style={{ display: "block", marginBottom: 8 }}>
            Prioridad{" "}
            <select
              value={form.prioridad}
              onChange={(e) => setForm({ ...form, prioridad: e.target.value })}
            >
              {[1, 2, 3].map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </label>
          {campo("nombre_variable", "Nombre", { required: true })}
          {campo("unidad", "Unidad", { required: true })}
          {campo("tipo_dato", "Tipo de dato", { required: true })}
          {campo("fuente", "Fuente", { required: true })}
          {campo("valor_maximo", "Valor máximo", {
            required: true,
            type: "number",
            step: "any",
          })}
          {campo("valor_minimo", "Valor mínimo", {
            required: true,
            type: "number",
            step: "any",
          })}
          {campo("frecuencia", "Frecuencia", { required: true })}
          {campo("agrupacion", "Agrupación", { required: true })}
          {campo("detalle", "Detalle", { required: true })}
          {campo("disponibilidad", "Disponibilidad", { required: true })}
          {campo("disponible", "¿Disponible?", {
            required: true,
            options: [
              ["", "Seleccione…"],
              ["true", "Sí"],
              ["false", "No"],
            ],
          })}
          <button type="submit">Guardar</button>{" "}
          <button type="button" onClick={() => setForm(null)}>
            Cancelar
          </button>
          </form>
        </div>
      )}

      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Sistema</th>
            <th>Prioridad</th>
            <th>Nombre</th>
            <th>Unidad</th>
            <th>Tipo de dato</th>
            <th>Fuente</th>
            <th>Activo</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          {variables.map((v) => (
            <tr key={v.id_variable} style={{ opacity: v.activo ? 1 : 0.5 }}>
              <td>{v.id_variable}</td>
              <td>{v.sistema}</td>
              <td>{v.prioridad}</td>
              <td>{v.nombre_variable}</td>
              <td>{v.unidad}</td>
              <td>{v.tipo_dato}</td>
              <td>{v.fuente}</td>
              <td>{v.activo ? "Sí" : "No"}</td>
              <td>
                <button onClick={() => abrirEdicion(v)}>Editar</button>{" "}
                <button onClick={() => cambiarEstado(v)}>
                  {v.activo ? "Desactivar" : "Reactivar"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
