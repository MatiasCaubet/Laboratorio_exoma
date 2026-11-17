import { Outlet } from 'react-router-dom';
import { BottomNavTransportista } from '@/layout';
import { Header } from '@/layout';

export function TransportistaLayout() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <Header />
      <main
        style={{
          flex: 1,
          padding: '14px 16px',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
          paddingBottom: '100px',
        }}
        role="main"
      >
        <Outlet />
      </main>
      <BottomNavTransportista />
    </div>
  );
}