import { useState, useEffect, useCallback } from 'react';
import { Alert, Button, Card, SectionHeader, StatePill, Skeleton } from '@/components/ui';
import { listarObrasSociales, crearSolicitud, desistirSolicitud, obtenerSolicitudEstudio } from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';
import type { ObraSocialCatalogo, SolicitudOut, SolicitudOutPaciente, EstadoSolicitud } from '@/types';
import { useSearchParams, useNavigate } from 'react-router-dom';

/** `crearSolicitud` tipa su respuesta como `SolicitudOut` (porcentaje numérico, con URLs de administración); esta
 *  pantalla trabaja con la vista del Paciente (`SolicitudOutPaciente`, porcentaje como texto y sin URLs). Se copian solo
 *  los campos del Paciente y se convierte el porcentaje, sin aserciones de tipo. */
function aSolicitudPaciente(s: SolicitudOut): SolicitudOutPaciente {
  return {
    id_solicitud: s.id_solicitud,
    referencia_externa: s.referencia_externa,
    id_solicitud_externa: s.id_solicitud_externa,
    id_obra_social: s.id_obra_social,
    numero_afiliado: s.numero_afiliado,
    estado: s.estado,
    porcentaje_cobertura: s.porcentaje_cobertura == null ? null : String(s.porcentaje_cobertura),
    motivo_rechazo: s.motivo_rechazo,
    reclamo_cargado: s.reclamo_cargado,
    demanda_presentada_en: s.demanda_presentada_en,
    fecha_creacion: s.fecha_creacion,
    fecha_actualizacion: s.fecha_actualizacion,
  };
}

export function SolicitudObraSocial() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const estudioId = Number(searchParams.get('estudio'));

  const [obrasSociales, setObrasSociales] = useState<ObraSocialCatalogo[]>([]);
  const [solicitud, setSolicitud] = useState<SolicitudOutPaciente | null>(null);
  const [cargandoSolicitud, setCargandoSolicitud] = useState(true);
  const [cargandoOS, setCargandoOS] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmandoDesistir, setConfirmandoDesistir] = useState(false);
  const [desistiendo, setDesistiendo] = useState(false);

  // Seleccionados en formulario
  const [idObraSocial, setIdObraSocial] = useState<string>('');
  const [numeroAfiliado, setNumeroAfiliado] = useState<string>('');
  const [creando, setCreando] = useState(false);

  // Validación de estudioId
  const estudioIdValido = Number.isInteger(estudioId) && estudioId > 0;

  // Cargar catálogo de obras sociales (paginado hasta completar todas las páginas).
  useEffect(() => {
    let vigente = true;
    const cargarTodas = async () => {
      setCargandoOS(true);
      setError(null);
      let pagina = 1;
      const porPagina = 100; // máximo aceptado por el endpoint (Query le=100)
      const acumulado: ObraSocialCatalogo[] = [];
      try {
        for (;;) {
          const data = await listarObrasSociales({ pagina, por_pagina: porPagina });
          if (!vigente) return;
          acumulado.push(...data.items);
          if (data.count <= acumulado.length || data.items.length === 0) break;
          pagina += 1;
        }
        if (vigente) setObrasSociales(acumulado);
      } catch (e) {
        if (vigente) setError(e instanceof ApiError ? e.detail : 'No se pudo cargar el catálogo de obras sociales.');
      } finally {
        if (vigente) setCargandoOS(false);
      }
    };
    void cargarTodas();
    return () => { vigente = false; };
  }, []);

  // Cargar solicitud vigente del estudio
  const cargarSolicitud = useCallback(() => {
    if (!estudioIdValido) return;
    obtenerSolicitudEstudio(estudioId)
      .then((data) => {
        setSolicitud(data as SolicitudOutPaciente);
        setError(null);
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 404) {
          setSolicitud(null); // sin solicitud = estado vacío normal
          setError(null);
        } else {
          setError(e instanceof ApiError ? e.detail : 'No se pudo consultar la solicitud.');
        }
      })
      .finally(() => setCargandoSolicitud(false));
  }, [estudioId, estudioIdValido]);

  useEffect(() => {
    cargarSolicitud();
  }, [cargarSolicitud]);

  // Crear solicitud
  const handleCrear = async () => {
    if (!idObraSocial || !numeroAfiliado.trim() || !estudioIdValido) return;
    setCreando(true);
    setError(null);
    try {
      const nueva = await crearSolicitud({
        id_estudio: estudioId,
        id_obra_social: idObraSocial,
        numero_afiliado: numeroAfiliado.trim(),
      });
      setSolicitud(aSolicitudPaciente(nueva));
      setIdObraSocial('');
      setNumeroAfiliado('');
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : 'No se pudo crear la solicitud.');
    } finally {
      setCreando(false);
    }
  };

  // Desistir con confirmación inline
  const handleDesistir = async () => {
    if (!solicitud) return;
    setDesistiendo(true);
    setError(null);
    try {
      const actualizada = await desistirSolicitud(solicitud.id_solicitud);
      setSolicitud(actualizada);
      setConfirmandoDesistir(false);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : 'No se pudo desistir de la solicitud.');
    } finally {
      setDesistiendo(false);
    }
  };

  const abrirConfirmacionDesistir = () => setConfirmandoDesistir(true);
  const cancelarConfirmacionDesistir = () => setConfirmandoDesistir(false);

  // Navegar a reclamo
  const irAReclamo = () => {
    if (solicitud) {
      navigate(`/paciente/reclamo-obra-social/${solicitud.id_solicitud}?estudio=${estudioId}`);
    }
  };

  // Helpers de estado
  const estado: EstadoSolicitud | 'sin_solicitud' = solicitud?.estado ?? 'sin_solicitud';
  const esEstadoFinal = estado === 'autorizada' || estado === 'desistida';
  const puedeDesistir = estado === 'pendiente' || estado === 'en_reclamo';
  const muestraBotonReclamar = estado === 'rechazada' && !solicitud?.reclamo_cargado;

  // Label legible del estado
  const labelEstado = (() => {
    switch (estado) {
      case 'pendiente': return 'Pendiente';
      case 'autorizada': return 'Autorizada';
      case 'rechazada': return 'Rechazada';
      case 'desistida': return 'Desistida';
      case 'en_reclamo': return 'En reclamo';
      default: return 'Sin solicitud';
    }
  })();

  const variantEstado = (() => {
    switch (estado) {
      case 'pendiente': return 'default' as const;
      case 'autorizada': return 'success' as const;
      case 'rechazada': return 'urgent' as const;
      case 'desistida': return 'muted' as const;
      case 'en_reclamo': return 'urgent' as const;
      default: return 'muted' as const;
    }
  })();

  // Render
  if (!estudioIdValido) {
    return (
      <div className="page-enter">
        <div className="page-header">
          <h1 className="page-title">Solicitud de cobertura · Obra social</h1>
        </div>
        <Alert variant="danger" role="alert">
          Falta el estudio. Accedé desde <strong>Presupuesto</strong> seleccionando un estudio.
        </Alert>
      </div>
    );
  }

  return (
    <div className="page-enter">
      <div className="page-header">
        <h1 className="page-title">Solicitud de cobertura · Obra social</h1>
        <p className="page-subtitle">
          Estudio #{String(estudioId).padStart(4, '0')} · Seleccioná tu obra social y número de afiliado para crear la solicitud.
        </p>
      </div>

      {error && (
        <Alert variant="danger" role="alert" style={{ marginBottom: '16px', display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
          <span>{error}</span>
          <Button variant="ghost" size="sm" onClick={() => setError(null)}>Cerrar</Button>
        </Alert>
      )}

      {cargandoSolicitud ? (
        <Card><Skeleton etiqueta="Consultando solicitud" /></Card>
      ) : !solicitud ? (
        // ===== SIN SOLICITUD: FORMULARIO =====
        <Card>
          <SectionHeader title="Nueva solicitud de cobertura" />
          <p style={{ margin: '0 0 16px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            Completá los datos y enviá la solicitud. El administrativo la tramitará ante la obra social.
          </p>

          <div className="grid-2" style={{ marginBottom: '16px' }}>
            <label className="lbl">
              Obra social
              <select
                className="in"
                value={idObraSocial}
                onChange={(e) => setIdObraSocial(e.target.value)}
                disabled={cargandoOS || creando}
                aria-invalid={!!error}
              >
                <option value="">Seleccionar obra social</option>
                {obrasSociales.map((o) => (
                  <option key={o.id} value={o.id}>{o.nombre}</option>
                ))}
              </select>
              {cargandoOS && <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>Cargando…</span>}
            </label>
            <label className="lbl">
              Número de afiliado
              <input
                className="in"
                type="text"
                placeholder="Tu N° de afiliado"
                value={numeroAfiliado}
                onChange={(e) => setNumeroAfiliado(e.target.value)}
                disabled={creando}
                aria-invalid={!!error}
              />
            </label>
          </div>

          <Button
            variant="primary"
            type="button"
            disabled={!idObraSocial || !numeroAfiliado.trim() || creando}
            isLoading={creando}
            onClick={handleCrear}
            style={{ width: '100%' }}
          >
            {creando ? 'Enviando…' : 'Solicitar cobertura'}
          </Button>
        </Card>
      ) : (
        // ===== CON SOLICITUD: ESTADO + ACCIONES =====
        <>
          <Card>
            <SectionHeader
              title="Estado de la solicitud"
              tag={<StatePill variant={variantEstado}>{labelEstado}</StatePill>}
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
              <div className="row"><span>N° de afiliado</span><span>{solicitud.numero_afiliado}</span></div>
              <div className="row"><span>ID solicitud externa</span><span className="mono">{solicitud.id_solicitud_externa || '—'}</span></div>
              <div className="row"><span>Fecha creación</span><span>{new Date(solicitud.fecha_creacion).toLocaleDateString('es-AR')}</span></div>
              {estado === 'autorizada' && solicitud.porcentaje_cobertura != null && (
                <div className="row"><span>Cobertura de tu obra social</span><span>{Number(solicitud.porcentaje_cobertura)}%</span></div>
              )}
              {solicitud.motivo_rechazo && (
                <div className="row" style={{ color: 'var(--color-error)' }}><span>Motivo de rechazo</span><span>{solicitud.motivo_rechazo}</span></div>
              )}
              {solicitud.reclamo_cargado && (
                <>
                  <div className="row"><span>Reclamo</span><span>Cargado {solicitud.demanda_presentada_en ? ('· presentado el ' + new Date(solicitud.demanda_presentada_en).toLocaleDateString('es-AR')) : '· pendiente de presentación'}</span></div>
                </>
              )}
            </div>

            {/* Acciones según estado */}
            {!esEstadoFinal && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '8px' }}>
                {muestraBotonReclamar && (
                  <Button variant="primary" type="button" onClick={irAReclamo}>
                    Reclamar
                  </Button>
                )}
                {puedeDesistir && !confirmandoDesistir && (
                  <Button variant="destructive" type="button" onClick={abrirConfirmacionDesistir}>
                    Desistir
                  </Button>
                )}
                {estado === 'en_reclamo' && !solicitud.demanda_presentada_en && (
                  <span style={{ alignSelf: 'center', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                    Reclamo cargado, pendiente de presentación por el administrativo
                  </span>
                )}
                {estado === 'en_reclamo' && solicitud.demanda_presentada_en && (
                  <span style={{ alignSelf: 'center', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                    Reclamo presentado
                  </span>
                )}
              </div>
            )}

            {esEstadoFinal && (
              <p style={{ marginTop: '12px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                Esta solicitud está en estado final ({labelEstado.toLowerCase()}). No se pueden realizar más acciones.
              </p>
            )}
          </Card>

          {/* Modal confirmación desistir (inline, no window.confirm) */}
          {confirmandoDesistir && (
            <div
              style={{
                position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                zIndex: 9999, padding: '24px',
              }}
              onClick={cancelarConfirmacionDesistir}
              role="dialog"
              aria-modal="true"
              aria-labelledby="desistir-titulo"
            >
              <div
                style={{
                  background: 'var(--color-card-bg)', borderRadius: '12px', boxShadow: '0 24px 80px rgba(0,0,0,0.25)',
                  width: '100%', maxWidth: '420px', padding: '24px',
                  display: 'flex', flexDirection: 'column', gap: '16px',
                }}
                onClick={(e) => e.stopPropagation()}
              >
                <h3 id="desistir-titulo" style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: '600' }}>Confirmar desistimiento</h3>
                <p style={{ margin: 0, color: 'var(--color-text)', lineHeight: 1.5 }}>
                  ¿Seguro que querés desistir de esta solicitud? Se cerrará localmente y el estudio quedará habilitado para pago particular.
                  {estado === 'en_reclamo' && (
                    <span style={{ display: 'block', marginTop: '8px', fontWeight: 500, color: 'var(--color-warn-text)' }}>
                      ⚠ La solicitud tiene un reclamo con PDF cargado. Al desistir, el archivo se conserva en el sistema.
                    </span>
                  )}
                </p>
                <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '8px' }}>
                  <Button variant="ghost" type="button" onClick={cancelarConfirmacionDesistir}>Cancelar</Button>
                  <Button variant="destructive" type="button" isLoading={desistiendo} onClick={handleDesistir}>
                    {desistiendo ? 'Desistiendo…' : 'Sí, desistir'}
                  </Button>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      <div style={{ marginTop: '24px' }}>
        <Button variant="ghost" type="button" onClick={() => navigate(`/paciente/presupuesto?estudio=${estudioId}`)}>
          ← Volver a Presupuesto
        </Button>
      </div>
    </div>
  );
}