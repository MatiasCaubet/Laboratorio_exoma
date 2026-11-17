import { Card, SectionHeader, Tag, Button, Input, Table } from '@/components/ui';

const mockTurnos = [
  { id: 'TUR-001', centro: 'Centro A - La Plata', fecha: '20/03/2024', hora: '09:00', estado: 'Confirmado' },
  { id: 'TUR-002', centro: 'Centro B - Ensenada', fecha: '22/03/2024', hora: '10:30', estado: 'Pendiente' },
];

export function Turno() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Turno de extracción</h1>
        <p className="page-subtitle">Estudio [EST-0001] · Habilitado para turno. Centros tercerizados, bloques de 15 min, lun-vie 9-18.</p>
      </div>

      <Card>
        <SectionHeader title="Turno actual" tag={<Tag variant="bd">1 · BD: turnos del estudio</Tag>} />
        {mockTurnos.length > 0 ? (
          <Table
            columns={[
              { key: 'id', header: 'Turno' },
              { key: 'centro', header: 'Centro de extracción' },
              { key: 'fecha', header: 'Fecha' },
              { key: 'hora', header: 'Hora' },
              {
                key: 'estado',
                header: 'Estado',
                render: (item) => <Tag variant={item.estado === 'Confirmado' ? 'bd' : 'pend'}>{item.estado}</Tag>,
              },
              {
                key: 'actions',
                header: 'Acciones',
                render: (item) =>
                  item.estado === 'Confirmado' ? (
                    <Button size="sm" variant="secondary">Cancelar</Button>
                  ) : (
                    <Button size="sm" variant="primary">Confirmar</Button>
                  ),
              },
            ]}
            data={mockTurnos}
            keyExtractor={(item) => item.id}
          />
        ) : (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
            <p style={{ marginBottom: '16px' }}>No tiene turnos agendados.</p>
            <Button variant="primary" type="button">Sacar turno</Button>
          </div>
        )}
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '12px' }}>
          <Tag variant="bd">2 · BD: centros y disponibilidad</Tag> Bloques de 15 min, lun-vie 9-18, sin feriados.
          <Tag variant="pend">P-10</Tag> Detalles de inasistencias (contador, importe, obra social).
        </p>
      </Card>

      <Card>
        <SectionHeader title="Sacar nuevo turno" tag={<Tag variant="src">3 · FUENTE: paciente</Tag>} />
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Centro de extracción" placeholder="Seleccionar centro" />
          <Input label="Fecha" type="date" />
        </div>
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Hora" placeholder="Seleccionar horario (bloques 15 min)" />
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '12px' }}>
          Cancelación sin penalidad; no cuenta como inasistencia. <Tag variant="pend">P-13</Tag> Estado entre habilitación y turno pendiente.
        </p>
        <Button variant="primary" type="button" disabled>Confirmar turno (requiere habilitación económica)</Button>
      </Card>

      <Card>
        <SectionHeader title="Consentimiento" tag={<Tag variant="bd">4 · BD: consentimiento</Tag>} />
        <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '12px' }}>
          El consentimiento se firma en papel en el centro de extracción. No se almacena en el sistema core.
          <Tag variant="pend">P-16</Tag> Origen/formato del aviso automático pendiente.
        </p>
        <Button variant="secondary" type="button">Descargar orden de extracción (PDF)</Button>
      </Card>
    </div>
  );
}