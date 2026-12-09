// Presupuestos y decisiones de obra social (Administrativo).
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import {

  Alert, Button, Card, Input, Modal, PageHeader, Paginador, SectionHeader, Skeleton, Table, Tag, useConfirmar,

} from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { listarEstudiosAdministrativo } from '@/services/estudios';
import { listarSolicitudes, autorizarSolicitud, rechazarSolicitud, presentarReclamo, descargarReclamoArchivo, listarEstudiosConDecisiones } from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';
import { avisarExito } from '@/lib/toast';
import { codigoEstudio, moneda } from '@/lib/formato';
import { soloDigitos } from '@/lib/validaciones';
import { TAMANIO_PAGINA } from '@/lib/paginacion';
import { parametrosPresupuestosEmitidos } from './presupuestosUtils';
import type { EstudioConDecisiones, EstudioAdministrativoOut, EstudioListOut, SolicitudOut } from '@/types';

const BASE_USD = 500;
const GEN_EXTRA_USD = 30;
const GENES_INCLUIDOS = 5;
const MOTIVO_MIN = 3;
const MOTIVO_MAX = 500;

type PendientesSetters = {
  setCargandoPagina: (v: boolean) => void;
  setPendientes: (v: EstudioAdministrativoOut[] | null) => void;
  setTotalPendientes: (v: number) => void;
  setPaginaPendientes: (v: number) => void;
};

type PendientesRefs = {
  pendientesRequest: { current: number };
  paginaPendientes: { current: number };
};

function DetalleGenes({ titulo, genes }: { titulo: string; genes: string[] }) {
  return (
    <section className="rounded-md border border-[var(--color-divider)] p-3" aria-label={titulo}>
      <div className="flex items-center justify-between gap-2">
        <h3 className="m-0 text-sm font-semibold">{titulo}</h3>
        <Tag variant="muted">{genes.length}</Tag>
      </div>
      <div className="mt-2">
        {genes.length === 0 ? (
          <p className="m-0 text-sm text-muted-foreground">Ninguno.</p>
        ) : (
          <ul className="m-0 flex max-h-24 list-none flex-wrap gap-1 overflow-y-auto p-0 pr-1">
            {genes.map((gen) => <li key={gen}><Tag variant="muted" className="font-mono">{gen}</Tag></li>)}
          </ul>
        )}
      </div>
    </section>
  );
}

/** Carga una página de pendientes ignorando respuestas fuera de orden (último pedido gana). */
function ejecutarCargarPendientes(
  numero: number,
  refs: PendientesRefs,
  setters: PendientesSetters,
): Promise<void> {
  refs.pendientesRequest.current = refs.pendientesRequest.current + 1;
  const miPedido = refs.pendientesRequest.current;
  setters.setCargandoPagina(true);
  return (async () => {
    try {
      const res = await listarEstudiosAdministrativo({
        estado: 'Creado',
        con_presupuesto: false,
        pagina: numero,
        por_pagina: TAMANIO_PAGINA,
      });
      if (miPedido !== refs.pendientesRequest.current) return;
      setters.setPendientes(res.items);
      setters.setTotalPendientes(res.count);
      setters.setPaginaPendientes(numero);
      refs.paginaPendientes.current = numero;
      if (res.items.length === 0 && numero > 1 && res.count > 0) {
        const ultima = Math.max(1, Math.ceil(res.count / TAMANIO_PAGINA));
        await ejecutarCargarPendientes(ultima, refs, setters);
      }
    } catch {
      if (miPedido !== refs.pendientesRequest.current) return;
      // Fallo: no se pisan pendientes ni totalPendientes. El Alert global de error de la pantalla (si lo hay) da cuenta del error.
    } finally {
      if (miPedido === refs.pendientesRequest.current) {
        setters.setCargandoPagina(false);
      }
    }
  })();
}

/** Carga una página de presupuestos emitidos ignorando respuestas fuera de orden (último pedido gana). */
function ejecutarCargarPresupuestosEmitidos(
  numero: number,
  refs: { presupuestosEmitidosRequest: { current: number }; paginaPresupuestosEmitidos: { current: number } },
  setters: {
    setCargandoPresupuestosEmitidos: (v: boolean) => void;
    setPresupuestosEmitidos: (v: EstudioListOut[] | null) => void;
    setTotalPresupuestosEmitidos: (v: number) => void;
    setPaginaPresupuestosEmitidos: (v: number) => void;
  },
): Promise<void> {
  refs.presupuestosEmitidosRequest.current = refs.presupuestosEmitidosRequest.current + 1;
  const miPedido = refs.presupuestosEmitidosRequest.current;
  setters.setCargandoPresupuestosEmitidos(true);
  return (async () => {
    try {
      const res = await listarEstudiosAdministrativo(
        parametrosPresupuestosEmitidos(numero, TAMANIO_PAGINA),
      );
      if (miPedido !== refs.presupuestosEmitidosRequest.current) return;
      setters.setPresupuestosEmitidos(res.items);
      setters.setTotalPresupuestosEmitidos(res.count);
      setters.setPaginaPresupuestosEmitidos(numero);
      refs.paginaPresupuestosEmitidos.current = numero;
      if (res.items.length === 0 && numero > 1 && res.count > 0) {
        const ultima = Math.max(1, Math.ceil(res.count / TAMANIO_PAGINA));
        await ejecutarCargarPresupuestosEmitidos(ultima, refs, setters);
      }
    } catch {
      if (miPedido !== refs.presupuestosEmitidosRequest.current) return;
      // Fallo: no se pisan presupuestosEmitidos ni totalPresupuestosEmitidos.
    } finally {
      if (miPedido === refs.presupuestosEmitidosRequest.current) {
        setters.setCargandoPresupuestosEmitidos(false);
      }
    }
  })();
}

/** Carga una página de estudios con decisiones ignorando respuestas fuera de orden (último pedido gana). */
function ejecutarCargarDecisiones(
  numero: number,
  refs: { decisionesRequest: { current: number }; paginaDecisiones: { current: number } },
  setters: {
    setCargandoDecisiones: (v: boolean) => void;
    setEstudiosConDecisiones: (v: EstudioConDecisiones[] | null) => void;
    setTotalDecisiones: (v: number) => void;
    setPaginaDecisiones: (v: number) => void;
  },
): Promise<void> {
  refs.decisionesRequest.current = refs.decisionesRequest.current + 1;
  const miPedido = refs.decisionesRequest.current;
  setters.setCargandoDecisiones(true);
  return (async () => {
    try {
      const res = await listarEstudiosConDecisiones(numero);
      if (miPedido !== refs.decisionesRequest.current) return;
      setters.setEstudiosConDecisiones(res.items);
      setters.setTotalDecisiones(res.count);
      setters.setPaginaDecisiones(numero);
      refs.paginaDecisiones.current = numero;
      if (res.items.length === 0 && numero > 1 && res.count > 0) {
        const ultima = Math.max(1, Math.ceil(res.count / TAMANIO_PAGINA));
        await ejecutarCargarDecisiones(ultima, refs, setters);
      }
    } catch {
      if (miPedido !== refs.decisionesRequest.current) return;
    } finally {
      if (miPedido === refs.decisionesRequest.current) {
        setters.setCargandoDecisiones(false);
      }
    }
  })();
}

export function Presupuestos() {
  const { emitirPresupuesto, loading, error } = useGestionEconomica();
  const confirmar = useConfirmar();

  const [pendientes, setPendientes] = useState<EstudioAdministrativoOut[] | null>(null);
  const [estudiosConDecisiones, setEstudiosConDecisiones] = useState<EstudioConDecisiones[] | null>(null);
  const [elegido, setElegido] = useState<EstudioAdministrativoOut | null>(null);
  const [genesAdicionales, setGenesAdicionales] = useState(0);

  // ===== Paginación: Pendientes de presupuesto =====
  const [paginaPendientes, setPaginaPendientes] = useState(1);
  const [totalPendientes, setTotalPendientes] = useState(0);
  const [cargandoPagina, setCargandoPagina] = useState(false);
  const pendientesRequestRef = useRef(0);
  const paginaPendientesRef = useRef(1);

  // ===== Paginación: Presupuesto emitido, a la espera del paciente =====
  const [presupuestosEmitidos, setPresupuestosEmitidos] = useState<EstudioListOut[] | null>(null);
  const [paginaPresupuestosEmitidos, setPaginaPresupuestosEmitidos] = useState(1);
  const [totalPresupuestosEmitidos, setTotalPresupuestosEmitidos] = useState(0);
  const [cargandoPresupuestosEmitidos, setCargandoPresupuestosEmitidos] = useState(false);
  const presupuestosEmitidosRequestRef = useRef(0);
  const paginaPresupuestosEmitidosRef = useRef(1);

  // ===== Paginación: Decisiones de autorización por estudio =====
  const [paginaDecisiones, setPaginaDecisiones] = useState(1);
  const [totalDecisiones, setTotalDecisiones] = useState(0);
  const [cargandoDecisiones, setCargandoDecisiones] = useState(false);
  const decisionesRequestRef = useRef(0);
  const paginaDecisionesRef = useRef(1);
  const abrirAutorizarRef = useRef(0);

  // Estados de apertura de tarjetas plegables
  const [abierto, setAbierto] = useState<{ pendientes: boolean; emitidos: boolean; decisiones: boolean }>({
    pendientes: true,
    emitidos: false,
    decisiones: false,
  });
  const [estudiosAbiertos, setEstudiosAbiertos] = useState<Set<number>>(new Set());

  const toggleEstudioAbierto = (id: number, abierto: boolean) => {
    setEstudiosAbiertos(prev => {
      if (prev.has(id) === abierto) return prev;
      const s = new Set(prev);
      if (abierto) s.add(id);
      else s.delete(id);
      return s;
    });
  };


  // ===== FLUJO NUEVO: Solicitudes pendientes =====
  const [solicitudesPendientes, setSolicitudesPendientes] = useState<SolicitudOut[]>([]);
  const [cargandoSolicitudes, setCargandoSolicitudes] = useState(true);
  const [errorSolicitudes, setErrorSolicitudes] = useState<string | null>(null);
  const [procesandoId, setProcesandoId] = useState<number | null>(null);
  const [rechazarDialog, setRechazarDialog] = useState<{ idSolicitud: number; abierto: boolean }>({ idSolicitud: 0, abierto: false });
  const [motivoRechazo, setMotivoRechazo] = useState('');
  const [errorRechazo, setErrorRechazo] = useState<string | null>(null);
  const [autorizarDialog, setAutorizarDialog] = useState<{ idSolicitud: number; abierto: boolean; porcentaje: number | null; obraSocial: string | null }>({ idSolicitud: 0, abierto: false, porcentaje: null, obraSocial: null });
  const [porcentajeInput, setPorcentajeInput] = useState('');
  const [errorAutorizar, setErrorAutorizar] = useState<string | null>(null);

  // ===== FLUJO NUEVO: Reclamos en_reclamo =====
  const [solicitudesEnReclamo, setSolicitudesEnReclamo] = useState<SolicitudOut[]>([]);
  const [cargandoEnReclamo, setCargandoEnReclamo] = useState(true);
  const [errorEnReclamo, setErrorEnReclamo] = useState<string | null>(null);
  const [procesandoPresentarId, setProcesandoPresentarId] = useState<number | null>(null);
  const [procesandoDescargaId, setProcesandoDescargaId] = useState<number | null>(null);

  const cargarSolicitudesEnReclamo = useCallback(async (): Promise<SolicitudOut[]> => {
    try {
      setCargandoEnReclamo(true);
      setErrorEnReclamo(null);
      const data = await listarSolicitudes({ estado: 'en_reclamo', por_pagina: 100 });
      setSolicitudesEnReclamo(data);
      return data;
    } catch (e) {
      setErrorEnReclamo(e instanceof ApiError ? e.detail : 'No se pudo cargar la lista de reclamos.');
      return [];
    } finally {
      setCargandoEnReclamo(false);
    }
  }, []);

  useEffect(() => {
    const cargar = async () => {
      await cargarSolicitudesEnReclamo();
    };
    cargar();
  }, [cargarSolicitudesEnReclamo]);

  const cargarSolicitudesPendientes = useCallback(async () => {
    try {
      const data = await listarSolicitudes({ estado: 'pendiente', por_pagina: 100 });
      setSolicitudesPendientes(data);
    } catch (e) {
      setErrorSolicitudes(e instanceof ApiError ? e.detail : 'No se pudo cargar la lista de solicitudes.');
    } finally {
      setCargandoSolicitudes(false);
    }
  }, []);

  useEffect(() => {
    const cargar = async () => {
      await cargarSolicitudesPendientes();
    };
    cargar();
  }, [cargarSolicitudesPendientes]);

  const handleAutorizar = async (idSolicitud: number) => {
    setProcesandoId(idSolicitud);
    setErrorSolicitudes(null);
    try {
      await autorizarSolicitud(idSolicitud);
      // Sacar la fila de la lista
      setSolicitudesPendientes(prev => prev.filter(s => s.id_solicitud !== idSolicitud));
      await cargarDecisiones(paginaDecisionesRef.current);
    } catch (e) {
      setErrorSolicitudes(e instanceof ApiError ? e.detail : 'No se pudo autorizar la solicitud.');
      cargarSolicitudesPendientes(); // recargar para sincronizar estado
    } finally {
      setProcesandoId(null);
    }
  };

  const abrirRechazar = (idSolicitud: number) => {
    setRechazarDialog({ idSolicitud, abierto: true });
    setMotivoRechazo('');
    setErrorRechazo(null);
  };

  const cerrarRechazar = () => {
    setRechazarDialog({ idSolicitud: 0, abierto: false });
    setMotivoRechazo('');
  };

  const confirmarRechazar = async () => {
    const motivo = motivoRechazo.trim();
    if (!motivo) return;
    const { idSolicitud } = rechazarDialog;
    setProcesandoId(idSolicitud);
    setErrorRechazo(null);
    try {
      await rechazarSolicitud(idSolicitud, motivo);
      setSolicitudesPendientes(prev => prev.filter(s => s.id_solicitud !== idSolicitud));
      setSolicitudesEnReclamo(prev => prev.filter(s => s.id_solicitud !== idSolicitud));
      cerrarRechazar();
      await cargarDecisiones(paginaDecisionesRef.current);
    } catch (e) {
      setErrorRechazo(e instanceof ApiError ? e.detail : 'No se pudo rechazar la solicitud.');
    } finally {
      setProcesandoId(null);
    }
  };

  const handlePresentar = async (idSolicitud: number) => {
    setProcesandoPresentarId(idSolicitud);
    setErrorEnReclamo(null);
    try {
      const actualizada = await presentarReclamo(idSolicitud);
      setSolicitudesEnReclamo(prev => prev.map(s =>
        s.id_solicitud === idSolicitud ? actualizada : s
      ));
    } catch (e) {
      setErrorEnReclamo(e instanceof ApiError ? e.detail : 'No se pudo presentar el reclamo.');
      cargarSolicitudesEnReclamo();
    } finally {
      setProcesandoPresentarId(null);
    }
  };

  const handleDescargarPDF = async (idSolicitud: number, nombreArchivo: string) => {
    setProcesandoDescargaId(idSolicitud);
    try {
      await descargarReclamoArchivo(idSolicitud, nombreArchivo);
    } catch (e) {
      setErrorEnReclamo(e instanceof ApiError ? e.detail : 'No se pudo descargar el PDF del reclamo.');
    } finally {
      setProcesandoDescargaId(null);
    }
  };

  const abrirAutorizar = async (s: SolicitudOut) => {
    // Evitar doble click mientras se recarga la lista de reclamos.
    abrirAutorizarRef.current = abrirAutorizarRef.current + 1;
    const miPedido = abrirAutorizarRef.current;
    setErrorAutorizar(null);
    try {
      const refrescada = await cargarSolicitudesEnReclamo();
      if (miPedido !== abrirAutorizarRef.current) return;
      const actualizada = refrescada.find(x => x.id_solicitud === s.id_solicitud) ?? s;
      const porcentaje = actualizada.porcentaje_cobertura_defecto == null
        ? null
        : Number(actualizada.porcentaje_cobertura_defecto);
      setAutorizarDialog({ idSolicitud: actualizada.id_solicitud, abierto: true, porcentaje, obraSocial: actualizada.obra_social_nombre ?? null });
      setPorcentajeInput(porcentaje === null ? '' : String(porcentaje));
    } catch {
      if (miPedido !== abrirAutorizarRef.current) return;
      // Fallo de recarga: usamos la fila original y dejamos el input vacío si no hay dato.
      const porcentaje = s.porcentaje_cobertura_defecto == null
        ? null
        : Number(s.porcentaje_cobertura_defecto);
      setAutorizarDialog({ idSolicitud: s.id_solicitud, abierto: true, porcentaje, obraSocial: s.obra_social_nombre ?? null });
      setPorcentajeInput(porcentaje === null ? '' : String(porcentaje));
    }
  };

  const cerrarAutorizar = () => {
    setAutorizarDialog({ idSolicitud: 0, abierto: false, porcentaje: null, obraSocial: null });
    setPorcentajeInput('');
  };

  const porcentajeValido = useMemo(() => {
    const n = Number(porcentajeInput);
    return Number.isInteger(n) && n >= 1 && n <= 100;
  }, [porcentajeInput]);

  const confirmarAutorizar = async () => {
    const { idSolicitud } = autorizarDialog;
    setProcesandoId(idSolicitud);
    setErrorAutorizar(null);
    try {
      await autorizarSolicitud(idSolicitud, porcentajeValido ? Number(porcentajeInput) : undefined);
      setSolicitudesEnReclamo(prev => prev.filter(s => s.id_solicitud !== idSolicitud));
      cerrarAutorizar();
      await cargarDecisiones(paginaDecisionesRef.current);
    } catch (e) {
      setErrorAutorizar(e instanceof ApiError ? e.detail : 'No se pudo autorizar la solicitud.');
      cargarSolicitudesEnReclamo();
    } finally {
      setProcesandoId(null);
    }
  };

  const cargarPendientes = useCallback(
    (numero: number) =>
      void ejecutarCargarPendientes(
        numero,
        { pendientesRequest: pendientesRequestRef, paginaPendientes: paginaPendientesRef },
        { setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes },
      ),
    [pendientesRequestRef, paginaPendientesRef, setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes],
  );

  const cargarDecisiones = useCallback(
    (numero: number) =>
      void ejecutarCargarDecisiones(
        numero,
        { decisionesRequest: decisionesRequestRef, paginaDecisiones: paginaDecisionesRef },
        { setCargandoDecisiones, setEstudiosConDecisiones, setTotalDecisiones, setPaginaDecisiones },
      ),
    [decisionesRequestRef, paginaDecisionesRef, setCargandoDecisiones, setEstudiosConDecisiones, setTotalDecisiones, setPaginaDecisiones],
  );

  const cargarPresupuestosEmitidos = useCallback(
    (numero: number) =>
      void ejecutarCargarPresupuestosEmitidos(
        numero,
        { presupuestosEmitidosRequest: presupuestosEmitidosRequestRef, paginaPresupuestosEmitidos: paginaPresupuestosEmitidosRef },
        { setCargandoPresupuestosEmitidos, setPresupuestosEmitidos, setTotalPresupuestosEmitidos, setPaginaPresupuestosEmitidos },
      ),
    [presupuestosEmitidosRequestRef, paginaPresupuestosEmitidosRef, setCargandoPresupuestosEmitidos, setPresupuestosEmitidos, setTotalPresupuestosEmitidos, setPaginaPresupuestosEmitidos],
  );

  const cargarDatos = useCallback(async () => {
    await Promise.all([
      ejecutarCargarPendientes(
        paginaPendientesRef.current,
        { pendientesRequest: pendientesRequestRef, paginaPendientes: paginaPendientesRef },
        { setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes },
      ),
      ejecutarCargarDecisiones(
        paginaDecisionesRef.current,
        { decisionesRequest: decisionesRequestRef, paginaDecisiones: paginaDecisionesRef },
        { setCargandoDecisiones, setEstudiosConDecisiones, setTotalDecisiones, setPaginaDecisiones },
      ),
      ejecutarCargarPresupuestosEmitidos(
        paginaPresupuestosEmitidosRef.current,
        { presupuestosEmitidosRequest: presupuestosEmitidosRequestRef, paginaPresupuestosEmitidos: paginaPresupuestosEmitidosRef },
        { setCargandoPresupuestosEmitidos, setPresupuestosEmitidos, setTotalPresupuestosEmitidos, setPaginaPresupuestosEmitidos },
      ),
    ]);
  }, [pendientesRequestRef, paginaPendientesRef, paginaDecisionesRef, decisionesRequestRef, presupuestosEmitidosRequestRef, paginaPresupuestosEmitidosRef, setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes, setCargandoDecisiones, setEstudiosConDecisiones, setTotalDecisiones, setPaginaDecisiones, setCargandoPresupuestosEmitidos, setPresupuestosEmitidos, setTotalPresupuestosEmitidos, setPaginaPresupuestosEmitidos]);

  useEffect(() => {
    void (async () => {
      await Promise.all([
        ejecutarCargarPendientes(
          paginaPendientesRef.current,
          { pendientesRequest: pendientesRequestRef, paginaPendientes: paginaPendientesRef },
          { setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes },
        ),
        ejecutarCargarDecisiones(
          paginaDecisionesRef.current,
          { decisionesRequest: decisionesRequestRef, paginaDecisiones: paginaDecisionesRef },
          { setCargandoDecisiones, setEstudiosConDecisiones, setTotalDecisiones, setPaginaDecisiones },
        ),
        ejecutarCargarPresupuestosEmitidos(
          paginaPresupuestosEmitidosRef.current,
          { presupuestosEmitidosRequest: presupuestosEmitidosRequestRef, paginaPresupuestosEmitidos: paginaPresupuestosEmitidosRef },
          { setCargandoPresupuestosEmitidos, setPresupuestosEmitidos, setTotalPresupuestosEmitidos, setPaginaPresupuestosEmitidos },
        ),
      ]);
    })();
  }, [pendientesRequestRef, paginaPendientesRef, paginaDecisionesRef, decisionesRequestRef, presupuestosEmitidosRequestRef, paginaPresupuestosEmitidosRef, setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes, setCargandoDecisiones, setEstudiosConDecisiones, setTotalDecisiones, setPaginaDecisiones, setCargandoPresupuestosEmitidos, setPresupuestosEmitidos, setTotalPresupuestosEmitidos, setPaginaPresupuestosEmitidos]);

  const abrirEmitir = (estudio: EstudioAdministrativoOut) => {
    setElegido(estudio);
    // ESC-57: la sugerencia del backend es max(0, |R ∪ M| - 5); H exclusivo no inventa un recargo (P-04 abierto).
    setGenesAdicionales(estudio.cantidad_genes_adicionales_sugerida);
  };

  const total = BASE_USD + genesAdicionales * GEN_EXTRA_USD;

  const emitir = async (e: FormEvent) => {
    e.preventDefault();
    if (!elegido) return;
    const ok = await confirmar({
      titulo: `¿Emitir el presupuesto de ${codigoEstudio(elegido.id)}?`,
      descripcion: `Total: ${moneda(total, 'USD')}. El paciente ${elegido.paciente} lo va a ver para elegir cómo pagar.`,
      confirmar: 'Emitir presupuesto',
    });
    if (!ok) return;
    const resultado = await emitirPresupuesto({
      id_estudio: elegido.id,
      cantidad_genes_adicionales: genesAdicionales,
    });
    if (resultado) {
      avisarExito('Presupuesto emitido', `${codigoEstudio(elegido.id)} · ${moneda(total, 'USD')}`);
      setElegido(null);
      await cargarDatos();
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Presupuestos y obras sociales"
        description="Emití los presupuestos (USD 500 hasta cinco genes y USD 30 por cada gen que exceda los cinco incluidos) y registrá la decisión de la obra social."
      />

      {/* ===== FLUJO NUEVO: Solicitudes de obra social pendientes ===== */}
      <Card>
        <SectionHeader title="Solicitudes de obra social pendientes" />
        {errorSolicitudes && (
          <Alert variant="danger" role="alert" style={{ marginBottom: '12px', display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
            <span>{errorSolicitudes}</span>
            <Button variant="ghost" size="sm" onClick={cargarSolicitudesPendientes}>Reintentar</Button>
          </Alert>
        )}
        {cargandoSolicitudes ? (
          <Skeleton etiqueta="Cargando solicitudes" />
        ) : solicitudesPendientes.length === 0 ? (
          <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: '24px' }}>
            No hay solicitudes pendientes de respuesta de obra social.
          </p>
        ) : (
          <Table
            columns={[
              { key: 'estudio', header: 'Estudio', render: (s: SolicitudOut) => `#${String(s.referencia_externa).padStart(4, '0')}` },
              { key: 'afiliado', header: 'N° de afiliado', render: (s: SolicitudOut) => s.numero_afiliado },
              { key: 'fecha', header: 'Fecha de creación', render: (s: SolicitudOut) => new Date(s.fecha_creacion).toLocaleDateString('es-AR') },
              {
                key: 'actions',
                header: 'Acciones',
                render: (s: SolicitudOut) => (
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={procesandoId === s.id_solicitud}
                      isLoading={procesandoId === s.id_solicitud}
                      onClick={() => handleAutorizar(s.id_solicitud)}
                    >
                      Autorizar
                    </Button>
                    <Button
                      variant="destructive"
                      size="sm"
                      disabled={procesandoId === s.id_solicitud}
                      onClick={() => abrirRechazar(s.id_solicitud)}
                    >
                      Rechazar
                    </Button>
                  </div>
                ),
              },
            ]}
            data={solicitudesPendientes}
            keyExtractor={(s) => String(s.id_solicitud)}
            emptyMessage="No hay solicitudes pendientes"
          />
        )}
      </Card>

      {/* ===== FLUJO NUEVO: Reclamos en_reclamo ===== */}
      <Card>
        <SectionHeader title="Reclamos en curso" />
        {errorEnReclamo && (
          <Alert variant="danger" role="alert" style={{ marginBottom: '12px', display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
            <span>{errorEnReclamo}</span>
            <Button variant="ghost" size="sm" onClick={cargarSolicitudesEnReclamo}>Reintentar</Button>
          </Alert>
        )}
        {cargandoEnReclamo ? (
          <Skeleton etiqueta="Cargando reclamos" />
        ) : solicitudesEnReclamo.length === 0 ? (
          <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: '24px' }}>
            No hay reclamos en curso.
          </p>
        ) : (
          <Table
            columns={[
              { key: 'estudio', header: 'Estudio', render: (s: SolicitudOut) => `#${String(s.referencia_externa).padStart(4, '0')}` },
              { key: 'afiliado', header: 'N° de afiliado', render: (s: SolicitudOut) => s.numero_afiliado },
              { key: 'fecha', header: 'Fecha de creación', render: (s: SolicitudOut) => new Date(s.fecha_creacion).toLocaleDateString('es-AR') },
              {
                key: 'presentacion',
                header: 'Presentado',
                render: (s: SolicitudOut) => s.demanda_presentada_en ? new Date(s.demanda_presentada_en).toLocaleDateString('es-AR') : '—',
              },
              {
                key: 'pdf',
                header: 'PDF',
                render: (s: SolicitudOut) => (
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={procesandoDescargaId === s.id_solicitud}
                    isLoading={procesandoDescargaId === s.id_solicitud}
                    onClick={() => handleDescargarPDF(s.id_solicitud, `reclamo-${s.id_solicitud}.pdf`)}
                  >
                    Descargar
                  </Button>
                ),
              },
              {
                key: 'acciones',
                header: 'Acciones',
                render: (s: SolicitudOut) => {
                  const yaPresentado = s.demanda_presentada_en !== null;
                  return yaPresentado ? (
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <Button
                        variant="primary"
                        size="sm"
                        disabled={procesandoId === s.id_solicitud}
                        isLoading={procesandoId === s.id_solicitud}
                        onClick={() => abrirAutorizar(s)}
                      >
                        Autorizar
                      </Button>
                      <Button
                        variant="destructive"
                        size="sm"
                        disabled={procesandoId === s.id_solicitud}
                        onClick={() => abrirRechazar(s.id_solicitud)}
                      >
                        Rechazar
                      </Button>
                    </div>
                  ) : (
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={procesandoPresentarId === s.id_solicitud}
                      isLoading={procesandoPresentarId === s.id_solicitud}
                      onClick={() => handlePresentar(s.id_solicitud)}
                    >
                      Presentar
                    </Button>
                  );
                },
              },
            ]}
            data={solicitudesEnReclamo}
            keyExtractor={(s) => String(s.id_solicitud)}
            emptyMessage="No hay reclamos en curso"
          />
        )}
      </Card>

      {/* Modal diálogo rechazar (inline, no window.confirm) */}
      {rechazarDialog.abierto && (
        <div
          style={{
            position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 9999, padding: '24px',
          }}
          onClick={cerrarRechazar}
          role="dialog"
          aria-modal="true"
          aria-labelledby="rechazar-titulo"
        >
          <div
            style={{
              background: 'var(--color-card-bg)', borderRadius: '12px', boxShadow: '0 24px 80px rgba(0,0,0,0.25)',
              width: '100%', maxWidth: '420px', padding: '24px',
              display: 'flex', flexDirection: 'column', gap: '16px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <h3 id="rechazar-titulo" style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: '600' }}>Rechazar solicitud</h3>
            <p style={{ margin: 0, color: 'var(--color-text)', lineHeight: 1.5 }}>
              Ingresá el motivo del rechazo. La solicitud quedará rechazada.
            </p>
            {errorRechazo && (
              <Alert variant="danger" style={{ marginTop: '8px', marginBottom: '8px' }}>
                {errorRechazo}
              </Alert>
            )}
            <label className="lbl" style={{ display: 'block' }}>
              Motivo
              <textarea
                className="in"
                rows={4}
                maxLength={MOTIVO_MAX}
                value={motivoRechazo}
                onChange={e => setMotivoRechazo(e.target.value)}
                placeholder="Motivo del rechazo..."
                required
              />
              <p style={{ marginTop: '6px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                {motivoRechazo.length}/{MOTIVO_MAX} · mínimo 3 caracteres
              </p>
            </label>
            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '8px' }}>
              <Button variant="ghost" type="button" onClick={cerrarRechazar}>Cancelar</Button>
              <Button variant="destructive" type="button" disabled={motivoRechazo.trim().length < MOTIVO_MIN} isLoading={procesandoId === rechazarDialog.idSolicitud} onClick={confirmarRechazar}>
                {procesandoId === rechazarDialog.idSolicitud ? 'Rechazando…' : 'Sí, rechazar'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Modal diálogo autorizar (inline, no window.confirm) */}
      {autorizarDialog.abierto && (
        <div
          style={{
            position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 9999, padding: '24px',
          }}
          onClick={cerrarAutorizar}
          role="dialog"
          aria-modal="true"
          aria-labelledby="autorizar-titulo"
        >
          <div
            style={{
              background: 'var(--color-card-bg)', borderRadius: '12px', boxShadow: '0 24px 80px rgba(0,0,0,0.25)',
              width: '100%', maxWidth: '420px', padding: '24px',
              display: 'flex', flexDirection: 'column', gap: '16px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <h3 id="autorizar-titulo" style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: '600' }}>Autorizar reclamo</h3>
            <p style={{ margin: 0, color: 'var(--color-text)', lineHeight: 1.5 }}>
              Obra social: {autorizarDialog.obraSocial ?? '—'}
            </p>
            <label className="lbl" style={{ display: 'block' }}>
              Porcentaje de cobertura (1-100)
              <Input
                className="in"
                type="number"
                min={1}
                max={100}
                value={porcentajeInput}
                onChange={e => setPorcentajeInput(e.target.value)}
                placeholder="Ej. 80"
                helperText={autorizarDialog.porcentaje === null
                  ? 'La obra social no informa cobertura: ingresala manualmente.'
                  : `Valor del catálogo: ${autorizarDialog.porcentaje}%`}
              />
            </label>
            {errorAutorizar && (
              <Alert variant="danger" style={{ marginTop: '8px', marginBottom: '8px' }}>
                {errorAutorizar}
              </Alert>
            )}
            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '8px' }}>
              <Button variant="ghost" type="button" onClick={cerrarAutorizar}>Cancelar</Button>
              <Button variant="primary" type="button" disabled={!porcentajeValido} isLoading={procesandoId === autorizarDialog.idSolicitud} onClick={confirmarAutorizar}>
                {procesandoId === autorizarDialog.idSolicitud ? 'Autorizando…' : 'Sí, autorizar'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className="p-0">
        <details open={abierto.pendientes} onToggle={(e) => { const open = e.currentTarget.open; if (abierto.pendientes === open) return; setAbierto(a => ({ ...a, pendientes: open })) }}>
          <summary className="flex items-center gap-2 cursor-pointer list-none [&::-webkit-details-marker]:hidden px-4 py-3 bg-[var(--color-muted)]">
            <span>{abierto.pendientes ? '▾' : '▸'}</span>
            Pendientes de presupuesto ({totalPendientes})
          </summary>
          <div className="px-4 pt-4">
            {pendientes === null ? <div className="p-4"><Skeleton etiqueta="Cargando estudios" /></div> : (
          <Table<EstudioAdministrativoOut>
            columns={[
              { key: 'id', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id)}</span> },
              { key: 'paciente', header: 'Paciente', render: (e) => e.paciente },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias || '—' },
              { key: 'genes', header: 'Genes obligatorios', render: (e) => e.cantidad_genes_requeridos },
              { key: 'manuales', header: 'Adicionales del médico', render: (e) => e.cantidad_genes_manuales },
              { key: 'considerados', header: 'Total para el precálculo', render: (e) => e.cantidad_genes_considerados },
              {
                key: 'hallazgos', header: 'Hallazgos secundarios', render: (e) => e.hallazgos === 'Sí'
                  ? `Sí · ${e.cantidad_genes_hallazgos_exclusivos} exclusivos`
                  : 'No'
              },
              {
                key: 'acciones', header: 'Acción', render: (e) => (
                  <Button size="sm" variant="primary" onClick={() => abrirEmitir(e)} disabled={loading}>Emitir presupuesto</Button>
                ),
              },
            ]}
            data={pendientes}
            keyExtractor={(e) => String(e.id)}
            emptyMessage="No hay estudios pendientes de presupuesto"
          />
        )}
        {pendientes !== null && (
          <Paginador
            pagina={paginaPendientes}
            total={totalPendientes}
            tamanio={TAMANIO_PAGINA}
            cargando={cargandoPagina}
            unidad="estudios"
            onCambiar={cargarPendientes}
          />
        )}
          </div>
        </details>
      </Card>

      {/* ===== Presupuesto emitido, a la espera del paciente ===== */}
      <Card className="p-0">
        <details open={abierto.emitidos} onToggle={(e) => { const open = e.currentTarget.open; if (abierto.emitidos === open) return; setAbierto(a => ({ ...a, emitidos: open })) }}>
          <summary className="flex items-center gap-2 cursor-pointer list-none [&::-webkit-details-marker]:hidden px-4 py-3 bg-[var(--color-muted)]">
            <span>{abierto.emitidos ? '▾' : '▸'}</span>
            Presupuesto emitido, a la espera del paciente ({totalPresupuestosEmitidos})
          </summary>
          <div className="px-4 pt-4">
            {presupuestosEmitidos === null ? (
              <div className="p-4"><Skeleton etiqueta="Cargando presupuestos emitidos" /></div>
            ) : presupuestosEmitidos.length === 0 ? (
              <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: '24px' }}>
                No hay estudios con presupuesto emitido.
              </p>
            ) : (
              <>
                <Table<EstudioListOut>
                  columns={[
                    { key: 'id', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id)}</span> },
                    { key: 'paciente', header: 'Paciente', render: (e) => e.paciente },
                  ]}
                  data={presupuestosEmitidos}
                  keyExtractor={(e) => String(e.id)}
                  emptyMessage="No hay estudios con presupuesto emitido."
                />
                <Paginador
                  pagina={paginaPresupuestosEmitidos}
                  total={totalPresupuestosEmitidos}
                  tamanio={TAMANIO_PAGINA}
                  cargando={cargandoPresupuestosEmitidos}
                  unidad="estudios"
                  onCambiar={cargarPresupuestosEmitidos}
                />
              </>
            )}
          </div>
        </details>
      </Card>

      <Modal isOpen={elegido !== null} onClose={() => setElegido(null)} title={`Presupuesto de ${elegido ? codigoEstudio(elegido.id) : ''}`}
        description={elegido ? `${elegido.paciente} · ${elegido.patologias || 'Sin patologías'}` : undefined}>
        <form onSubmit={emitir} className="flex flex-col gap-4">
          {elegido && (
            <>
              <DetalleGenes
                titulo="Genes obligatorios por patologías"
                genes={elegido.genes_requeridos}
              />
              <DetalleGenes
                titulo="Genes adicionales del médico"
                genes={elegido.genes_adicionales}
              />
              <DetalleGenes
                titulo="Hallazgos secundarios exclusivos"
                genes={elegido.genes_hallazgos_exclusivos}
              />
            </>
          )}
          <div className="flex items-center justify-between border-b border-[var(--color-divider)] pb-2 text-sm">
            <span>Estudio base (hasta {GENES_INCLUIDOS} genes considerados)</span><span className="tabular-nums">{moneda(BASE_USD, 'USD')}</span>
          </div>
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-[var(--color-divider)] pb-2 text-sm">
            <div className="w-64">
              <Input label="Genes que exceden los cinco incluidos" type="number" min={0} max={999} step={1} value={genesAdicionales}
                onChange={(e) => setGenesAdicionales(Math.min(999, Math.max(0, parseInt(soloDigitos(e.target.value, 3), 10) || 0)))}
                helperText={`× ${moneda(GEN_EXTRA_USD, 'USD')}. Sugeridos: ${elegido?.cantidad_genes_adicionales_sugerida ?? 0}. Podés revisar la cantidad antes de emitir.`} />
            </div>
            <span className="tabular-nums">{moneda(genesAdicionales * GEN_EXTRA_USD, 'USD')}</span>
          </div>
          <div className="flex items-center justify-between text-base font-semibold">
            <span>Total</span><span className="tabular-nums">{moneda(total, 'USD')}</span>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setElegido(null)}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={loading}>Emitir presupuesto</Button>
          </div>
        </form>
      </Modal>

      <Card className="p-0">
        <details open={abierto.decisiones} onToggle={(e) => { const open = e.currentTarget.open; if (abierto.decisiones === open) return; setAbierto(a => ({ ...a, decisiones: open })) }}>
          <summary className="flex items-center gap-2 cursor-pointer list-none [&::-webkit-details-marker]:hidden px-4 py-3 bg-[var(--color-muted)]">
            <span>{abierto.decisiones ? '▾' : '▸'}</span>
            Decisiones de autorización por estudio ({totalDecisiones})
          </summary>
          <div className="px-4 pt-4">
            {estudiosConDecisiones === null ? (
              <div className="p-4"><Skeleton etiqueta="Cargando decisiones" /></div>
            ) : estudiosConDecisiones.length === 0 ? (
              <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: '24px' }}>
                No hay estudios con decisiones de autorización registradas.
              </p>
            ) : (
              <>
                {estudiosConDecisiones.map((estudio) => (
                  <details key={estudio.id_estudio} open={estudiosAbiertos.has(estudio.id_estudio)} onToggle={(e) => toggleEstudioAbierto(estudio.id_estudio, e.currentTarget.open)} className="border border-[var(--color-divider)] rounded-md overflow-hidden">
                    <summary className="flex items-center gap-2 cursor-pointer list-none [&::-webkit-details-marker]:hidden px-4 py-3 bg-[var(--color-muted)] list-item">
                      <span>{estudiosAbiertos.has(estudio.id_estudio) ? '▾' : '▸'}</span>
                      <div>
                        <span className="font-mono">#{String(estudio.id_estudio).padStart(4, '0')}</span>{' · '}
                        <span>{estudio.ultima_decision}</span>{' · '}
                        <span>{estudio.ultima_decision_fecha ? new Date(estudio.ultima_decision_fecha).toLocaleDateString('es-AR') : '—'}</span>{' · '}
                        <span>{estudio.obra_social_nombre ?? '—'}</span>
                      </div>
                    </summary>
                    <div className="px-4 py-3 border-t border-[var(--color-divider)]">
                      <table className="w-full text-left text-sm">
                        <thead>
                          <tr>
                            <th className="font-semibold text-muted-foreground">Fecha</th>
                            <th className="font-semibold text-muted-foreground">Decisión</th>
                            <th className="font-semibold text-muted-foreground">Obra social</th>
                            <th className="font-semibold text-muted-foreground">Cobertura</th>
                            <th className="font-semibold text-muted-foreground">Motivo de rechazo</th>
                          </tr>
                        </thead>
                        <tbody>
                          {estudio.decisiones.map((d) => (
                            <tr key={d.id_autorizacion} className="border-b border-[var(--color-divider)]">
                              <td>{d.fecha_creacion ? new Date(d.fecha_creacion).toLocaleDateString('es-AR') : '—'}</td>
                              <td>
                                {d.resultado === 'Autorizada' ? <Tag variant="default">Autorizada</Tag> : <Tag variant="out">Rechazada</Tag>}
                              </td>
                              <td>{d.obra_social_nombre ?? '—'}</td>
                              <td>{d.porcentaje_cobertura == null ? '—' : `${Number(d.porcentaje_cobertura)}%`}</td>
                              <td>{d.motivo_rechazo ?? '—'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                ))}
                <Paginador
                  pagina={paginaDecisiones}
                  total={totalDecisiones}
                  tamanio={TAMANIO_PAGINA}
                  cargando={cargandoDecisiones}
                  unidad="estudios"
                  onCambiar={cargarDecisiones}
                />
              </>
            )}
          </div>
        </details>
      </Card>
    </div>
  );
}
