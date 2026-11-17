import { Card, SectionHeader, Tag, Button, Input, Table } from '@/components/ui';

const mockPresupuestos = [
  { id: 'EST-0001', paciente: 'Fernández, Lucía', patologias: 'Fabry', genes: 7, hallazgos: 'Sí', estado: 'Creado' },
  { id: 'EST-0002', paciente: 'Rojas, Mateo', patologias: 'Pompe', genes: 4, hallazgos: 'No', estado: 'Creado' },
];

export function Presupuestos() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Presupuestos y obras sociales</h1>
        <p className="page-subtitle">Emisión de presupuestos (USD 500 base + USD 30/gen adicional) y registro de decisión de obra social.</p>
      </div>

      <Card>
        <SectionHeader
          title="Pendientes de presupuesto"
          tag={<Tag variant="bd">1 · BD: estudios en estado Creado</Tag>}
        />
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
              render: () => <Button size="sm" variant="primary">Emitir presupuesto</Button>,
            },
          ]}
          data={mockPresupuestos}
          keyExtractor={(item) => item.id}
        />
      </Card>

      <Card>
        <SectionHeader title="Emitir presupuesto" tag={<Tag variant="src">2 · FUENTE: administrativo</Tag>} />
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Estudio" placeholder="Seleccionar estudio" />
          <Input label="Paciente" readOnly defaultValue="[Apellido, Nombre]" />
        </div>
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Patologías" readOnly defaultValue="[Patologías]" />
          <Input label="Total genes" readOnly defaultValue="[n]" />
        </div>
        <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD 500</span></div>
        <div className="row"><span>Genes adicionales: [n] × USD 30</span><span>USD [n × 30]</span></div>
        <div className="row"><span>Hallazgos secundarios <Tag variant="pend">P-04</Tag></span><span>[A definir]</span></div>
        <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD [total]</span></div>
        <Button variant="primary" type="button" style={{ marginTop: '12px', width: '100%' }}>Confirmar y emitir</Button>
        <Tag variant="bd" style={{ display: 'block', marginTop: '8px', textAlign: 'center' }}>3 · BD: presupuesto emitido</Tag>
      </Card>

      <Card>
        <SectionHeader title="Registro de decisión de obra social" tag={<Tag variant="bd">4 · BD: autorizaciones</Tag>} />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'obraSocial', header: 'Obra social' },
            { key: 'afiliado', header: 'Nº afiliado' },
            {
              key: 'decision',
              header: 'Decisión',
              render: (item) =>
                item.decision === 'Autorizada' ? (
                  <Tag variant="bd" style={{ background: '#DCEBEA', color: '#0A4245' }}>Autorizada</Tag>
                ) : (
                  <Tag variant="out">Rechazada</Tag>
                ),
            },
            { key: 'fecha', header: 'Fecha' },
            { key: 'registrado', header: 'Registrado por' },
          ]}
          data={[
            { id: 'EST-0003', paciente: 'García, Sofía', obraSocial: 'OSDE', afiliado: '123456', decision: 'Autorizada', fecha: '10/03/2024', registrado: 'Admin 1' },
            { id: 'EST-0004', paciente: 'López, Diego', obraSocial: 'Swiss Medical', afiliado: '789012', decision: 'Rechazada', fecha: '12/03/2024', registrado: 'Admin 2' },
          ]}
          keyExtractor={(item) => item.id}
        />
        <div className="grid-2" style={{ marginTop: '16px', marginBottom: '12px' }}>
          <Input label="Estudio" placeholder="Seleccionar estudio" />
          <Input label="Obra social" placeholder="Seleccionar obra social" />
        </div>
        <Input label="Número de afiliado" placeholder="[Nº afiliado]" style={{ maxWidth: '300px', marginBottom: '12px' }} />
        <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
          <Button variant="primary" type="button">Registrar Autorizada</Button>
          <Button variant="secondary" type="button">Registrar Rechazada</Button>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="api">5 · API ← Módulo de obras sociales</Tag> Catálogo con % de cobertura.
          <Tag variant="pend">P-06</Tag> Cobertura parcial sin política.
          <Tag variant="pend">P-07</Tag> Límites/reglas cupones.
          <Tag variant="pend">P-32</Tag> Alta estudio en módulo OS pendiente.
        </p>
      </Card>
    </div>
  );
}