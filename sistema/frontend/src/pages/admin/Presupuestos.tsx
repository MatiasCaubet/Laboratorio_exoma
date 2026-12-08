// Presupuestos y decisiones de obra social (Administrativo).
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  Alert, Button, Card, Checkbox, Combobox, Input, Modal, PageHeader, Paginador, SectionHeader, Skeleton, Table, Tag, useConfirmar,
} from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { listarEstudiosAdministrativo } from '@/services/estudios';
import { listarSolicitudes, autorizarSolicitud, rechazarSolicitud, presentarReclamo, descargarReclamoArchivo } from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';
import { avisarExito } from '@/lib/toast';
import { codigoEstudio, fecha, moneda } from '@/lib/formato';
import { soloDigitos } from '@/lib/validaciones';
import { TAMANIO_PAGINA } from '@/lib/paginacion';
import type { Autorizacion, EstudioListOut, SolicitudOut } from '@/types';

const BASE_USD = 500;
const GEN_EXTRA_USD = 30;
const GENES_INCLUIDOS = 5;
const MOTIVO_MIN = 3;
const MOTIVO_MAX = 500;

type PendientesSetters = {
  setCargandoPagina: (v: boolean) => void;
  setPendientes: (v: EstudioListOut[] | null) => void;
  setTotalPendientes: (v: number) => void;
  setPaginaPendientes: (v: number) => void;
};

type PendientesRefs = {
  pendientesRequest: { current: number };
  paginaPendientes: { current: number };
};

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

export function Presupuestos() {
  const { emitirPresupuesto, listarObrasSociales, registrarAutorizacion, listarAutorizaciones, loading, error } = useGestionEconomica();
  const confirmar = useConfirmar();

  const [pendientes, setPendientes] = useState<EstudioListOut[] | null>(null);
  const [autorizaciones, setAutorizaciones] = useState<Autorizacion[]>([]);
  const [obrasSociales, setObrasSociales] = useState<Array<{ id: string; nombre: string }>>([]);
  const [elegido, setElegido] = useState<EstudioListOut | null>(null);
  const [genesAdicionales, setGenesAdicionales] = useState(0);
  const [hallazgos, setHallazgos] = useState(false);
  const [estudioDecision, setEstudioDecision] = useState('');
  const [obraSocialDecision, setObraSocialDecision] = useState('');
  const [registrando, setRegistrando] = useState<'Autorizada' | 'Rechazada' | null>(null);

  // ===== Paginación: Pendientes de presupuesto =====
  const [paginaPendientes, setPaginaPendientes] = useState(1);
  const [totalPendientes, setTotalPendientes] = useState(0);
  const [cargandoPagina, setCargandoPagina] = useState(false);
  const pendientesRequestRef = useRef(0);
  const paginaPendientesRef = useRef(1);

  // ===== FLUJO NUEVO: Solicitudes pendientes =====
  const [solicitudesPendientes, setSolicitudesPendientes] = useState<SolicitudOut[]>([]);
  const [cargandoSolicitudes, setCargandoSolicitudes] = useState(true);
  const [errorSolicitudes, setErrorSolicitudes] = useState<string | null>(null);
  const [procesandoId, setProcesandoId] = useState<number | null>(null);
  const [rechazarDialog, setRechazarDialog] = useState<{ idSolicitud: number; abierto: boolean }>({ idSolicitud: 0, abierto: false });
  const [motivoRechazo, setMotivoRechazo] = useState('');
  const [errorRechazo, setErrorRechazo] = useState<string | null>(null);
  const [autorizarDialog, setAutorizarDialog] = useState<{ idSolicitud: number; abierto: boolean; porcentaje: number | null; obraSocial: string | null }>({ idSolicitud: 0, abierto: false, porcentaje: null, obraSocial: null });
  const [errorAutorizar, setErrorAutorizar] = useState<string | null>(null);

  // ===== FLUJO NUEVO: Reclamos en_reclamo =====
  const [solicitudesEnReclamo, setSolicitudesEnReclamo] = useState<SolicitudOut[]>([]);
  const [cargandoEnReclamo, setCargandoEnReclamo] = useState(true);
  const [errorEnReclamo, setErrorEnReclamo] = useState<string | null>(null);
  const [procesandoPresentarId, setProcesandoPresentarId] = useState<number | null>(null);
  const [procesandoDescargaId, setProcesandoDescargaId] = useState<number | null>(null);

  const cargarSolicitudesEnReclamo = useCallback(async () => {
    try {
      setCargandoEnReclamo(true);
      setErrorEnReclamo(null);
      const data = await listarSolicitudes({ estado: 'en_reclamo', por_pagina: 100 });
      setSolicitudesEnReclamo(data);
    } catch (e) {
      setErrorEnReclamo(e instanceof ApiError ? e.detail : 'No se pudo cargar la lista de reclamos.');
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

  const abrirAutorizar = (s: SolicitudOut) => {
    const porcentaje = s.porcentaje_cobertura_defecto == null
      ? null
      : Number(s.porcentaje_cobertura_defecto);
    setAutorizarDialog({ idSolicitud: s.id_solicitud, abierto: true, porcentaje, obraSocial: s.obra_social_nombre ?? null });
    setErrorAutorizar(null);
  };

  const cerrarAutorizar = () => {
    setAutorizarDialog({ idSolicitud: 0, abierto: false, porcentaje: null, obraSocial: null });
  };

  const confirmarAutorizar = async () => {
    const { idSolicitud } = autorizarDialog;
    setProcesandoId(idSolicitud);
    setErrorAutorizar(null);
    try {
      await autorizarSolicitud(idSolicitud);
      setSolicitudesEnReclamo(prev => prev.filter(s => s.id_solicitud !== idSolicitud));
      cerrarAutorizar();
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

  const cargarDatos = useCallback(async () => {
    // Los pendientes pasan por la misma función que el paginador: si la página actual quedó vacía
    // (por ejemplo, al sacar el último estudio de la última página), vuelve a la última que existe.
    const [auths, os] = await Promise.all([
      listarAutorizaciones(),
      listarObrasSociales(),
      ejecutarCargarPendientes(
        paginaPendientesRef.current,
        { pendientesRequest: pendientesRequestRef, paginaPendientes: paginaPendientesRef },
        { setCargandoPagina, setPendientes, setTotalPendientes, setPaginaPendientes },
      ),
    ]);
    if (auths) setAutorizaciones(auths);
    if (os) setObrasSociales(os.items.map((o) => ({ id: o.id, nombre: o.nombre })));
  }, [listarAutorizaciones, listarObrasSociales]);

  useEffect(() => {
    void (async () => {
      const [res, auths, os] = await Promise.all([
        listarEstudiosAdministrativo({ estado: 'Creado', pagina: 1, por_pagina: TAMANIO_PAGINA }).catch(() => null),
        listarAutorizaciones(),
        listarObrasSociales(),
      ]);
      setPendientes(res ? res.items : []);
      setTotalPendientes(res ? res.count : 0);
      if (auths) setAutorizaciones(auths);
      if (os) setObrasSociales(os.items.map((o) => ({ id: o.id, nombre: o.nombre })));
    })();
  }, [listarAutorizaciones, listarObrasSociales]);

  const nombreObraSocial = useMemo(() => {
    const porId = new Map(obrasSociales.map((o) => [String(o.id), o.nombre]));
    return (id: number | null) => (id === null ? '—' : porId.get(String(id)) ?? 'Obra social registrada');
  }, [obrasSociales]);

  const abrirEmitir = (estudio: EstudioListOut) => {
    setElegido(estudio);
    // ESC-57: USD 500 hasta 5 genes y USD 30 por cada gen que exceda los 5. El listado solo cuenta los genes
    // obligatorios (no los adicionales que agregó el médico), así que el valor es un punto de partida a revisar.
    setGenesAdicionales(Math.max(0, (estudio.genes ?? 0) - GENES_INCLUIDOS));
    setHallazgos(estudio.hallazgos?.toLowerCase().startsWith('s') ?? false);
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
      hallazgos_secundarios: hallazgos,
    });
    if (resultado) {
      avisarExito('Presupuesto emitido', `${codigoEstudio(elegido.id)} · ${moneda(total, 'USD')}`);
      setElegido(null);
      await cargarDatos();
    }
  };

  const registrarDecision = async (resultado: 'Autorizada' | 'Rechazada') => {
    const estudio = pendientes?.find((p) => String(p.id) === estudioDecision);
    const os = obrasSociales.find((o) => String(o.id) === obraSocialDecision);
    if (!estudio || !os) return;
    const ok = await confirmar({
      titulo: `¿Registrar la cobertura como ${resultado.toLowerCase()}?`,
      descripcion: `${codigoEstudio(estudio.id)} · ${estudio.paciente} · ${os.nombre}. La decisión queda registrada y no se puede cambiar desde acá.`,
      confirmar: `Registrar ${resultado.toLowerCase()}`,
      peligro: resultado === 'Rechazada',
    });
    if (!ok) return;
    setRegistrando(resultado);
    try {
      // El resultado se pasa directo: antes se leía del estado y podía enviarse la decisión anterior.
      const r = await registrarAutorizacion({ id_estudio: estudio.id, id_obra_social: parseInt(os.id, 10), resultado });
      if (r) {
        avisarExito(`Cobertura ${resultado.toLowerCase()} registrada`, `${codigoEstudio(estudio.id)} · ${estudio.paciente}`);
        setEstudioDecision('');
        setObraSocialDecision('');
        await cargarDatos();
      }
    } finally {
      setRegistrando(null);
    }
  };

  const puedeDecidir = Boolean(estudioDecision && obraSocialDecision) && registrando === null;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Presupuestos y obras sociales"
        description="Emití los presupuestos (USD 500 hasta cinco genes y USD 30 por cada gen adicional) y registrá la decisión de la obra social."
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
            {autorizarDialog.porcentaje !== null && (
              <p style={{ margin: 0, color: 'var(--color-text)', lineHeight: 1.5 }}>
                Se autoriza con la cobertura de {autorizarDialog.obraSocial}: {autorizarDialog.porcentaje}%
              </p>
            )}
            {autorizarDialog.porcentaje === null && (
              <Alert variant="danger" style={{ marginTop: '8px', marginBottom: '8px' }}>
                La obra social no tiene porcentaje de cobertura informado.
              </Alert>
            )}
            {errorAutorizar && (
              <Alert variant="danger" style={{ marginTop: '8px', marginBottom: '8px' }}>
                {errorAutorizar}
              </Alert>
            )}
            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '8px' }}>
              <Button variant="ghost" type="button" onClick={cerrarAutorizar}>Cancelar</Button>
              <Button variant="primary" type="button" disabled={autorizarDialog.porcentaje === null} isLoading={procesandoId === autorizarDialog.idSolicitud} onClick={confirmarAutorizar}>
                {procesandoId === autorizarDialog.idSolicitud ? 'Autorizando…' : 'Sí, autorizar'}
              </Button>
            </div>
          </div>
        </div>
      )}

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className="p-0">
        <div className="px-4 pt-4"><SectionHeader title="Pendientes de presupuesto" subtitle="Estudios creados que todavía no tienen presupuesto." /></div>
        {pendientes === null ? <div className="p-4"><Skeleton etiqueta="Cargando estudios" /></div> : (
          <Table<EstudioListOut>
            columns={[
              { key: 'id', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id)}</span> },
              { key: 'paciente', header: 'Paciente', render: (e) => e.paciente },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias || '—' },
              { key: 'genes', header: 'Genes obligatorios', render: (e) => e.genes },
              { key: 'hallazgos', header: 'Hallazgos secundarios', render: (e) => e.hallazgos || '—' },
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
      </Card>

      <Modal isOpen={elegido !== null} onClose={() => setElegido(null)} title={`Presupuesto de ${elegido ? codigoEstudio(elegido.id) : ''}`} 
        description={elegido ? `${elegido.paciente} · ${elegido.patologias || 'Sin patologías'} · ${elegido.genes} genes obligatorios` : undefined}>
        <form onSubmit={emitir} className="flex flex-col gap-4">
          <div className="flex items-center justify-between border-b border-[var(--color-divider)] pb-2 text-sm">
            <span>Estudio base (hasta {GENES_INCLUIDOS} genes)</span><span className="tabular-nums">{moneda(BASE_USD, 'USD')}</span>
          </div>
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-[var(--color-divider)] pb-2 text-sm">
            <div className="w-40">
              <Input label="Genes adicionales" type="number" min={0} max={999} step={1} value={genesAdicionales}
                onChange={(e) => setGenesAdicionales(Math.min(999, Math.max(0, parseInt(soloDigitos(e.target.value, 3), 10) || 0)))}
                helperText={`× ${moneda(GEN_EXTRA_USD, 'USD')}. El listado solo informa los genes obligatorios; confirmá con el médico los adicionales.`} />
            </div>
            <span className="tabular-nums">{moneda(genesAdicionales * GEN_EXTRA_USD, 'USD')}</span>
          </div>
          <Checkbox checked={hallazgos} onChange={setHallazgos} label="Incluye hallazgos secundarios" />
          <div className="flex items-center justify-between text-base font-semibold">
            <span>Total</span><span className="tabular-nums">{moneda(total, 'USD')}</span>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setElegido(null)}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={loading}>Emitir presupuesto</Button>
          </div>
        </form>
      </Modal>

      {/* ===== FLUJO ANTERIOR: Decisión sin solicitud previa ===== */}
      <Card>
        <SectionHeader title="Registrar la decisión de la obra social" subtitle="Cargá lo que respondió la obra social del paciente." />
        <div className="grid gap-4 sm:grid-cols-2">
          <Combobox
            label="Estudio"
            options={(pendientes ?? []).map((p) => ({ value: String(p.id), label: `${codigoEstudio(p.id)} · ${p.paciente}` }))}
            value={estudioDecision}
            onChange={setEstudioDecision}
            placeholder="Buscá por código o paciente"
            vacio="No hay estudios para registrar."
          />
          <Combobox
            label="Obra social"
            options={obrasSociales.map((o) => ({ value: String(o.id), label: o.nombre }))}
            value={obraSocialDecision}
            onChange={setObraSocialDecision}
            placeholder="Buscá la obra social"
            vacio="No encontramos esa obra social."
          />
        </div>
        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <Button variant="destructive" disabled={!puedeDecidir} isLoading={registrando === 'Rechazada'}
            onClick={() => void registrarDecision('Rechazada')}>Registrar rechazada</Button>
          <Button variant="primary" disabled={!puedeDecidir} isLoading={registrando === 'Autorizada'}
            onClick={() => void registrarDecision('Autorizada')}>Registrar autorizada</Button>
        </div>
      </Card>

      <Card className="p-0">
        <div className="px-4 pt-4"><SectionHeader title="Decisiones registradas" /></div>
        <Table<Autorizacion>
          columns={[
            { key: 'estudio', header: 'Estudio', render: (a) => <span className="font-mono">{codigoEstudio(a.id_estudio)}</span> },
            { key: 'obra', header: 'Obra social', render: (a) => nombreObraSocial(a.id_obra_social) },
            {
              key: 'decision', header: 'Decisión', render: (a) =>
                a.resultado === 'Autorizada' ? <Tag variant="default">Autorizada</Tag> : <Tag variant="out">Rechazada</Tag>,
            },
            { key: 'fecha', header: 'Fecha', render: (a) => fecha(a.fecha_creacion) },
          ]}
          data={autorizaciones}
          keyExtractor={(a) => String(a.id_autorizacion)}
          emptyMessage="Todavía no hay decisiones registradas"
        />
      </Card>
    </div>
  );
}
