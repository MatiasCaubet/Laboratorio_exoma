import { Card, SectionHeader, Tag, StatePill, Button, Table, Label } from '@/components/ui';

const mockActividades = [
  { tipo: 'Generación de presupuesto', cantidad: 3, estudios: 'En estado Creado', link: '/admin/presupuestos' },
  { tipo: 'Registro de decisión de obra social', cantidad: 2, estudios: 'En Pendiente de autorización', link: '/admin/presupuestos', pendiente: 'P-23' },
  { tipo: 'Programación de retiro de FedEx', cantidad: 1, estudios: 'Sample sets sellados sin retiro programado', link: '/admin/envios', pendiente: 'P-23' },
];

const mockPresupuestos = [
  { id: 'EST-0001', paciente: 'Fernández, Lucía', patologias: 'Fabry', genes: 7, hallazgos: 'Sí' },
  { id: 'EST-0008', paciente: 'Rojas, Mateo', patologias: 'Pompe', genes: 4, hallazgos: 'No' },
];

export function Bandeja() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Bandeja de actividades pendientes</h1>
        <p className="page-subtitle">Pantalla inicial del administrativo: actividades pendientes agrupadas por tipo, con su cantidad. D-17</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        {mockActividades.map((act) => (
          <Card
            key={act.tipo}
            style={{
              border: act.tipo.includes('presupuesto') ? '2px solid #0F5F63' : '1px solid var(--color-border)',
              background: act.tipo.includes('presupuesto') ? '#F2F8F7' : 'white',
              textDecoration: 'none',
              color: 'inherit',
            }}
            onClick={() => {}}
          >
            <SectionHeader title={act.tipo} />
            <p style={{ fontSize: '32px', fontWeight: 700, margin: '8px 0' }}>{act.cantidad}</p>
            <p style={{ fontSize: '13px', color: '#4A5563' }}>
              {act.estudios}
              {act.pendiente && <Tag variant="pend" style={{ marginLeft: '8px' }}>{act.pendiente}</Tag>}
            </p>
          </Card>
        ))}
      </div>

      <p style={{ fontSize: '13px', color: '#4A5563' }}>
        <Tag variant="bd">1 · BD: actividades agrupadas por tipo</Tag>
        <Tag variant="pend">P-23</Tag> Catálogo definitivo de actividades, bandeja compartida/asignada e intervención ministerial: a definir.
      </p>

      <Card>
        <SectionHeader
          title={`Generación de presupuesto · ${mockPresupuestos.length} elementos`}
          tag={<Tag variant="bd">2 · BD: elementos del grupo</Tag>}
        />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'patologias', header: 'Patologías' },
            { key: 'genes', header: 'Genes' },
            { key: 'hallazgos', header: 'Hallazgos secundarios' },
            {
              key: 'actions',
              header: 'Acción',
              render: () => <Button size="sm" variant="secondary">Ver detalle</Button>,
            },
          ]}
          data={mockPresupuestos}
          keyExtractor={(item) => item.id}
        />
      </Card>

      <Card>
        <SectionHeader title="Detalle · [EST-0001]" tag={<Tag variant="out">3 · SALIDA: detalle y circuito del estudio</Tag>} />
        <div className="grid-3" style={{ marginBottom: '16px', fontSize: '14px' }}>
          <div><Label>Paciente</Label> Fernández, Lucía · DNI [DNI]</div>
          <div><Label>Médico tratante</Label> Dr/a. [Nombre Apellido]</div>
          <div><Label>Estado actual</Label><StatePill variant="default">Creado</StatePill></div>
        </div>
        <div style={{ paddingTop: '12px', borderTop: '1px solid var(--color-divider)' }}>
          <Label style={{ marginBottom: '8px' }}>Circuito del estudio</Label>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center', fontSize: '12px' }}>
            <StatePill variant="default">Creado</StatePill>
            <span>→</span>
            <StatePill variant="muted">Por pagar / Pendiente de autorización</StatePill>
            <span>→</span>
            <StatePill variant="muted">Turno sacado</StatePill>
            <span>→</span>
            <StatePill variant="muted">Listo para retirar</StatePill>
            <span>→</span>
            <StatePill variant="muted">En viaje a la Facility de secuenciación</StatePill>
            <span>→</span>
            <StatePill variant="muted">Siendo procesado en la Facility de secuenciación</StatePill>
            <span>→</span>
            <StatePill variant="muted">Datos crudos recibidos desde la Facility de secuenciación</StatePill>
            <span>→</span>
            <StatePill variant="muted">En análisis de un bioinformático</StatePill>
            <span>→</span>
            <StatePill variant="muted">Informado</StatePill>
          </div>
          <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
            Los estados de la Muestra y del Sample set se registran aparte.
            <Tag variant="pend">P-13</Tag> Nombre del estado entre la habilitación y el turno.
            <Tag variant="pend">P-14</Tag> Destinos tras cancelación, inasistencia, logística, remuestreo y reanálisis: a definir.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: '16px' }}>
          <Button variant="primary" type="button">Ir a Presupuestos y obras sociales</Button>
        </div>
      </Card>
    </div>
  );
}