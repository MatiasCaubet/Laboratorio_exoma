import { Card, SectionHeader, Tag, Button, Input, Alert, Label } from '@/components/ui';

export function Presupuesto() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Presupuesto y habilitación económica</h1>
        <p className="page-subtitle">Estudio [EST-0001] · Solicitado por Dr/a. [Nombre Apellido]. El turno se habilita después del pago o de la autorización de la obra social.</p>
      </div>

      <Alert variant="warn">
        <strong>Estudio nuevamente Por pagar: más de cinco inasistencias</strong>
        <br />
        Mensaje en pantalla de ejemplo, cuando corresponde. La habilitación anterior ya no permite sacar turno; se requiere una nueva instancia de pago. El pago anterior se conserva registrado; no se muestra devolución.
        <Tag variant="pend">P-10 · importe y obra social</Tag>
      </Alert>

      <Card>
        <SectionHeader title="Presupuesto" tag={<Tag variant="bd">1 · BD: presupuesto del estudio</Tag>} />
        <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD 500</span></div>
        <div className="row"><span>Genes adicionales: [n] × USD 30</span><span>USD [n × 30]</span></div>
        <div className="row"><span>Hallazgos secundarios <Tag variant="pend">P-04</Tag></span><span>[A definir]</span></div>
        <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD [total]</span></div>
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        <Card>
          <SectionHeader title="Opción A · Pago particular" tag={<Tag variant="src">2 · FUENTE: paciente</Tag>} />
          <p style={{ margin: '0 0 12px', fontSize: '13px', color: '#4A5563' }}>Pago simulado en una única operación (sin pasarela real).</p>
          <div className="form-group">
            <Label>Cupón asignado por su médico (opcional)</Label>
            <label className="checkbox-label">
              <input type="checkbox" /> Unidad de Cupón de [20]% · asignada por Dr/a. [Nombre Apellido]
            </label>
            <p style={{ fontSize: '13px', color: '#4A5563' }}>Aplicarla a este pago es una operación distinta de la asignación. El Módulo de cupones valida vigencia y uso previo.</p>
          </div>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
            <Tag variant="api">3 · Módulo de cupones</Tag>
            <Tag variant="pend">P-07</Tag>
            <Tag variant="pend">QR · Deseable</Tag>
          </div>
          <div className="row" style={{ borderBottom: 'none', fontWeight: 600, marginTop: '12px' }}><span>A pagar</span><span>USD [total con descuento]</span></div>
          <Button variant="primary" type="button" style={{ width: '100%', marginTop: '12px' }}>Pagar (simulado)</Button>
          <Tag variant="bd" style={{ display: 'block', marginTop: '8px', textAlign: 'center' }}>4 · BD: registro del pago</Tag>
        </Card>

        <Card>
          <SectionHeader title="Opción B · Obra social" tag={<Tag variant="api">5 · Módulo de obras sociales</Tag>} />
          <p style={{ margin: '0 0 12px', fontSize: '13px', color: '#4A5563' }}>La autorización se gestiona por fuera del sistema. El administrativo registra la decisión.</p>
          <Input label="Obra social" placeholder="[Obra social]" />
          <Input label="Número de afiliado" placeholder="[Nº afiliado]" />
          <Button variant="secondary" type="button" style={{ width: '100%', marginBottom: '12px' }}>Solicitar cobertura</Button>
          <div style={{ padding: '12px', borderRadius: '6px', background: '#F7F9F8', fontSize: '13px' }}>
            <strong>Decisión registrada: Rechazada</strong>
            <br />[dd/mm/aaaa] · cargada por administrativo
            <Tag variant="bd" style={{ display: 'inline-block', marginTop: '8px' }}>6 · BD: autorización</Tag>
          </div>
          <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
            <Tag variant="pend">P-06</Tag> Cobertura parcial sin política definida.
          </p>
        </Card>
      </div>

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