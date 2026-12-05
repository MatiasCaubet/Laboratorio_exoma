import { useState, useEffect, useCallback, FormEvent } from 'react';
import { Card, SectionHeader, Tag, Button, Input, Table, Alert, Skeleton } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { listarEstudiosAdministrativo } from '@/services/estudios';
import { listarSolicitudes, autorizarSolicitud, rechazarSolicitud, presentarReclamo, descargarReclamoArchivo } from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';
import type { SolicitudOut } from '@/types';

const MOTIVO_MIN = 3;
const MOTIVO_MAX = 500;

interface EstudioPendiente {
  id: string;
  paciente: string;
  patologias: string;
  genes: number;
  hallazgos: string;
  estado: string;
}

interface AutorizacionRow {
  id: number;
  id_estudio: number;
  obra_social: string;
  numero_afiliado: string;
  decision: 'Autorizada' | 'Rechazada';
  fecha: string;
  registrado: string;
}

export function Presupuestos() {
  const {
    emitirPresupuesto,
    listarObrasSociales,
    registrarAutorizacion,
    listarAutorizaciones,
    loading,
    error,
  } = useGestionEconomica();

  const [estudiosPendientes, setEstudiosPendientes] = useState<EstudioPendiente[]>([]);
  const [autorizaciones, setAutorizaciones] = useState<AutorizacionRow[]>([]);
  const [obrasSociales, setObrasSociales] = useState<Array<{ id: string; nombre: string }>>([]);
  const [showEmitirModal, setShowEmitirModal] = useState(false);
  const [selectedEstudio, setSelectedEstudio] = useState<EstudioPendiente | null>(null);
  const [emitirForm, setEmitirForm] = useState({ genes_adicionales: 0, hallazgos_secundarios: false });
  const [autorizacionForm, setAutorizacionForm] = useState({ estudio_id: '', obra_social_id: '', numero_afiliado: '', resultado: 'Autorizada' as 'Autorizada' | 'Rechazada' });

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

  const cargarDatos = useCallback(async () => {
    try {
      const res = await listarEstudiosAdministrativo({ estado: 'Creado' });
      if (res) {
        setEstudiosPendientes(res.items.map((i) => ({
          id: String(i.id),
          paciente: i.paciente,
          patologias: i.patologias,
          genes: i.genes,
          hallazgos: i.hallazgos,
          estado: i.estado,
        })));
      }

      const auths = await listarAutorizaciones();
      if (auths) {
        const formatted = auths.map(a => ({
          id: a.id_autorizacion,
          id_estudio: a.id_estudio,
          obra_social: a.id_obra_social ? `OS ${a.id_obra_social}` : 'N/A',
          numero_afiliado: 'N/A',
          decision: a.resultado,
          fecha: a.fecha_creacion,
          registrado: 'Admin',
        }));
        setAutorizaciones(formatted);
      }

      const os = await listarObrasSociales();
      if (os) {
        setObrasSociales(os.items.map(o => ({ id: o.id, nombre: o.nombre })));
      }
    } catch (err) {
      console.error('Error cargando datos:', err);
    }
  }, [listarAutorizaciones, listarObrasSociales]);

  /* eslint-disable */
  useEffect(() => {
    cargarDatos();
  }, [cargarDatos]);
/* eslint-enable */

  const handleEmitirClick = (estudio: EstudioPendiente) => {
    setSelectedEstudio(estudio);
    setEmitirForm({ genes_adicionales: 0, hallazgos_secundarios: false });
    setShowEmitirModal(true);
  };

  const handleEmitirSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedEstudio) return;
    const result = await emitirPresupuesto({
      id_estudio: parseInt(selectedEstudio.id),
      cantidad_genes_adicionales: emitirForm.genes_adicionales,
      hallazgos_secundarios: emitirForm.hallazgos_secundarios,
    });
    if (result) {
      setShowEmitirModal(false);
      cargarDatos();
    }
  };

  const handleAutorizacionSubmit = async () => {
    const result = await registrarAutorizacion({
      id_estudio: parseInt(autorizacionForm.estudio_id),
      id_obra_social: parseInt(autorizacionForm.obra_social_id),
      resultado: autorizacionForm.resultado,
    });
    if (result) {
      // setShowAutorizacionModal(false);
      cargarDatos();
    }
  };

  if (error) {
    return <Alert variant="danger">{error}</Alert>;
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Presupuestos y obras sociales</h1>
        <p className="page-subtitle">Emisión de presupuestos (USD 500 hasta cinco genes y USD 30 por cada gen que exceda los cinco) y registro de la decisión de la obra social.</p>
      </div>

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

      <Card>
        <SectionHeader title="Pendientes de presupuesto" />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'patologias', header: 'Patologías' },
            { key: 'genes', header: 'Genes' },
            { key: 'hallazgos', header: 'Hallazgos secundarios' },
            { key: 'estado', header: 'Estado' },
            {
              key: 'actions',
              header: 'Acción',
              render: (item: EstudioPendiente) => (
                <Button size="sm" variant="primary" onClick={() => handleEmitirClick(item)} disabled={loading}>
                  Emitir presupuesto
                </Button>
              ),
            },
          ]}
          data={estudiosPendientes}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay estudios pendientes de presupuesto"
        />
      </Card>

      {showEmitirModal && selectedEstudio ? (
        <div className="modal-overlay" onClick={() => setShowEmitirModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Emitir presupuesto - {selectedEstudio.paciente}</h3>
            <form onSubmit={handleEmitirSubmit}>
              <div className="grid-2" style={{ marginBottom: '12px' }}>
                <Input label="Estudio" value={selectedEstudio.id} readOnly />
                <Input label="Paciente" value={selectedEstudio.paciente} readOnly />
              </div>
              <div className="grid-2" style={{ marginBottom: '12px' }}>
                <Input label="Patologías" value={selectedEstudio.patologias} readOnly />
                <Input label="Total genes" value={selectedEstudio.genes?.toString() || ''} readOnly />
              </div>
              <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD 500</span></div>
              <div className="row"><span>Genes adicionales: <Input type="number" min={0} value={emitirForm.genes_adicionales} onChange={e => setEmitirForm({ ...emitirForm, genes_adicionales: parseInt(e.target.value) || 0 })} style={{ width: '80px' }} /> × USD 30</span><span>USD {emitirForm.genes_adicionales * 30}</span></div>
              <div className="row">
                <span>Hallazgos secundarios</span>
                <span>
                  <label className="checkbox-label">
                    <input type="checkbox" checked={emitirForm.hallazgos_secundarios} onChange={e => setEmitirForm({ ...emitirForm, hallazgos_secundarios: e.target.checked })} />
                  </label>
                </span>
              </div>
              <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD {500 + emitirForm.genes_adicionales * 30}</span></div>
              <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
                <Button variant="primary" type="submit" disabled={loading}>Confirmar y emitir</Button>
                <Button variant="secondary" type="button" onClick={() => setShowEmitirModal(false)}>Cancelar</Button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* ===== FLUJO ANTERIOR: Decisión sin solicitud previa ===== */}
      <Card>
        <SectionHeader title="Decisión sin solicitud previa (flujo anterior)" />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'obraSocial', header: 'Obra social' },
            { key: 'afiliado', header: 'Nº afiliado' },
            {
              key: 'decision',
              header: 'Decisión',
              render: (item: AutorizacionRow) =>
                item.decision === 'Autorizada' ? (
                  <Tag variant="bd" style={{ background: 'var(--color-state-pill-bg)', color: 'var(--color-primary-hover)' }}>Autorizada</Tag>
                ) : (
                  <Tag variant="out">Rechazada</Tag>
                ),
            },
            { key: 'fecha', header: 'Fecha' },
            { key: 'registrado', header: 'Registrado por' },
          ]}
          data={autorizaciones}
          keyExtractor={(item) => item.id.toString()}
          emptyMessage="No hay autorizaciones registradas"
        />
        <div className="grid-2" style={{ marginTop: '16px', marginBottom: '12px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <label style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--color-text)' }}>Estudio</label>
            <select
              value={autorizacionForm.estudio_id}
              onChange={e => setAutorizacionForm({ ...autorizacionForm, estudio_id: e.target.value })}
              style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
            >
              <option value="">Seleccionar estudio</option>
              {estudiosPendientes.map(e => (
                <option key={e.id} value={e.id}>{e.id} - {e.paciente}</option>
              ))}
            </select>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <label style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--color-text)' }}>Obra social</label>
            <select
              value={autorizacionForm.obra_social_id}
              onChange={e => setAutorizacionForm({ ...autorizacionForm, obra_social_id: e.target.value })}
              style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
            >
              <option value="">Seleccionar obra social</option>
              {obrasSociales.map(o => (
                <option key={o.id} value={o.id}>{o.nombre}</option>
              ))}
            </select>
          </div>
        </div>
        <Input label="Número de afiliado" placeholder="Número de la credencial" style={{ maxWidth: '300px', marginBottom: '12px' }} value={autorizacionForm.numero_afiliado} onChange={e => setAutorizacionForm({ ...autorizacionForm, numero_afiliado: e.target.value })} />
        <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
          <Button variant="primary" type="button" onClick={() => { setAutorizacionForm({ ...autorizacionForm, resultado: 'Autorizada' }); handleAutorizacionSubmit(); }}>Registrar Autorizada</Button>
          <Button variant="secondary" type="button" onClick={() => { setAutorizacionForm({ ...autorizacionForm, resultado: 'Rechazada' }); handleAutorizacionSubmit(); }}>Registrar Rechazada</Button>
        </div>
      </Card>
    </div>
  );
}