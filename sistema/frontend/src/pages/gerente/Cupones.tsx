import { Card, SectionHeader, Tag, StatePill, Button, Input, Table } from '@/components/ui';

const mockCupones = [
  { id: 'CPN-001', porcentaje: 20, medico: 'Dr. Pérez', paciente: '—', estado: 'Disponible', fecha: '10/03/2024' },
  { id: 'CPN-002', porcentaje: 20, medico: 'Dra. García', paciente: 'Fernández, Lucía', estado: 'Asignado', fecha: '12/03/2024' },
  { id: 'CPN-003', porcentaje: 15, medico: 'Dr. López', paciente: 'Rojas, Mateo', estado: 'Usado', fecha: '08/03/2024' },
];

export function Cupones() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Cupones</h1>
        <p className="page-subtitle">Creación conjunta de unidades por cantidad y descuento porcentual; asignación por grupo/cantidad a médico interno. D-19</p>
      </div>

      <Card>
        <SectionHeader title="Crear cupones" tag={<Tag variant="src">1 · FUENTE: gerente médico</Tag>} />
        <div className="grid-3" style={{ marginBottom: '12px' }}>
          <Input label="Cantidad de unidades" type="number" placeholder="[n]" />
          <Input label="Descuento porcentual" type="number" placeholder="[%]" />
        </div>
        <div className="grid-3" style={{ marginBottom: '12px' }}>
          <Input label="Asignar a médico (grupo)" placeholder="Seleccionar médico" />
          <Input label="Cantidad por médico" type="number" placeholder="[n]" />
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '12px' }}>
          <Tag variant="api">2 · Módulo de cupones</Tag> Validación de vigencia y uso previo al pagar.
          <Tag variant="pend">P-07</Tag> Límites, fijo adicional, obra social y vigencias pendientes.
        </p>
        <Button variant="primary" type="button">Crear cupones</Button>
      </Card>

      <Card>
        <SectionHeader title="Cupones creados" tag={<Tag variant="bd">3 · BD: cupones</Tag>} />
        <Table
          columns={[
            { key: 'id', header: 'Cupón' },
            { key: 'porcentaje', header: 'Descuento', render: (item) => `${item.porcentaje}%` },
            { key: 'medico', header: 'Médico asignado' },
            { key: 'paciente', header: 'Paciente' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item) => {
                const variants: Record<string, 'success' | 'default' | 'muted'> = {
                  Disponible: 'success',
                  Asignado: 'default',
                  Usado: 'muted',
                };
                return <StatePill variant={variants[item.estado] || 'default'}>{item.estado}</StatePill>;
              },
            },
            { key: 'fecha', header: 'Fecha creación' },
            {
              key: 'actions',
              header: 'Acciones',
              render: (item) =>
                item.estado === 'Disponible' ? (
                  <Button size="sm" variant="secondary">Reasignar</Button>
                ) : item.estado === 'Asignado' ? (
                  <Button size="sm" variant="secondary">Ver detalle</Button>
                ) : (
                  <Tag variant="bd">Usado</Tag>
                ),
            },
          ]}
          data={mockCupones}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay cupones creados"
        />
      </Card>

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="src">1</Tag> El gerente médico crea conjuntamente cantidad con porcentaje.</span>
        <span><Tag variant="bd">2</Tag> Asigna por grupo/cantidad a médico registrado interno sin Ministerio.</span>
        <span><Tag variant="bd">3</Tag> Médico asigna digitalmente una unidad al paciente y reduce disponibilidad.</span>
        <span><Tag variant="api">4</Tag> Módulo de cupones valida vigencia y uso previo.</span>
        <span><Tag variant="pend">P-07</Tag> Límites, fijo adicional, obra social y vigencias pendientes.</span>
        <span><Tag variant="pend">P-09</Tag> Seguridad autoregistro admin pendiente.</span>
      </div>
    </div>
  );
}