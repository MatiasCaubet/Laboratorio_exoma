import { useState, useEffect, useCallback } from 'react';
import { createPortal } from 'react-dom';
import QRCode from 'qrcode';
import { useSearchParams } from 'react-router-dom';
import { Card, SectionHeader, Tag, Button, Input, Alert, Label, Table } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { extraccionesService } from '@/services/extracciones';
import type { Presupuesto, ObraSocialCatalogo, Autorizacion, CuponAsignadoOut, Pago, EstudioTurno } from '@/types';

interface EstudioInfo {
  id_estudio: number;
  paciente_nombre: string;
  medico_nombre: string;
}

export function Presupuesto() {
  const [searchParams, setSearchParams] = useSearchParams();
  const estudioQuery = Number(searchParams.get('estudio'));
  const mpStatus = searchParams.get('mp_status');

  const {
    obtenerPresupuesto,
    listarObrasSociales,
    listarAutorizaciones,
    obtenerCuponPaciente,
    registrarPago,
    obtenerPagos,
    crearPreferenciaMP,
    error,
  } = useGestionEconomica();

  const [estudios, setEstudios] = useState<EstudioTurno[]>([]);
  const [estudio, setEstudio] = useState<EstudioInfo>({ id_estudio: estudioQuery || 1, paciente_nombre: 'Paciente', medico_nombre: 'Dr. Ejemplo' });
  const [filtroEstudios, setFiltroEstudios] = useState<'todos' | 'pendientes'>('pendientes');
  const [presupuestosMap, setPresupuestosMap] = useState<Record<number, Presupuesto>>({});
  const [presupuesto, setPresupuesto] = useState<Presupuesto | null>(null);
  const [obrasSociales, setObrasSociales] = useState<ObraSocialCatalogo[]>([]);
  const [autorizacion, setAutorizacion] = useState<Autorizacion | null>(null);
  const [cuponAsignado, setCuponAsignado] = useState<CuponAsignadoOut | null>(null);
  const [aplicarCupon, setAplicarCupon] = useState(false);
  const [pagosPrevios] = useState<number>(0);
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [pagosUnificados, setPagosUnificados] = useState<Pago[]>([]);
  const [mostrarTodosPagos, setMostrarTodosPagos] = useState(true);
  const [filtroHistorial, setFiltroHistorial] = useState('');
  const [loading, setLoading] = useState(false);
  const [confirmandoPago, setConfirmandoPago] = useState(false);
  const [comprobanteSeleccionado, setComprobanteSeleccionado] = useState<{pago: Pago} | null>(null);
  const [pagoConfirmado, setPagoConfirmado] = useState<{importe_neto: number} | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string | null>(null);

  const cargarDatos = useCallback(async () => {
    const estudioId = estudio.id_estudio;
    try {
      const [pres, os, auths, cupon, pagosData] = await Promise.all([
        obtenerPresupuesto(estudioId),
        listarObrasSociales(),
        listarAutorizaciones(estudioId),
        obtenerCuponPaciente(),
        obtenerPagos(estudioId),
      ]);
      if (pres) setPresupuesto(pres);
      if (os) setObrasSociales(os.items);
      if (auths && auths.length > 0) {
        const ultima = auths[0];
        setAutorizacion(ultima);
      }
      if (cupon) setCuponAsignado(cupon);
      if (pagosData) setPagos(pagosData);
    } catch (err) {
      console.error('Error cargando datos:', err);
    }
  }, [obtenerPresupuesto, listarObrasSociales, listarAutorizaciones, obtenerCuponPaciente, obtenerPagos, estudio.id_estudio]);

  useEffect(() => {
    if (estudioQuery) {
      setEstudio(prev => ({ ...prev, id_estudio: estudioQuery }));
    } else if (!estudioQuery && estudios.length === 0) {
      // Cargar lista de estudios y seleccionar automáticamente
      extraccionesService.misEstudios().then((data) => {
        setEstudios(data);
        const sinHabilitacion = data.find(e => !e.habilitado);
        const elegido = sinHabilitacion || data[0];
        if (elegido) {
          setEstudio(prev => ({ ...prev, id_estudio: elegido.id_estudio }));
          setSearchParams({ estudio: String(elegido.id_estudio) }, { replace: true });
        }
      }).catch(() => {});
    }
  }, [estudioQuery, estudios.length, setSearchParams]);

  useEffect(() => {
    // Cargar estudios una sola vez si no hay query
    if (!estudioQuery && estudios.length === 0) {
      extraccionesService.misEstudios().then(setEstudios).catch(() => {});
    }
  }, [estudioQuery, estudios.length]);

  useEffect(() => {
    if (estudios.length > 0 && Object.keys(presupuestosMap).length === 0) {
      // Precargar presupuestos para mostrar importe en tarjetas
      Promise.all(
        estudios.map(async (e) => {
          try {
            const pres = await obtenerPresupuesto(e.id_estudio);
            return { id: e.id_estudio, pres };
          } catch {
            return { id: e.id_estudio, pres: null };
          }
        })
      ).then(results => {
        const map: Record<number, Presupuesto> = {};
        results.forEach(r => { if (r.pres) map[r.id] = r.pres; });
        setPresupuestosMap(map);
      });
    }
  }, [estudios, obtenerPresupuesto, presupuestosMap]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    cargarDatos();
  }, [cargarDatos, estudio.id_estudio]);

  useEffect(() => {
    // Confirmar retorno de Mercado Pago si volvemos con mp_status
    if (mpStatus === 'success' || mpStatus === 'approved') {
      const paymentId = searchParams.get('payment_id');
      const externalRef = String(estudio.id_estudio);
      let attempts = 0;
      const maxAttempts = 8;
      const intervalMs = 2000;

      setConfirmandoPago(true);

      const tryConfirm = async () => {
        if (pagos.length > 0) {
          setConfirmandoPago(false);
          // Limpiar query params de Mercado Pago para no re-procesar al recargar
          setSearchParams({ estudio: String(estudio.id_estudio) }, { replace: true });
          return;
        }
        if (attempts >= maxAttempts) {
          setConfirmandoPago(false);
          setSearchParams({ estudio: String(estudio.id_estudio) }, { replace: true });
          return;
        }
        attempts += 1;
        try {
          await fetch('/api/gestion-economica/pagos/mercadopago/confirmar-retorno', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRFToken': (document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ''),
            },
            credentials: 'include',
            body: JSON.stringify({
              payment_id: paymentId,
              status: mpStatus,
              external_reference: externalRef,
              id_estudio: estudio.id_estudio,
            }),
          });
        } catch {}
        await cargarDatos();
      };

      tryConfirm();
      const interval = setInterval(() => {
        tryConfirm();
      }, intervalMs);

      return () => {
        clearInterval(interval);
        setConfirmandoPago(false);
      };
    }
  }, [mpStatus, estudio.id_estudio, cargarDatos, searchParams, pagos.length]);

  useEffect(() => {
    if (mostrarTodosPagos) {
      fetch('/api/gestion-economica/pagos/mis-pagos', { credentials: 'include' })
        .then(r => r.json())
        .then((data: Pago[]) => setPagosUnificados(data || []))
        .catch(() => setPagosUnificados([]));
    } else {
      setPagosUnificados([]);
    }
  }, [mostrarTodosPagos, estudio.id_estudio]);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && comprobanteSeleccionado) {
        setComprobanteSeleccionado(null);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [comprobanteSeleccionado]);

  /* ---------- Helpers del comprobante ARCA (Factura C oficial) ---------- */
  const CUIT_EMISOR = '20-12345678-9';
  const DOMICILIO_EMISOR = '62 Nro. 555, La Plata, Buenos Aires';
  const CONDICION_IVA_EMISOR = 'Responsable Monotributo';
  const INGRESOS_BRUTOS = 'IIBB 00000000000';
  const PERIODO_DESDE = '01/01/2026';
  const PERIODO_HASTA = '31/12/2026';

  function formatearARS(valor: number | string | null | undefined): string {
    const v = valor == null ? 0 : Number(valor);
    return v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function formatearUSD(valor: number | string | null | undefined): string {
    const v = valor == null ? 0 : Number(valor);
    return v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function formatearFechaAR(fecha: string | Date | null | undefined): string {
    if (!fecha) return '';
    try { return new Date(fecha).toLocaleDateString('es-AR'); } catch { return ''; }
  }

  // Generación de QR fiscal (RG 4892) vía librería qrcode, solo cuando se abre el modal
  useEffect(() => {
    if (!comprobanteSeleccionado) {
      setQrDataUrl(null);
      return;
    }
    const comp = (comprobanteSeleccionado.pago as any).comprobante_arca;
    const fechaEmision = comp?.fecha_emision ? formatearFechaAR(comp.fecha_emision) : (comprobanteSeleccionado.pago.fecha_creacion ? formatearFechaAR(comprobanteSeleccionado.pago.fecha_creacion) : '');
    const payload = armarPayloadQR(comp, fechaEmision);
    const urlArcaQr = `https://www.afip.gob.ar/fe/qr/?p=${btoa(unescape(encodeURIComponent(payload)))}`;
    QRCode.toDataURL(urlArcaQr, { width: 120, margin: 1 })
      .then(setQrDataUrl)
      .catch(() => setQrDataUrl(null));
  }, [comprobanteSeleccionado]);

  const isPagoRegistrado = pagos && pagos.length > 0;

  function armarPayloadQR(comp: any, fechaEmision: string): string {
    const cuitDigits = (comp?.emisor_cuit || CUIT_EMISOR).replace(/-/g, '');
    let tipoDocRec = 99;
    let nroDocRec = '0';
    if (comp?.receptor_doc_tipo === 'CUIT') {
      tipoDocRec = 80;
      nroDocRec = comp?.receptor_doc_nro || '0';
    } else if (comp?.receptor_doc_tipo === 'DNI') {
      tipoDocRec = 96;
      nroDocRec = comp?.receptor_doc_nro || '0';
    }
    const payload = {
      ver: 1,
      fecha: fechaEmision,
      cuit: cuitDigits,
      ptoVta: String(comp?.punto_venta || 1).padStart(4, '0'),
      tipoCmp: comp?.tipo_comprobante ?? 11,
      nroCmp: String(comp?.numero_comprobante || 0).padStart(8, '0'),
      importe: formatearARS(comp?.importe_ars ?? 0),
      moneda: 'PES',
      ctz: Number(comp?.cotizacion_usd ?? 1),
      tipoDocRec,
      nroDocRec,
      tipoCodAut: 'E',
      codAut: comp?.cae || '',
    };
    return JSON.stringify(payload);
  }

  function handleImprimirComprobante() {
    const idEstudio = comprobanteSeleccionado?.pago?.id_estudio ?? 0;
    const tituloOriginal = document.title;
    document.title = `Laboratorio Exoma - Factura C - Estudio #${String(idEstudio).padStart(4, '0')}`;
    window.print();
    window.addEventListener('afterprint', () => {
      document.title = tituloOriginal;
    }, { once: true });
  }

  const handlePagar = async () => {
    if (isPagoRegistrado) return;
    setLoading(true);
    try {
      const payload = {
        id_estudio: estudio?.id_estudio,
        cupon_codigo: aplicarCupon && cuponAsignado ? cuponAsignado.codigo : undefined,
        origen: 'particular_simulado',
      };
      const result = await registrarPago(payload);
      if (result) {
        // Recargar datos para mostrar el nuevo pago al instante (sin F5)
        await cargarDatos();
        // Refrescar pagos del paciente (historial unificado)
        try {
          const resp = await fetch('/api/gestion-economica/pagos/mis-pagos', { credentials: 'include' });
          if (resp.ok) {
            const data = await resp.json();
            setPagosUnificados(data || []);
          }
        } catch {}
        setPagoConfirmado({ importe_neto: Number(result.importe_neto) });
        setTimeout(() => setPagoConfirmado(null), 5000);
      }
    } catch (err) {
      console.error('Error al registrar pago:', err);
    } finally {
      setLoading(false);
    }
  };

  const handlePagarMP = async () => {
    if (isPagoRegistrado) return;
    setLoading(true);
    try {
      const res = await crearPreferenciaMP({ id_estudio: estudio.id_estudio, cupon_codigo: aplicarCupon && cuponAsignado ? cuponAsignado.codigo : undefined, cuotas: 1 });
      if (res?.init_point) {
        window.location.href = res.init_point;
      }
    } catch (err) {
      console.error('Error crear preferencia MP:', err);
    } finally {
      setLoading(false);
    }
  };

  const tieneAutorizada = autorizacion?.resultado === 'Autorizada';
  const tieneRechazada = autorizacion?.resultado === 'Rechazada' && !tieneAutorizada;

  const getEstadoEconomico = (e: EstudioTurno) => {
    const tienePago = pagosUnificados.some(p => Number(p.id_estudio) === Number(e.id_estudio));
    const habilitadoReal = e.habilitado || tienePago;
    if (e.estado === 'Por pagar') {
      return habilitadoReal ? { label: 'Pagado', variant: 'default' as const } : { label: 'Pendiente de pago', variant: 'pend' as const };
    }
    if (e.estado === 'Pendiente de autorización') {
      return habilitadoReal ? { label: 'Autorizado OS', variant: 'default' as const } : { label: 'Pendiente de pago', variant: 'pend' as const };
    }
    // Otros estados: si está habilitado o tiene pago se considera Pagado/Autorizado
    return habilitadoReal ? { label: 'Pagado', variant: 'default' as const } : { label: 'Pendiente de pago', variant: 'pend' as const };
  };

  const handleChangeEstudio = (id: number) => {
    setEstudio(prev => ({ ...prev, id_estudio: id }));
    setSearchParams({ estudio: String(id) });
  };

  if (error) {
    return <Alert variant="danger">{error}</Alert>;
  }

  {pagoConfirmado && (
    <Alert variant="info" style={{ marginBottom: '16px' }}>
      <strong>Pago registrado exitosamente</strong>
      <br />
      Importe neto: USD {pagoConfirmado.importe_neto.toFixed(2)}. El comprobante ARCA ya está disponible en el historial.
    </Alert>
  )}

  return (
    <>
      <style>{`
        @page { size: A4 portrait; margin: 12mm; }
        @media print {
          #root { display: none !important; }
          #comprobante-arca-print-sheet { display: block !important; width: 100% !important; position: static !important; margin: 0 !important; box-shadow: none !important; }
          #comprobante-arca-print-sheet .grid-header { display: grid !important; grid-template-columns: 1fr auto 1fr !important; gap: 16px !important; }
          #comprobante-arca-print-sheet .grid-pie { display: grid !important; grid-template-columns: 1fr auto !important; gap: 24px !important; }
          .no-print { display: none !important; }
        }
      `}</style>
    <div>
      <div className="page-header">
        <h1 className="page-title">Presupuesto y habilitación económica</h1>
        <p className="page-subtitle">
          Estudio {estudio?.id_estudio} · Solicitado por Dr/a. {estudio?.medico_nombre}. El turno se habilita después del pago o de la autorización de la obra social.
        </p>
      </div>

      {estudios.length > 0 && (
        <div style={{ marginBottom: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <h2 style={{ fontSize: '18px', fontWeight: 600, margin: 0 }}>Mis estudios</h2>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                type="button"
                onClick={() => setFiltroEstudios('pendientes')}
                style={{
                  padding: '6px 12px',
                  borderRadius: '6px',
                  border: '1px solid var(--color-border)',
                  background: filtroEstudios === 'pendientes' ? 'var(--color-primary)' : 'transparent',
                  color: filtroEstudios === 'pendientes' ? 'white' : 'inherit',
                  cursor: 'pointer',
                  fontSize: '13px'
                }}
              >
                Pendientes de pago
              </button>
              <button
                type="button"
                onClick={() => setFiltroEstudios('todos')}
                style={{
                  padding: '6px 12px',
                  borderRadius: '6px',
                  border: '1px solid var(--color-border)',
                  background: filtroEstudios === 'todos' ? 'var(--color-primary)' : 'transparent',
                  color: filtroEstudios === 'todos' ? 'white' : 'inherit',
                  cursor: 'pointer',
                  fontSize: '13px'
                }}
              >
                Todos
              </button>
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '12px' }}>
            {estudios
              .filter(e => {
                if (filtroEstudios === 'pendientes') {
                  const estado = getEstadoEconomico(e);
                  return estado.label === 'Pendiente de pago';
                }
                return true;
              })
              .map(e => {
                const estado = getEstadoEconomico(e);
                const pres = presupuestosMap[e.id_estudio];
                const nombreEstudio = e.patologias?.join(', ') || 'Estudio';
                const fechaSolicitud = pres?.fecha_creacion ? new Date(pres.fecha_creacion).toLocaleDateString('es-AR') : '—';
                const importe = pres?.total_usd ? `USD ${pres.total_usd}` : '—';
                const activo = e.id_estudio === estudio.id_estudio;
                return (
                  <div
                    key={e.id_estudio}
                    onClick={() => handleChangeEstudio(e.id_estudio)}
                    style={{
                      border: activo ? '2px solid var(--color-primary)' : '1px solid var(--color-border)',
                      borderRadius: '8px',
                      padding: '12px',
                      background: 'white',
                      cursor: 'pointer',
                      boxShadow: activo ? '0 0 0 2px rgba(0,123,255,0.2)' : 'none'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                      <div style={{ fontWeight: 600, fontSize: '14px' }}>
                        #{String(e.id_estudio).padStart(4, '0')} · {nombreEstudio}
                      </div>
                      <Tag variant={estado.variant}>{estado.label}</Tag>
                    </div>
                    <div style={{ fontSize: '12px', color: '#4A5563', lineHeight: 1.4 }}>
                      <div>Fecha solicitud: {fechaSolicitud}</div>
                      <div>Médico: {estudio.medico_nombre}</div>
                      <div>Importe: {importe}</div>
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {mpStatus === 'success' && (
        <Alert variant="info" style={{ marginBottom: '16px' }}>
          <strong>Pago recibido</strong>
          <br />
          Mercado Pago confirmó el pago. El estudio quedará habilitado una vez se procese la autorización.
        </Alert>
      )}
      {mpStatus === 'failure' && (
        <Alert variant="danger" style={{ marginBottom: '16px' }}>
          <strong>Pago fallido</strong>
          <br />
          No se pudo completar el pago con Mercado Pago. Podés intentar nuevamente.
        </Alert>
      )}

      {isPagoRegistrado && (
        <Alert variant="info" style={{ marginBottom: '16px' }}>
          <strong>Habilitación económica completa</strong>
          <br />
          El estudio ya cuenta con un pago registrado. No se pueden registrar nuevos pagos. Consultá el historial de pagos a continuación.
        </Alert>
      )}

      {pagosPrevios > 0 && (
        <Alert variant="warn">
          <strong>Estudio nuevamente Por pagar: más de cinco inasistencias</strong>
          <br />
          Existe un pago anterior conservado. Esta es una nueva instancia de pago. El pago anterior no se devuelve ni borra.
        </Alert>
      )}

      <Card>
        <SectionHeader title="Presupuesto" />
        {presupuesto ? (
          <>
            <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD {presupuesto.estudio_base_usd}</span></div>
            <div className="row"><span>Genes adicionales: {presupuesto.cantidad_genes_adicionales} × USD {presupuesto.genes_adicionales_usd}</span><span>USD {presupuesto.cantidad_genes_adicionales * presupuesto.genes_adicionales_usd}</span></div>
            <div className="row"><span>Hallazgos secundarios</span><span>{presupuesto.hallazgos_secundarios_registrados ? 'Registrados' : 'No solicitados'}</span></div>
            <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD {presupuesto.total_usd}</span></div>
          </>
        ) : (
          <div style={{ padding: '20px', textAlign: 'center', color: '#666' }}>Cargando presupuesto...</div>
        )}
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        <Card>
          <SectionHeader title="Opción A · Pago particular" />
          <p style={{ margin: '0 0 12px', fontSize: '13px', color: '#4A5563' }}>Pago en una única operación.</p>
          <div className="form-group">
            <Label>Cupón asignado por su médico (opcional)</Label>
            {cuponAsignado ? (
              <label className="checkbox-label">
                <input type="checkbox" checked={aplicarCupon} onChange={e => setAplicarCupon(e.target.checked)} disabled={isPagoRegistrado} />
                Cupón {cuponAsignado.codigo} · {cuponAsignado.porcentaje}% · asignado el {new Date(cuponAsignado.fecha_asignacion).toLocaleDateString('es-AR')} · Vence {new Date(cuponAsignado.fecha_vencimiento).toLocaleDateString('es-AR')}
              </label>
            ) : (
              <div style={{ padding: '12px', background: '#F5F5F5', borderRadius: '6px', fontSize: '13px', color: '#666' }}>
                No tenés cupones de descuento activos para este estudio.
              </div>
            )}
            <p style={{ fontSize: '13px', color: '#4A5563' }}>Aplicarla a este pago es una operación distinta de la asignación.</p>
          </div>
          <div className="row" style={{ borderBottom: 'none', fontWeight: 600, marginTop: '12px' }}>
            <span>A pagar</span>
            <span>USD {presupuesto?.total_usd || 0} {aplicarCupon && cuponAsignado ? `(con descuento ${cuponAsignado.porcentaje}%)` : ''}</span>
          </div>
          <Button variant="primary" type="button" style={{ width: '100%', marginTop: '12px' }} onClick={handlePagar} disabled={loading || isPagoRegistrado || confirmandoPago}>{confirmandoPago ? 'Confirmando acreditación con Mercado Pago...' : 'Pagar (simulado)'}</Button>
          <Button variant="secondary" type="button" style={{ width: '100%', marginTop: '8px' }} onClick={handlePagarMP} disabled={loading || isPagoRegistrado || confirmandoPago}>{confirmandoPago ? 'Confirmando acreditación con Mercado Pago...' : 'Pagar con Mercado Pago'}</Button>
        </Card>

        <Card>
          <SectionHeader title="Opción B · Obra social" />
          <p style={{ margin: '0 0 12px', fontSize: '13px', color: '#4A5563' }}>La autorización se gestiona por fuera del sistema. El administrativo registra la decisión.</p>

          {tieneAutorizada ? (
            <div style={{ padding: '12px', borderRadius: '6px', background: '#DCEBEA', fontSize: '13px' }}>
              <strong style={{ color: '#0A4245' }}>Decisión registrada: Autorizada</strong>
              <br />{autorizacion?.fecha_creacion ? new Date(autorizacion.fecha_creacion).toLocaleDateString() : ''} · cargada por administrativo
            </div>
          ) : tieneRechazada ? (
            <>
              <div style={{ padding: '12px', borderRadius: '6px', background: '#FDECEA', fontSize: '13px' }}>
                <strong style={{ color: '#A02828' }}>Decisión registrada: Rechazada</strong>
                <br />{autorizacion?.fecha_creacion ? new Date(autorizacion.fecha_creacion).toLocaleDateString() : ''} · cargada por administrativo
              </div>
            </>
          ) : (
            <>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                <label style={{ fontSize: '13px', fontWeight: 500, color: '#2B3440' }}>Obra social</label>
                <select
                  style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
                  disabled
                >
                  <option value="">Seleccionar obra social</option>
                  {obrasSociales.map(o => (
                    <option key={o.id} value={o.id}>{o.nombre}</option>
                  ))}
                </select>
              </div>
              <Input label="Número de afiliado" placeholder="Ingresá tu N° de afiliado" disabled />
            </>
          )}
        </Card>
      </div>

      {/* Historial de pagos */}
      <Card>
        <SectionHeader title="Historial de pagos" />
        <div style={{ marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px' }}>
            <input type="checkbox" checked={mostrarTodosPagos} onChange={e => setMostrarTodosPagos(e.target.checked)} />
            Todos mis estudios
          </label>
          {mostrarTodosPagos && (
            <input
              type="text"
              placeholder="Buscar por #estudio, nombre, pago u origen"
              value={filtroHistorial}
              onChange={e => setFiltroHistorial(e.target.value)}
              style={{ padding: '6px 10px', borderRadius: '6px', border: '1px solid var(--color-border)', fontSize: '13px', flex: '1 1 240px' }}
            />
          )}
        </div>
        <Table
          columns={[
            { key: 'estudio', header: 'Estudio', render: (item: Pago) => { const est = estudios.find(e => Number(e.id_estudio) === Number(item.id_estudio)); const nombre = est?.patologias?.join(', ') || 'Estudio'; return `#${String(item.id_estudio).padStart(4, '0')} - ${nombre}`; } },
            { key: 'id_pago', header: 'Pago' },
            { key: 'fecha', header: 'Fecha', render: (item: Pago) => new Date(item.fecha_creacion).toLocaleDateString('es-AR') },
            { key: 'importe', header: 'Importe', render: (item: Pago) => `USD ${item.importe}` },
            { key: 'origen', header: 'Origen' },
            { key: 'cuotas', header: 'Cuotas', render: (item: Pago) => {
              const totales = item.cuotas_totales ?? 1;
              return totales > 1 ? `${totales} cuotas · USD ${(item.monto_por_cuota ?? item.importe).toFixed(2)}/cuota` : '1 cuota';
            }},
            { key: 'comprobante', header: 'Comprobante ARCA', render: (item: Pago) => {
              const comp = (item as any).comprobante_arca;
              if (!comp) return '—';
              if (comp.estado === 'emitido') {
                const pv = String(comp.punto_venta).padStart(4, '0');
                const nro = comp.numero_comprobante ? String(comp.numero_comprobante).padStart(8, '0') : '';
                const cae = comp.cae;
                const vto = comp.vencimiento_cae ? new Date(comp.vencimiento_cae).toLocaleDateString('es-AR') : '';
                return (
                  <div style={{display:'flex', flexDirection:'column', gap:'2px'}}>
                    <span style={{fontWeight:600}}>Factura C {pv}-{nro}</span>
                    <span style={{fontSize:'12px'}}>CAE {cae} vto {vto}</span>
                    <button onClick={() => setComprobanteSeleccionado({pago: item})} style={{fontSize:'12px', color:'#0ea5e9', background:'none', border:'none', cursor:'pointer'}}>Ver comprobante</button>
                  </div>
                );
              }
              if (comp.estado === 'pendiente_reintento' || comp.estado === 'rechazado') {
                return <span style={{color:'#d97706'}}>Pendiente</span>;
              }
              return <span style={{color:'#6b7280'}}>En proceso</span>;
            }},
            { key: 'importe_neto', header: 'Neto', render: (item: Pago) => item.importe_neto ? `USD ${item.importe_neto}` : '—' },
            { key: 'porcentaje_descuento_aplicado', header: 'Descuento', render: (item: Pago) => item.porcentaje_descuento_aplicado ? `${item.porcentaje_descuento_aplicado}%` : '—' },
            { key: 'id_cupon', header: 'Cupón', render: (item: Pago) => item.id_cupon ? `Cupón ${item.id_cupon}` : '—' },
          ]}
          data={(mostrarTodosPagos ? pagosUnificados : pagos).filter(item => {
            if (!mostrarTodosPagos) return true;
            const q = filtroHistorial.trim().toLowerCase();
            if (!q) return true;
            const est = estudios.find(e => Number(e.id_estudio) === Number(item.id_estudio));
            const nombre = est?.patologias?.join(', ') || '';
            const matchesEstudio = `#${String(item.id_estudio).padStart(4,'0')}`.toLowerCase().includes(q) || nombre.toLowerCase().includes(q);
            const matchesPago = String(item.id_pago).includes(q);
            const matchesOrigen = (item.origen || '').toLowerCase().includes(q);
            return matchesEstudio || matchesPago || matchesOrigen;
          })}
          keyExtractor={(item) => `${item.id_estudio}-${item.id_pago}`}
          emptyMessage="No hay pagos registrados"
        />
      </Card>

      <Card>
        <SectionHeader title="Reclamo ante rechazo de obra social" />
        <p style={{ margin: '0 0 12px', fontSize: '14px', lineHeight: 1.5 }}>
          Si su obra social rechazó la cobertura, usted gestiona el reclamo <strong>directamente ante su obra social</strong>, sin intermediación del laboratorio. Presentar el reclamo no habilita el turno: el turno se habilita cuando el administrativo registra una nueva decisión Autorizada.
        </p>
      </Card>

      {comprobanteSeleccionado && createPortal(
        <div id="comprobante-arca-print-sheet" style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }} onClick={() => setComprobanteSeleccionado(null)}>
          <div id="comprobante-arca-printable" style={{ background: 'white', borderRadius: '8px', width: '740px', padding: '24px', boxShadow: '0 8px 32px rgba(0,0,0,0.25)' }} onClick={e => e.stopPropagation()}>
            {(() => {
              const pago = comprobanteSeleccionado.pago;
              const comp = (pago as any).comprobante_arca;
              const est = estudios.find(e => Number(e.id_estudio) === Number(pago.id_estudio));
              const nombreEstudio = est?.patologias?.join(', ') || 'Estudio';
              const pv = String(comp?.punto_venta || '').padStart(4, '0');
              const nro = comp?.numero_comprobante ? String(comp.numero_comprobante).padStart(8, '0') : '';
              const fechaEmision = comp?.fecha_emision ? formatearFechaAR(comp.fecha_emision) : (pago.fecha_creacion ? formatearFechaAR(pago.fecha_creacion) : '');
              const vtoCae = comp?.vencimiento_cae ? formatearFechaAR(comp.vencimiento_cae) : '';
              const importeUsd = Number(comp?.importe_usd ?? pago.importe ?? 0);
              const ctz = Number(comp?.cotizacion_usd ?? 1);
              const importeArs = Number(comp?.importe_ars ?? (importeUsd * ctz));
              const importeArsStr = formatearARS(importeArs);
              const importeUsdStr = formatearUSD(importeUsd);
              const ctzStr = formatearARS(ctz);
              const pacienteNombre = estudio?.paciente_nombre || 'Consumidor Final';
              const qrPayload = armarPayloadQR(comp, fechaEmision);
              const qrSrc = `https://www.afip.gob.ar/fe/qr/?p=${btoa(unescape(encodeURIComponent(qrPayload)))}`;

              return (
                <>
                  {/* Cabecera superior: Emisor | Letra C | FACTURA + datos */}
                  <div className="grid-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '18px' }}>
                    <div style={{ minWidth: '240px' }}>
                      <div style={{ fontSize: '13px', fontWeight: 600, letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: '4px' }}>Emisor</div>
                      <div style={{ fontSize: '15px', fontWeight: 700 }}><strong>Laboratorio Central - Exoma Clínico</strong></div>
                      <div style={{ fontSize: '12px', color: '#333' }}>{DOMICILIO_EMISOR}</div>
                      <div style={{ fontSize: '12px', color: '#333', marginTop: '2px' }}><strong>Condición frente al IVA:</strong> {CONDICION_IVA_EMISOR}</div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', padding: '8px 12px', border: '2px solid #000', background: '#fff' }}>
                      <div style={{ fontSize: '34px', fontWeight: 900, lineHeight: 1, letterSpacing: '-2px' }}>C</div>
                      <div style={{ fontSize: '11px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '1px' }}>cod. 011</div>
                    </div>

                    <div style={{ minWidth: '260px', textAlign: 'right' }}>
                      <div style={{ fontSize: '15px', fontWeight: 800, letterSpacing: '2px' }}>FACTURA</div>
                      <div style={{ fontSize: '13px', fontWeight: 700, marginTop: '6px' }}>{pv}-{nro}</div>
                      <div style={{ fontSize: '12px', color: '#333', marginTop: '4px' }}><strong>Punto de Venta:</strong> {pv}</div>
                      <div style={{ fontSize: '12px', color: '#333' }}><strong>Comp. Nro:</strong> {nro}</div>
                      <div style={{ fontSize: '12px', color: '#333', marginTop: '4px' }}><strong>Fecha de Emisión:</strong> {fechaEmision}</div>
                      <div style={{ fontSize: '12px', color: '#333' }}><strong>CUIT:</strong> {comp?.emisor_cuit || CUIT_EMISOR}</div>
                      <div style={{ fontSize: '12px', color: '#333', marginTop: '4px' }}><strong>Ingresos Brutos:</strong> {INGRESOS_BRUTOS}</div>
                      <div style={{ fontSize: '12px', color: '#333' }}><strong>Período Facturado:</strong> {PERIODO_DESDE} / {PERIODO_HASTA}</div>
                      <div style={{ fontSize: '11px', color: '#666', marginTop: '6px' }}>Concepto: Servicios</div>
                    </div>
                  </div>

                  <hr style={{ border: 'none', borderTop: '1px solid #000', margin: '0 0 14px 0' }} />

                  {/* Bloque Receptor */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px' }}>
                    <div style={{ minWidth: '300px' }}>
                      <div style={{ fontSize: '13px', fontWeight: 600, letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: '4px' }}>Receptor (Paciente)</div>
                      <div style={{ fontSize: '14px', fontWeight: 600 }}>{comp?.receptor_nombre || pacienteNombre}</div>
                      {comp?.receptor_doc_tipo === 'Consumidor Final' ? (
                        <div style={{ fontSize: '12px', color: '#333', marginTop: '4px' }}><strong>DNI / CUIT:</strong> Consumidor Final</div>
                      ) : (
                        <div style={{ fontSize: '12px', color: '#333', marginTop: '4px' }}><strong>{comp?.receptor_doc_tipo}:</strong> {comp?.receptor_doc_nro || '—'}</div>
                      )}
                      <div style={{ fontSize: '12px', color: '#333' }}><strong>Condición frente al IVA:</strong> {comp?.receptor_doc_tipo === 'CUIT' ? 'Responsable Inscripto' : 'Consumidor Final'}</div>
                    </div>
                    <div style={{ textAlign: 'right', fontSize: '12px', color: '#666' }}>
                      <div><strong>Tipo de comprobante:</strong> Factura C</div>
                      <div><strong>Código:</strong> 011</div>
                    </div>
                  </div>

                  <hr style={{ border: 'none', borderTop: '1px solid #000', margin: '0 0 14px 0' }} />

                  {/* Detalle de ítems */}
                  <div style={{ fontSize: '12px' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: '10px' }}>
                      <thead>
                        <tr style={{ borderBottom: '2px solid #000', textAlign: 'left' }}>
                          <th style={{ padding: '4px 0', fontSize: '11px', fontWeight: 600, color: '#555', paddingRight: '16px' }}>Código</th>
                          <th style={{ padding: '4px 0', fontSize: '11px', fontWeight: 600, color: '#555' }}>Descripción</th>
                          <th style={{ padding: '4px 0', fontSize: '11px', fontWeight: 600, color: '#555', textAlign: 'center' }}>Cantidad</th>
                          <th style={{ padding: '4px 8px', fontSize: '11px', fontWeight: 600, color: '#555', textAlign: 'right' }}>Importe USD</th>
                          <th style={{ padding: '4px 8px', fontSize: '11px', fontWeight: 600, color: '#555', textAlign: 'right' }}>Cotización</th>
                          <th style={{ padding: '4px 8px', fontSize: '11px', fontWeight: 600, color: '#555', textAlign: 'right' }}>Importe ARS</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr style={{ borderBottom: '1px solid #e5e7eb' }}>
                          <td style={{ padding: '6px 0', fontSize: '12px', paddingRight: '16px' }}>0001</td>
                          <td style={{ padding: '6px 0', fontSize: '12px' }}>Servicios de análisis genético clínico - Estudio #{String(pago.id_estudio).padStart(4,'0')}</td>
                          <td style={{ padding: '6px 0', fontSize: '12px', textAlign: 'center' }}>1</td>
                          <td style={{ padding: '6px 8px', fontSize: '12px', textAlign: 'right' }}>USD {importeUsdStr}</td>
                          <td style={{ padding: '6px 8px', fontSize: '12px', textAlign: 'right' }}>1 USD = ARS {ctzStr}</td>
                          <td style={{ padding: '6px 8px', fontSize: '12px', fontWeight: 700, textAlign: 'right' }}>ARS {importeArsStr}</td>
                        </tr>
                      </tbody>
                    </table>

                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '16px', fontSize: '13px', fontWeight: 700 }}>
                      <div><strong>Importe Total:</strong> ARS {importeArsStr}</div>
                    </div>
                  </div>

                  <hr style={{ border: 'none', borderTop: '1px solid #000', margin: '14px 0 12px 0' }} />

                  {/* Pie fiscal: QR + CAE */}
                  <div className="grid-pie" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
                    <div style={{ textAlign: 'center', minWidth: '160px' }}>
                      <img src={qrDataUrl || qrSrc} alt="QR AFIP" style={{ width: '110px', height: '110px', border: '1px solid #ccc', background: '#fff' }} />
                      <div style={{ fontSize: '11px', color: '#666', marginTop: '4px' }}>Código QR (RG 4892)</div>
                      <div style={{ fontSize: '11px', color: '#666' }}>https://www.afip.gob.ar/fe/qr/</div>
                    </div>

                    <div style={{ textAlign: 'left' }}>
                      <div style={{ fontSize: '15px', fontWeight: 800, marginBottom: '4px' }}><strong>CAE N°:</strong> {comp?.cae || '—'}</div>
                      <div style={{ fontSize: '13px', color: '#333' }}><strong>Fecha de Vto. de CAE:</strong> {vtoCae || '—'}</div>
                      <div style={{ fontSize: '13px', color: '#333', marginTop: '6px' }}><strong>Estado:</strong> {comp?.estado === 'emitido' ? 'Emitido' : comp?.estado || '—'}</div>
                      <div style={{ fontSize: '11px', color: '#666', marginTop: '8px' }}>Comprobante generado por ARCA - Factura C Electrónica</div>
                    </div>
                  </div>

                  {/* Botones de acción (no imprimibles) */}
                  <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '20px', borderTop: '1px solid #e5e7eb', paddingTop: '12px' }}>
                    <button className="no-print" onClick={handleImprimirComprobante} style={{ padding: '8px 16px', borderRadius: '6px', border: '1px solid #999', background: '#fff', cursor: 'pointer', fontSize: '13px' }}>Imprimir / Guardar PDF</button>
                    <button className="no-print" onClick={() => setComprobanteSeleccionado(null)} style={{ padding: '8px 16px', borderRadius: '6px', border: 'none', background: '#111827', color: '#fff', cursor: 'pointer', fontSize: '13px' }}>Cerrar</button>
                    <button className="no-print" onClick={() => setComprobanteSeleccionado(null)} style={{ border: 'none', background: 'transparent', fontSize: '24px', cursor: 'pointer', padding: '0', lineHeight: 1, marginLeft: 'auto' }}>×</button>
                  </div>
                </>
              );
            })()}
          </div>
        </div>
      , document.body)}
    </div>
    </>
  );
}