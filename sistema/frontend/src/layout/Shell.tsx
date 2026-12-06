import { Outlet, useLocation } from 'react-router-dom';
import { Header } from './Header';
import { Sidebar } from './Sidebar';
import { BottomNavTransportista } from './BottomNavTransportista';
import { ChatbotFlotante } from '@/components/chatbot/ChatbotFlotante';
import { Toaster } from '@/components/ui';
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
  // Solo el cambio forzado del primer acceso (ESC-05) se muestra sin menú; el voluntario queda dentro del Shell.
  const isCambiarContrasena = location.pathname === '/cambiar-contrasena' && Boolean(user?.debe_cambiar_contrasena);
  const isPublicRoute = isLogin || isRegistroMedico || isCambiarContrasena;

  // La key por ruta cierra el menú y reinicia la entrada sutil de cada página.
  const routeKey = location.pathname;

  const handleMenuClick = () => setIsMenuOpen(!isMenuOpen);
  const handleMenuClose = () => setIsMenuOpen(false);

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <a href="#main-content" className="skip-link">
        Saltar al contenido principal
      </a>
      {/* El login ocupa la pantalla completa: tiene su propia marca */}
      {!isLogin && <Header key={routeKey} onMenuClick={handleMenuClick} isMobile={isMobile} isMenuOpen={isMenuOpen} />}
      {isLogin ? (
        <main id="main-content" style={{ flex: 1, display: 'flex' }}>
          <Outlet />
        </main>
      ) : isPublicRoute ? (
        <main id="main-content" className="container main-content main-publico">
          <div key={routeKey} className="page-enter" style={{ width: '100%', display: 'flex', justifyContent: 'center' }}>
            <Outlet />
          </div>
        </main>
      ) : (
        <div style={{ display: 'flex', flex: 1 }}>
          <Sidebar key={routeKey} isOpen={isMenuOpen} onClose={handleMenuClose} isMobile={isMobile} />
          <main
            id="main-content"
            className="container main-content"
            style={{ flex: '999 1 560px', minWidth: 0, paddingBottom: isTransportista && isMobile ? 100 : 32 }}
          >
            <div key={routeKey} className="page-enter">
              <Outlet />
            </div>
          </main>
        </div>
      )}
      {/* En escritorio el Transportista navega con el menú lateral; la barra inferior es solo para el celular. */}
      {isTransportista && isMobile && !isPublicRoute && <BottomNavTransportista />}
      <Toaster position="top-right" richColors closeButton />
      {/* Chatbot de pacientes (ESC-34): fuera del Outlet, así la conversación sigue al navegar. */}
      {user?.rol === 'paciente' && !isPublicRoute && <ChatbotFlotante key={user.id_usuario} />}
    </div>
  );
}
