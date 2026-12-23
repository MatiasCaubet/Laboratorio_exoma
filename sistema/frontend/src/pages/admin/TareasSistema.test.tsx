// Tests para componente TareasSistema (scheduler FedEx)
import { render, screen, waitFor, act, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import { TareasSistema } from './TareasSistema';
import { logisticaService } from '@/services/logistica';
import { useSimulacionesActivas } from '@/hooks/useSimulaciones';
import { useAuth } from '@/hooks/useAuth';
import { ConfirmarProvider } from '@/components/ui/ConfirmDialog';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';

// Mocks
jest.mock('@/services/logistica');
jest.mock('@/hooks/useSimulaciones');
jest.mock('@/hooks/useAuth');
// Mock api to avoid import.meta.env issues in test environment
jest.mock('@/services/api', () => ({
  API_BASE: '/api',
}));

const mockUseSimulacionesActivas = useSimulacionesActivas as jest.Mock;
const mockUseAuth = useAuth as jest.Mock;

const mockUser = {
  id_usuario: 1,
  login: 'admin_test',
  nombre_completo: 'Admin Test',
  rol: 'administrativo',
  email: 'admin@test.com',
  debe_cambiar_contrasena: false,
};

const mockSchedulerEstado = {
  activo: true,
  jobs: [
    {
      id: 'consultar_retiros_fedex',
      name: 'Consulta periódica de retiros FedEx (D-24)',
      next_run_time: '2026-12-11T10:00:00-03:00',
      trigger: 'interval[0:05:00]',
    },
  ],
  proximo_fedex: '2026-12-11T10:00:00-03:00',
};

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <BrowserRouter>
        <QueryClientProvider client={queryClient}>
          <ConfirmarProvider>
            {children}
          </ConfirmarProvider>
        </QueryClientProvider>
      </BrowserRouter>
    );
  }
  return Wrapper;
};

beforeEach(() => {
  jest.clearAllMocks();
  mockUseSimulacionesActivas.mockReturnValue(true);
  mockUseAuth.mockReturnValue({
    user: mockUser,
    loading: false,
  });
  (logisticaService.obtenerEstadoScheduler as jest.Mock).mockResolvedValue(mockSchedulerEstado);
});

describe('TareasSistema - Scheduler FedEx', () => {
  it('renderiza card del polling FedEx', async () => {
    render(<TareasSistema />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('Polling automático de FedEx (D-24)')).toBeInTheDocument();
    });
  });

  it('muestra estado Activo cuando scheduler activo', async () => {
    render(<TareasSistema />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('Activo')).toBeInTheDocument();
      expect(screen.getByText(/Próxima consulta:/)).toBeInTheDocument();
    });
  });

  it('muestra jobs del scheduler', async () => {
    render(<TareasSistema />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('Consulta periódica de retiros FedEx (D-24)')).toBeInTheDocument();
      expect(screen.getByText(/Próxima:/)).toBeInTheDocument();
    });
  });

  it('muestra ícono de estado dentro de la fila del job', async () => {
    render(<TareasSistema />, { wrapper: createWrapper() });

    await waitFor(() => {
      // Buscar la fila del job por su nombre y verificar que contiene un SVG (ícono)
      const jobRow = screen.getByText('Consulta periódica de retiros FedEx (D-24)').closest('div');
      const svg = jobRow?.querySelector('svg');
      expect(svg).toBeInTheDocument();
    });
  });

  it('muestra Loader2 en botón Actualizar mientras carga', async () => {
    (logisticaService.obtenerEstadoScheduler as jest.Mock).mockImplementation(
      () => new Promise(() => {}) // Nunca resuelve
    );
    
    render(<TareasSistema />, { wrapper: createWrapper() });

    // El botón Actualizar muestra Loader2 cuando isLoading=true
    const botonActualizar = screen.getByText('Actualizar');
    expect(botonActualizar).toHaveAttribute('aria-busy', 'true');
  });

  it('muestra estado Inactivo cuando scheduler inactivo', async () => {
    (logisticaService.obtenerEstadoScheduler as jest.Mock).mockResolvedValue({
      activo: false,
      jobs: [],
      proximo_fedex: null,
    });

    render(<TareasSistema />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('Inactivo')).toBeInTheDocument();
    });
  });

  it('botón Actualizar recarga estado', async () => {
    const mockEstadoInicial = { ...mockSchedulerEstado, activo: true };
    const mockEstadoActualizado = { ...mockSchedulerEstado, activo: false };
    
    (logisticaService.obtenerEstadoScheduler as jest.Mock)
      .mockResolvedValueOnce(mockEstadoInicial)
      .mockResolvedValueOnce(mockEstadoActualizado);

    render(<TareasSistema />, { wrapper: createWrapper() });

    await waitFor(() => {
      expect(screen.getByText('Activo')).toBeInTheDocument();
    });

    const botonActualizar = screen.getByText('Actualizar');
    act(() => {
      fireEvent.click(botonActualizar);
    });

    await waitFor(() => {
      expect(screen.getByText('Inactivo')).toBeInTheDocument();
    });
  });

  it('muestra un solo Alert cuando simulaciones inactivas', async () => {
    mockUseSimulacionesActivas.mockReturnValue(false);
    render(<TareasSistema />, { wrapper: createWrapper() });

    // Solo debe haber un Alert (el duplicado de la línea 158 fue eliminado)
    const alerts = await screen.findAllByText('Las tareas de demostración no están activadas en este servidor.');
    expect(alerts).toHaveLength(1);
  });
});