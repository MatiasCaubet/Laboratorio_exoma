import { createBrowserRouter, Navigate } from 'react-router-dom';
import { Shell } from '@/layout';
import { RequireAuth, PublicOnly, IrAlInicio } from './guards';
import { NoEncontrada, ErrorDePagina } from '@/pages/NoEncontrada';
import { Login } from '@/pages/Login';
import { RegistroMedico } from '@/pages/RegistroMedico';
import { CambiarContrasena } from '@/pages/CambiarContrasena';
import { Verificar2FA } from '@/pages/Verificar2FA';
import { Avisos } from '@/pages/Avisos';
import { MiPerfil } from '@/pages/MiPerfil';

// Médico pages
import { AltaPaciente } from '@/pages/medico/AltaPaciente';
import { AltaEstudio } from '@/pages/medico/AltaEstudio';
import { MisEstudios } from '@/pages/medico/MisEstudios';
import { DetalleEstudio } from '@/pages/medico/DetalleEstudio';
import { InformacionFamiliar } from '@/pages/medico/InformacionFamiliar';
import { Cupones as MedicoCupones } from '@/pages/medico/Cupones';

// Paciente pages
import { Presupuesto } from '@/pages/paciente/Presupuesto';
import { Turno } from '@/pages/paciente/Turno';
import { Historial } from '@/pages/paciente/Historial';
import { Perfil as PacientePerfil } from '@/pages/paciente/Perfil';
import { SolicitudObraSocial } from '@/pages/paciente/SolicitudObraSocial';
import { ReclamoObraSocial } from '@/pages/paciente/ReclamoObraSocial';

// Admin pages
import { Bandeja as AdminBandeja } from '@/pages/admin/Bandeja';
import { Presupuestos } from '@/pages/admin/Presupuestos';
import { Muestras } from '@/pages/admin/Muestras';
import { Envios } from '@/pages/admin/Envios';

// Transportista pages
import { TransportistaLayout } from '@/pages/transportista/TransportistaLayout';
import { Recorrido } from '@/pages/transportista/Recorrido';
import { Historial as TransportistaHistorial } from '@/pages/transportista/Historial';
import { Perfil as TransportistaPerfil } from '@/pages/transportista/Perfil';
import { Parada } from '@/pages/transportista/Parada';

// Bioinformático pages
import { Bandeja as BioBandeja } from '@/pages/bioinformatico/Bandeja';
import { Informados } from '@/pages/bioinformatico/Informados';
import { Variantes } from '@/pages/bioinformatico/Variantes';

// Gerente pages
import { Catalogo } from '@/pages/gerente/Catalogo';
import { Cupones as GerenteCupones } from '@/pages/gerente/Cupones';
import { AltaUsuario } from '@/pages/admin/AltaUsuario';
import { Centros } from '@/pages/admin/Centros';
import { OrdenesDelDia } from '@/pages/admin/OrdenesDelDia';
import { TareasSistema } from '@/pages/admin/TareasSistema';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <Shell />,
    errorElement: <ErrorDePagina />,
    children: [
      { path: 'login', element: <PublicOnly><Login /></PublicOnly> },
      { path: 'login/2fa', element: <PublicOnly><Verificar2FA /></PublicOnly> },
      { path: 'registro/medico', element: <PublicOnly><RegistroMedico /></PublicOnly> },
      {
        path: '/',
        element: <RequireAuth />,
        children: [
          // «/» lleva al inicio del rol (decisión del usuario del 2026-12-04).
          { index: true, element: <IrAlInicio /> },
          { path: 'cambiar-contrasena', element: <CambiarContrasena /> },
          // Avisos internos de cualquier rol (ESC-48, Deseable)
          { path: 'avisos', element: <Avisos /> },
          { path: 'mi-perfil', element: <MiPerfil /> },
          // Médico
          {
            path: 'medico',
            element: <RequireAuth allowedRoles={['medico']} />,
            children: [
              { path: 'pacientes/alta', element: <AltaPaciente /> },
              { path: 'pacientes/:id/familia', element: <InformacionFamiliar /> },
              { path: 'estudios/alta', element: <AltaEstudio /> },
              { path: 'estudios', element: <MisEstudios /> },
              { path: 'estudios/:id', element: <DetalleEstudio /> },
              { path: 'cupones', element: <MedicoCupones /> },
            ],
          },
          // Paciente
          {
            path: 'paciente',
            element: <RequireAuth allowedRoles={['paciente']} />,
            children: [
              { path: 'presupuesto', element: <Presupuesto /> },
              { path: 'turno', element: <Turno /> },
              { path: 'historial', element: <Historial /> },
              { path: 'historial/:id', element: <Historial /> },
              { path: 'perfil', element: <PacientePerfil /> },
              { path: 'solicitud-obra-social', element: <SolicitudObraSocial /> },
              { path: 'reclamo-obra-social/:id_solicitud', element: <ReclamoObraSocial /> },
            ],
          },
          // Administrativo
          {
            path: 'admin',
            element: <RequireAuth allowedRoles={['administrativo']} />,
            children: [
              { path: 'bandeja', element: <AdminBandeja /> },
              { path: 'presupuestos', element: <Presupuestos /> },
              { path: 'muestras', element: <Muestras /> },
              { path: 'envios', element: <Envios /> },
              { path: 'usuarios/alta', element: <AltaUsuario /> },
              // Ruta anterior (D-33): sigue funcionando y lleva al alta de usuario.
              { path: 'transportistas/alta', element: <Navigate to="/admin/usuarios/alta" replace /> },
              { path: 'centros', element: <Centros /> },
              { path: 'ordenes-del-dia', element: <OrdenesDelDia /> },
              { path: 'tareas', element: <TareasSistema /> },
            ],
          },
          // Transportista
          {
            path: 'transportista',
            element: <RequireAuth allowedRoles={['transportista']} />,
            children: [
              {
                path: '',
                element: <TransportistaLayout />,
                children: [
                  { path: 'recorrido', element: <Recorrido /> },
                  { path: 'recorrido/:paradaId', element: <Parada /> },
                  { path: 'historial', element: <TransportistaHistorial /> },
                  { path: 'perfil', element: <TransportistaPerfil /> },
                ],
              },
            ],
          },
          // Bioinformático
          {
            path: 'bioinformatico',
            element: <RequireAuth allowedRoles={['bioinformatico']} />,
            children: [
              { path: 'bandeja', element: <BioBandeja /> },
              { path: 'informados', element: <Informados /> },
              { path: 'variantes/:estudioId', element: <Variantes /> },
            ],
          },
          // Gerente
          {
            path: 'gerente',
            element: <RequireAuth allowedRoles={['gerente']} />,
            children: [
              { path: 'catalogo', element: <Catalogo /> },
              { path: 'cupones', element: <GerenteCupones /> },
            ],
          },
          // Director/a del laboratorio (D-41): solo el tablero de métricas. Carga diferida: los charts (Recharts) no
          // entran en el paquete de los demás roles.
          {
            path: 'director',
            element: <RequireAuth allowedRoles={['director']} />,
            children: [{
              path: 'tablero',
              lazy: async () => ({ Component: (await import('@/pages/director/Tablero')).Tablero }),
            }],
          },
          { path: '*', element: <NoEncontrada /> },
        ],
      },
    ],
  },
]);