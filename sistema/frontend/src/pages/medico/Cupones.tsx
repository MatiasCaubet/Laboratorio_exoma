import { Card, SectionHeader, Table, Tag, StatePill, Button, Input } from '@/components/ui';

const mockCupones = [
  { id: 'CPN-001', porcentaje: 20, paciente: 'Fernández, Lucía', estudio: 'EST-0001', estado: 'Asignado', fecha: '10/03/2024' },
  { id: 'CPN-002', porcentaje: 15, paciente: '—', estudio: '—', estado: 'Disponible', fecha: '15/03/2024' },
  { id: 'CPN-003', porcentaje: 20, paciente: 'Rojas, Mateo', estudio: 'EST-0002', estado: 'Usado', fecha: '05/03/2024' },
];

export function Cupones() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Cupones</h1>
        <p className="page-subtitle">Asignación digital de unidades de cupón a pacientes. D-19: reduce disponibilidad del médico.</p>
      </div>

      <Card>
        <SectionHeader title="Cupones asignados por gerente" tag={<Tag variant="bd">1 · BD: cupones del médico</Tag>} />
        <Table
          columns={[
            { key: 'id', header: 'Cupón' },
            { key: 'porcentaje', header: 'Descuento', render: (item) => `${item.porcentaje}%` },
            { key: 'paciente', header: 'Paciente' },
            { key: 'estudio', header: 'Estudio' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item) => {
                const variants: Record<string, 'success' | 'default' | 'urgent' | 'muted'> = {
                  Asignado: 'default',
                  Disponible: 'success',
                  Usado: 'muted',
                };
                return <StatePill variant={variants[item.estado] || 'default'}>{item.estado}</StatePill>;
              },
            },
            { key: 'fecha', header: 'Fecha asignación' },
            {
              key: 'actions',
              header: 'Acciones',
              render: (item) =>
                item.estado === 'Disponible' ? (
                  <Button size="sm" variant="primary">Asignar a paciente</Button>
                ) : item.estado === 'Asignado' ? (
                  <Button size="sm" variant="secondary">Ver detalle</Button>
                ) : (
                  <Tag variant="bd">Usado</Tag>
                ),
            },
          ]}
          data={mockCupones}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay cupones asignados"
        />
      </Card>

      <Card>
        <SectionHeader title="Asignar cupón a paciente" tag={<Tag variant="src">2 · FUENTE: médico</Tag>} />
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Cupón disponible" placeholder="Seleccionar cupón" />
          <Input label="Paciente" placeholder="Buscar paciente por DNI o nombre" />
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '12px' }}>
          <Tag variant="api">3 · API ← Módulo de cupones</Tag> Validación de vigencia y uso previo.
          <Tag variant="pend">P-07</Tag> Límites, fijo adicional, obra social y vigencias pendientes.
        </p>
        <Button variant="primary" type="button">Asignar cupón</Button>
      </Card>
    </div>
  );
}