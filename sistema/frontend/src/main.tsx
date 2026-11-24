import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router-dom'
import { AuthProvider } from '@/hooks/useAuth'
import { PreferenciasProvider } from '@/hooks/usePreferencias'
import { router } from '@/routes'
import './styles/global.css'

createRoot(document.getElementById('root')!).render(
  <PreferenciasProvider>
    <AuthProvider>
      <RouterProvider router={router} />
    </AuthProvider>
  </PreferenciasProvider>
)