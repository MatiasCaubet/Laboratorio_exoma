import { Outlet } from 'react-router-dom';

/** Vista del Transportista, pensada para el celular. Header, menú y navegación inferior los pone Shell. */
export function TransportistaLayout() {
  return (
    <div className="stack" style={{ maxWidth: 560, margin: '0 auto', width: '100%' }}>
      <Outlet />
    </div>
  );
}
