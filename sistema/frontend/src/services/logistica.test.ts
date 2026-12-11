// Tests para logisticaService (frontend)
import { logisticaService } from './logistica';
import { api } from './api';

// Mock del módulo api
jest.mock('./api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
    descargar: jest.fn(),
  },
}));

import { api } from './api';

describe('logisticaService', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('obtenerEstadoScheduler', () => {
    it('debe llamar al endpoint correcto', async () => {
      const mockEstado = {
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

      (api.get as jest.Mock).mockResolvedValue(mockEstado);

      const resultado = await logisticaService.obtenerEstadoScheduler();

      expect(api.get).toHaveBeenCalledWith('/logistica/scheduler/estado');
      expect(resultado).toEqual(mockEstado);
    });

    it('debe manejar error de red', async () => {
      (api.get as jest.Mock).mockRejectedValue(new Error('Network Error'));

      await expect(logisticaService.obtenerEstadoScheduler()).rejects.toThrow('Network Error');
    });

    it('debe manejar respuesta 401', async () => {
      const error = new Error('Unauthorized');
      (error as any).status = 401;
      (api.get as jest.Mock).mockRejectedValue(error);

      await expect(logisticaService.obtenerEstadoScheduler()).rejects.toThrow();
    });
  });

  describe('programarRetiro', () => {
    it('debe enviar payload correcto', async () => {
      const mockResponse = {
        id_sample_set: 1,
        fecha_hora_retiro_fedex: '2026-12-11T10:00:00-03:00',
        url_retiro_fedex: 'https://fedex.example/retiros/abc123',
        retiro_fedex_simulado: false,
      };

      (api.post as jest.Mock).mockResolvedValue(mockResponse);

      const resultado = await logisticaService.programarRetiro(1, '2026-12-11T10:00:00-03:00', 'La Plata');

      expect(api.post).toHaveBeenCalledWith('/logistica/sample-sets/1/retiro', {
        fecha_hora: '2026-12-11T10:00:00-03:00',
        lugar: 'La Plata',
      });
      expect(resultado).toEqual(mockResponse);
    });

    it('debe manejar error 409 (lote ya tiene retiro)', async () => {
      const error = new Error('El lote ya tiene un retiro programado.');
      (error as any).status = 409;
      (api.post as jest.Mock).mockRejectedValue(error);

      await expect(logisticaService.programarRetiro(1, '2026-12-11T10:00:00-03:00', 'LP')).rejects.toThrow();
    });
  });

  describe('marcarEnViaje', () => {
    it('debe llamar al endpoint correcto', async () => {
      const mockResponse = {
        id_sample_set: 1,
        localizacion: 'EN_VIAJE',
      };

      (api.post as jest.Mock).mockResolvedValue(mockResponse);

      const resultado = await logisticaService.marcarEnViaje(1);

      expect(api.post).toHaveBeenCalledWith('/logistica/sample-sets/1/en-viaje', {});
      expect(resultado).toEqual(mockResponse);
    });
  });

  describe('registrarLlegada', () => {
    it('debe llamar al endpoint sin payload', async () => {
      const mockResponse = {
        recibidas: [{ id_muestra: 1 }, { id_muestra: 2 }],
        lotes: [{ id_sample_set: 1 }],
      };

      (api.post as jest.Mock).mockResolvedValue(mockResponse);

      const resultado = await logisticaService.registrarLlegada();

      expect(api.post).toHaveBeenCalledWith('/logistica/llegadas', {});
      expect(resultado).toEqual(mockResponse);
    });
  });
});