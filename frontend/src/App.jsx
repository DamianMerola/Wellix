import { Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";

import Home from "./pages/Home.jsx";
import Reglas from "./pages/Reglas.jsx";
import Variables from "./pages/Variables.jsx";

export default function App() {
  const { pathname } = useLocation();
  if (pathname === "/" && !import.meta.env.DEV) {
    return <Navigate to="/Wellix/" replace />;
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="marca">
          <div className="logo">W</div>
          <div>
            <strong>Wellix</strong>
            <span>Motor de reglas</span>
          </div>
        </div>
        <nav>
          <a href="/Wellix/" target="_top">Volver a Wellix</a>
          <NavLink to="/configuracion" end>Configuración</NavLink>
          <NavLink to="/variables">Variables</NavLink>
          <NavLink to="/reglas">Reglas</NavLink>
        </nav>
      </aside>
      <main className="contenido">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/configuracion" element={<Home />} />
          <Route path="/variables" element={<Variables />} />
          <Route path="/reglas" element={<Reglas />} />
        </Routes>
      </main>
    </div>
  );
}
