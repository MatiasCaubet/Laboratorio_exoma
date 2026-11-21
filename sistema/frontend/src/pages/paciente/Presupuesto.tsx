import { useState, useEffect, useCallback } from 'react';
import { Card, SectionHeader, Tag, Button, Input, Alert, Label, Table } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import type { Presupuesto, ObraSocialCatalogo, Autorizacion, CuponAsignadoOut, Pago } from '@/types';

interface EstudioInfo {
  id_estudio: number;
  paciente_nombre: string;
  medico_nombre: string;
}

export function Presupuesto() {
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

  const [estudio] = useState<EstudioInfo>({ id_estudio: 1, paciente_nombre: 'Paciente', medico_nombre: 'Dr. Ejemplo' });
  const [presupuesto, setPresupuesto] = useState<Presupuesto | null>(null);
  const [obrasSociales, setObrasSociales] = useState<ObraSocialCatalogo[]>([]);
  const [autorizacion, setAutorizacion] = useState<Autorizacion | null>(null);
  const [cuponAsignado, setCuponAsignado] = useState<CuponAsignadoOut | null>(null);
  const [aplicarCupon, setAplicarCupon] = useState(false);
  const [pagosPrevios] = useState<number>(0);
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [loading, setLoading] = useState(false);

  const cargarDatos = useCallback(async () => {
    const estudioId = 1;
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
  }, [obtenerPresupuesto, listarObrasSociales, listarAutorizaciones, obtenerCuponPaciente, obtenerPagos]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    cargarDatos();
  }, [cargarDatos]);

  const handlePagar = async () => {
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
                <input type="checkbox" checked={aplicarCupon} onChange={e => setAplicarCupon(e.target.checked)} />
                Unidad de Cupón de {cuponAsignado.porcentaje}% · asignada por Dr/a. [Nombre Apellido] · Vence {cuponAsignado.fecha_vencimiento}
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
          <Button variant="primary" type="button" style={{ width: '100%', marginTop: '12px' }} onClick={handlePagar} disabled={loading}>Pagar (simulado)</Button>
          <Button variant="secondary" type="button" style={{ width: '100%', marginTop: '8px' }} onClick={handlePagarMP} disabled={loading}>Pagar con Mercado Pago (Sandbox)</Button>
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
      {pagos && pagos.length > 0 && (
        <Card>
          <SectionHeader title="Historial de pagos" tag={<Tag variant="bd">4 · BD: pagos del estudio</Tag>} />
          <Table
            columns={[
              { key: 'id_pago', header: 'Pago' },
              { key: 'fecha', header: 'Fecha', render: (item: Pago) => new Date(item.fecha_creacion).toLocaleDateString('es-AR') },
              { key: 'importe', header: 'Importe', render: (item: Pago) => `USD ${item.importe}` },
              { key: 'origen', header: 'Origen' },
              { key: 'importe_neto', header: 'Neto', render: (item: Pago) => item.importe_neto ? `USD ${item.importe_neto}` : '—' },
              { key: 'porcentaje_descuento_aplicado', header: 'Descuento', render: (item: Pago) => item.porcentaje_descuento_aplicado ? `${item.porcentaje_descuento_aplicado}%` : '—' },
              { key: 'id_cupon', header: 'Cupón', render: (item: Pago) => item.id_cupon ? `Cupón ${item.id_cupon}` : '—' },
            ]}
            data={pagos}
            keyExtractor={(item) => String(item.id_pago)}
            emptyMessage="No hay pagos registrados"
          />
        </Card>
      )}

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