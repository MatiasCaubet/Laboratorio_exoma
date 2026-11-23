import { useState, useEffect, useCallback } from 'react';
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
          return;
        }
        if (attempts >= maxAttempts) {
          setConfirmandoPago(false);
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

  const isPagoRegistrado = pagos && pagos.length > 0;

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
        // Recargar datos para mostrar el nuevo pago
        await cargarDatos();
        alert(`Pago registrado exitosamente. Importe neto: USD ${result.importe_neto}`);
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

  return (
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
          Existe un pago anterior conservado (D-16). Esta es una nueva instancia de pago. El pago anterior no se devuelve ni borra.
          <Tag variant="pend">P-10 · importe y obra social</Tag>
        </Alert>
      )}

      <Card>
        <SectionHeader title="Presupuesto" tag={<Tag variant="bd">1 · BD: presupuesto del estudio</Tag>} />
        {presupuesto ? (
          <>
            <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD {presupuesto.estudio_base_usd}</span></div>
            <div className="row"><span>Genes adicionales: {presupuesto.cantidad_genes_adicionales} × USD {presupuesto.genes_adicionales_usd}</span><span>USD {presupuesto.cantidad_genes_adicionales * presupuesto.genes_adicionales_usd}</span></div>
            <div className="row"><span>Hallazgos secundarios <Tag variant="pend">P-04</Tag></span><span>{presupuesto.hallazgos_secundarios_registrados ? 'Registrados' : 'No solicitados'}</span></div>
            <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD {presupuesto.total_usd}</span></div>
          </>
        ) : (
          <div style={{ padding: '20px', textAlign: 'center', color: '#666' }}>Cargando presupuesto...</div>
        )}
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        <Card>
          <SectionHeader title="Opción A · Pago particular" tag={<Tag variant="src">2 · FUENTE: paciente</Tag>} />
          <p style={{ margin: '0 0 12px', fontSize: '13px', color: '#4A5563' }}>Pago simulado en una única operación (sin pasarela real).</p>
          <div className="form-group">
            <Label>Cupón asignado por su médico (opcional)</Label>
            {cuponAsignado ? (
              <label className="checkbox-label">
                <input type="checkbox" checked={aplicarCupon} onChange={e => setAplicarCupon(e.target.checked)} disabled={isPagoRegistrado} />
                Cupón {cuponAsignado.codigo} · {cuponAsignado.porcentaje}% · asignado el {new Date(cuponAsignado.fecha_asignacion).toLocaleDateString('es-AR')} · Vence {new Date(cuponAsignado.fecha_vencimiento).toLocaleDateString('es-AR')}
              </label>
            ) : (
              <div style={{ padding: '12px', background: '#F5F5F5', borderRadius: '6px', fontSize: '13px', color: '#666' }}>
                <em>Placeholder Feature 2/3:</em> Sección de cupón se habilitará cuando se implemente el flujo de cupones.
                <br />Aquí se mostrará: código, %, médico asignado, vigencia.
              </div>
            )}
            <p style={{ fontSize: '13px', color: '#4A5563' }}>Aplicarla a este pago es una operación distinta de la asignación. El Módulo de cupones valida vigencia y uso previo.</p>
          </div>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
            <Tag variant="api">3 · Módulo de cupones</Tag>
            <Tag variant="pend">P-07</Tag>
            <Tag variant="pend">QR · Deseable</Tag>
          </div>
          <div className="row" style={{ borderBottom: 'none', fontWeight: 600, marginTop: '12px' }}>
            <span>A pagar</span>
            <span>USD {presupuesto?.total_usd || 0} {aplicarCupon && cuponAsignado ? `(con descuento ${cuponAsignado.porcentaje}%)` : ''}</span>
          </div>
          <Button variant="primary" type="button" style={{ width: '100%', marginTop: '12px' }} onClick={handlePagar} disabled={loading || isPagoRegistrado || confirmandoPago}>{confirmandoPago ? 'Confirmando acreditación con Mercado Pago...' : 'Pagar (simulado)'}</Button>
          <Button variant="secondary" type="button" style={{ width: '100%', marginTop: '8px' }} onClick={handlePagarMP} disabled={loading || isPagoRegistrado || confirmandoPago}>{confirmandoPago ? 'Confirmando acreditación con Mercado Pago...' : 'Pagar con Mercado Pago (Sandbox)'}</Button>
          <Tag variant="bd" style={{ display: 'block', marginTop: '8px', textAlign: 'center' }}>4 · BD: registro del pago</Tag>
        </Card>

        <Card>
          <SectionHeader title="Opción B · Obra social" tag={<Tag variant="api">5 · Módulo de obras sociales</Tag>} />
          <p style={{ margin: '0 0 12px', fontSize: '13px', color: '#4A5563' }}>La autorización se gestiona por fuera del sistema. El administrativo registra la decisión.</p>

          {tieneAutorizada ? (
            <div style={{ padding: '12px', borderRadius: '6px', background: '#DCEBEA', fontSize: '13px' }}>
              <strong style={{ color: '#0A4245' }}>Decisión registrada: Autorizada</strong>
              <br />{autorizacion?.fecha_creacion ? new Date(autorizacion.fecha_creacion).toLocaleDateString() : '[fecha]'} · cargada por administrativo
              <Tag variant="bd" style={{ display: 'inline-block', marginTop: '8px', background: '#DCEBEA', color: '#0A4245' }}>6 · BD: autorización</Tag>
            </div>
          ) : tieneRechazada ? (
            <>
              <div style={{ padding: '12px', borderRadius: '6px', background: '#FDECEA', fontSize: '13px' }}>
                <strong style={{ color: '#A02828' }}>Decisión registrada: Rechazada</strong>
                <br />{autorizacion?.fecha_creacion ? new Date(autorizacion.fecha_creacion).toLocaleDateString() : '[fecha]'} · cargada por administrativo
                <Tag variant="bd" style={{ display: 'inline-block', marginTop: '8px', background: '#FDECEA', color: '#A02828' }}>6 · BD: autorización</Tag>
              </div>
              <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
                <Tag variant="pend">P-06</Tag> Cobertura parcial sin política definida.
              </p>
            </>
          ) : (
            <>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                <label style={{ fontSize: '13px', fontWeight: 500, color: '#2B3440' }}>Obra social</label>
                <select
                  style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
                  disabled
                >
                  <option value="">Seleccionar obra social (solo catálogo)</option>
                  {obrasSociales.map(o => (
                    <option key={o.id} value={o.id}>{o.nombre}</option>
                  ))}
                </select>
              </div>
              <Input label="Número de afiliado" placeholder="[Nº afiliado]" disabled />
              <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
                <Tag variant="src">Solo catálogo</Tag> El administrativo registra la decisión (D-25). No hay botón Solicitar cobertura.
              </p>
            </>
          )}
        </Card>
      </div>

      {/* Historial de pagos */}
      <Card>
        <SectionHeader title="Historial de pagos" tag={<Tag variant="bd">4 · BD: pagos del estudio</Tag>} />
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
        <SectionHeader title="Reclamo ante rechazo de obra social" tag={<Tag variant="pend">P-25</Tag>} />
        <p style={{ margin: '0 0 12px', fontSize: '14px', lineHeight: 1.5 }}>
          Si su obra social rechazó la cobertura, usted gestiona el reclamo <strong>directamente ante su obra social</strong>, sin intermediación del laboratorio. Presentar el reclamo no habilita el turno: el turno se habilita cuando el administrativo registra una nueva decisión Autorizada.
        </p>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="pend">P-25</Tag> Canal, documento y si el reclamo se gestiona dentro o fuera de la aplicación: a definir. Por eso no se dibuja carga de archivos ni envío.
        </p>
      </Card>
    </div>
  );
}