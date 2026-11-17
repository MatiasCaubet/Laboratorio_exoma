import { Outlet, useLocation } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { BottomNavTransportista } from './BottomNavTransportista';
import { useAuth } from '@/hooks/useAuth';

export function Shell() {
  const location = useLocation();
  const { user } = useAuth();

  const isTransportista = user?.rol === 'transportista';
  const isLogin = location.pathname === '/login';

  if (isLogin) {
    return <Outlet />;
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <a href="#main-content" className="skip-link">
        Saltar al contenido principal
      </a>
      <Header />
      <div style={{ display: 'flex', flex: 1 }}>
        <Sidebar />
        <main
          id="main-content"
          className="container main-content"
          style={{
            flex: '999 1 560px',
            minWidth: 0,
            display: 'flex',
            flexDirection: 'column',
            gap: '20px',
            paddingBottom: isTransportista ? '100px' : '24px',
          }}
          role="main"
        >
          <Outlet />
        </main>
      </div>
      {isTransportista && <BottomNavTransportista />}
    </div>
  );
}