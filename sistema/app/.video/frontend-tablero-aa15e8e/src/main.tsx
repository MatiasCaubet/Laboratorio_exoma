import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router-dom'
import { AuthProvider } from '@/hooks/useAuth'
import { PreferenciasProvider } from '@/hooks/usePreferencias'
import { router } from '@/routes'
import { ConfirmarProvider, TooltipProvider } from '@/components/ui'
import './styles/global.css'

createRoot(document.getElementById('root')!).render(
  <PreferenciasProvider>
    <AuthProvider>
      <TooltipProvider delayDuration={300}>
        <ConfirmarProvider>
          <RouterProvider router={router} />
        </ConfirmarProvider>
      </TooltipProvider>
    </AuthProvider>
  </PreferenciasProvider>
)