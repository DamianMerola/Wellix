import { Link } from "react-router-dom";

export default function Home() {
  return (
    <div>
      <h1>Configuración</h1>
      <p>Administración de variables y reglas del motor Wellix.</p>
      <ul>
        <li>
          <Link to="/variables">Variables</Link>
        </li>
        <li>
          <Link to="/reglas">Reglas</Link> (con sus condiciones y acciones)
        </li>
      </ul>
    </div>
  );
}
