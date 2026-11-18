import { Outlet, useLocation } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { BottomNavTransportista } from './BottomNavTransportista';
import { useAuth } from '@/hooks/useAuth';
import { useState, useEffect } from 'react';

export function Shell() {
  const location = useLocation();
  const { user } = useAuth();
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkMobile = () => setIsMobile(window.innerWidth <= 768);
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const isTransportista = user?.rol === 'transportista';
  const isLogin = location.pathname === '/login';
  const isRegistroMedico = location.pathname === '/registro/medico';
  const isCambiarContrasena = location.pathname === '/cambiar-contrasena';
  const isPublicRoute = isLogin || isRegistroMedico || isCambiarContrasena;

  // Cerrar menú al navegar (usando key en Header/Sidebar para resetear)
  const routeKey = location.pathname;

  const handleMenuClick = () => setIsMenuOpen(!isMenuOpen);
  const handleMenuClose = () => setIsMenuOpen(false);

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <a href="#main-content" className="skip-link">
        Saltar al contenido principal
      </a>
      {/* Header siempre visible, incluso en rutas públicas */}
      <Header key={routeKey} onMenuClick={handleMenuClick} isMobile={isMobile} isMenuOpen={isMenuOpen} />
      {isPublicRoute ? (
        // Rutas públicas: solo Header + contenido centrado sin Sidebar
        <main
          id="main-content"
          className="container main-content"
          style={{
            flex: '1',
            minWidth: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '24px',
            minHeight: 'calc(100vh - 72px)', // 72px aprox altura del header
          }}
          role="main"
        >
          <Outlet />
        </main>
      ) : (
        // Rutas privadas: layout completo con Sidebar
        <div style={{ display: 'flex', flex: 1 }}>
          <Sidebar key={routeKey} isOpen={isMenuOpen} onClose={handleMenuClose} isMobile={isMobile} />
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
      )}
      {isTransportista && <BottomNavTransportista />}
    </div>
  );
}