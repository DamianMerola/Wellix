import { Fragment, useCallback, useEffect, useState } from "react";

import { api } from "../api.js";
import DetalleRegla from "./DetalleRegla.jsx";

const SISTEMAS = ["PCP", "BES", "AIB", "TODOS"];
const TIPOS = ["Simple", "Compuesta"];
const ESTADOS = ["BORRADOR", "ACTIVA", "INACTIVA"];
const VACIO = {
  codigo_regla: "",
  nombre: "",
  descripcion: "",
  sistema: "PCP",
  categoria: "",
  tipo_regla: "Simple",
  condicion_texto: "",
  ventana_texto: "",
  accion_recomendada: "",
};

const ACCIONES_ESTADO = {
  BORRADOR: [["activar", "Activar"], ["desactivar", "Desactivar"]],
  ACTIVA: [["desactivar", "Desactivar"]],
  INACTIVA: [["reactivar", "Reactivar"]],
};

export default function Reglas() {
  const [reglas, setReglas] = useState([]);
  const [filtroEstado, setFiltroEstado] = useState("");
  const [incluirInactivas, setIncluirInactivas] = useState(false);
  const [form, setForm] = useState(null);
  const [editandoId, setEditandoId] = useState(null);
  const [detalleId, setDetalleId] = useState(null);
  const [error, setError] = useState("");

  const cargar = useCallback(async () => {
    const params = new URLSearchParams();
    if (filtroEstado) params.set("estado", filtroEstado);
    else params.set("incluir_inactivas", incluirInactivas);
    try {
      setReglas(await api(`/reglas?${params}`));
    } catch (e) {
      setError(e.message);
    }
  }, [filtroEstado, incluirInactivas]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const abrirAlta = () => {
    setEditandoId(null);
    setForm({ ...VACIO });
    setError("");
  };

  const abrirEdicion = (r) => {
    setEditandoId(r.id_regla);
    setForm(
      Object.fromEntries(Object.keys(VACIO).map((k) => [k, r[k] ?? ""]))
    );
    setError("");
  };

  const guardar = async (e) => {
    e.preventDefault();
    try {
      const body = JSON.stringify(form);
      if (editandoId) {
        await api(`/reglas/${editandoId}`, { method: "PUT", body });
      } else {
        await api("/reglas", { method: "POST", body });
      }
      setForm(null);
      setError("");
      cargar();
    } catch (err) {
      setError(err.message);
    }
  };

  const cambiarEstado = async (r, accion) => {
    if (!window.confirm(`¿Seguro que desea ${accion} la regla ${r.id_regla}?`)) return;
    try {
      await api(`/reglas/${r.id_regla}/${accion}`, { method: "POST" });
      setError("");
      cargar();
    } catch (err) {
      setError(err.message);
    }
  };

  const texto = (name, label, props = {}) => (
    <label style={{ display: "block", marginBottom: 8 }}>
      {label}{" "}
      <input
        value={form[name]}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })}
        {...props}
      />
    </label>
  );

  const select = (name, label, opciones) => (
    <label style={{ display: "block", marginBottom: 8 }}>
      {label}{" "}
      <select
        value={form[name]}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })}
      >
        {opciones.map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
    </label>
  );

  return (
    <div>
      <h1>Reglas</h1>

      <label>
        Estado{" "}
        <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
          <option value="">(todos salvo inactivas)</option>
          {ESTADOS.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </label>{" "}
      <label>
        <input
          type="checkbox"
          checked={incluirInactivas}
          disabled={!!filtroEstado}
          onChange={(e) => setIncluirInactivas(e.target.checked)}
        />{" "}
        Incluir inactivas
      </label>{" "}
      <button onClick={abrirAlta}>Nueva regla</button>

      {error && <p className="error">{error}</p>}

      {form && (
        <div className="modal-fondo" role="presentation">
          <form
            className="modal"
            onSubmit={guardar}
            onClick={(e) => e.stopPropagation()}
          >
            <h2>{editandoId ? `Editar ${editandoId}` : "Nueva regla"}</h2>
            {editandoId && texto("codigo_regla", "Código", { readOnly: true })}
            {texto("nombre", "Nombre", { required: true, size: 60 })}
            {select("sistema", "Sistema", SISTEMAS)}
            {texto("categoria", "Categoría", { required: true })}
            {select("tipo_regla", "Tipo", TIPOS)}
            {texto("descripcion", "Descripción", { size: 80 })}
            {texto("condicion_texto", "Condición (texto)", { size: 80 })}
            {texto("ventana_texto", "Ventana (texto)")}
            {texto("accion_recomendada", "Acción recomendada", { size: 80 })}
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
            <th>Nombre</th>
            <th>Sistema</th>
            <th>Categoría</th>
            <th>Tipo</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          {reglas.map((r) => (
            <Fragment key={r.id_regla}>
            <tr style={{ opacity: r.estado === "INACTIVA" ? 0.5 : 1 }}>
              <td>{r.id_regla}</td>
              <td>{r.nombre}</td>
              <td>{r.sistema}</td>
              <td>{r.categoria}</td>
              <td>{r.tipo_regla}</td>
              <td>
                <span className={`badge badge-${r.estado}`}>{r.estado}</span>
              </td>
              <td>
                <button onClick={() => abrirEdicion(r)}>Editar</button>{" "}
                <button
                  onClick={() => setDetalleId(detalleId === r.id_regla ? null : r.id_regla)}
                >
                  {detalleId === r.id_regla ? "Ocultar" : "Ver detalle"}
                </button>{" "}
                {(ACCIONES_ESTADO[r.estado] || []).map(([accion, label]) => (
                  <button key={accion} onClick={() => cambiarEstado(r, accion)}>
                    {label}
                  </button>
                ))}
              </td>
            </tr>
            {detalleId === r.id_regla && (
              <tr>
                <td colSpan={7}>
                  <DetalleRegla id={r.id_regla} estado={r.estado} />
                </td>
              </tr>
            )}
            </Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
}
