import { Card, SectionHeader, Table, Tag, StatePill, Button, Label } from '@/components/ui';

const mockHistorial = [
  { id: 'EST-0001', patologias: 'Fabry', estado: 'Informado', fechaInforme: '15/03/2024', medico: 'Dr. Pérez' },
  { id: 'EST-0002', patologias: 'Pompe', estado: 'En análisis', fechaInforme: '—', medico: 'Dr. Pérez' },
];

export function Historial() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Historial e informe</h1>
        <p className="page-subtitle">Estudios del paciente [Apellido, Nombre] · DNI [DNI].</p>
      </div>

      <Card>
        <SectionHeader title="Mis estudios" tag={<Tag variant="bd">1 · BD: estudios del paciente</Tag>} />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'patologias', header: 'Patologías' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item) => (
                <StatePill variant={item.estado === 'Informado' ? 'success' : 'default'}>
                  {item.estado}
                </StatePill>
              ),
            },
            { key: 'fechaInforme', header: 'Fecha informe' },
            { key: 'medico', header: 'Médico tratante' },
            {
              key: 'actions',
              header: 'Acciones',
              render: (item) =>
                item.estado === 'Informado' ? (
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <Button size="sm" variant="primary">Ver informe</Button>
                    <Button size="sm" variant="secondary">Descargar PDF</Button>
                  </div>
                ) : (
                  <Tag variant="bd">En proceso</Tag>
                ),
            },
          ]}
          data={mockHistorial}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay estudios registrados"
        />
      </Card>

      <Card>
        <SectionHeader title="Detalle del informe [EST-0001]" tag={<Tag variant="bd">2 · BD: informe, variantes, historial</Tag>} />
        <div className="grid-2" style={{ marginBottom: '16px', fontSize: '14px' }}>
          <div><Label>Resultado</Label> [Resultado del informe]</div>
          <div><Label>Médico tratante</Label> Dr/a. [Nombre Apellido]</div>
          <div><Label>Aviso enviado</Label> Médico y paciente · [dd/mm/aaaa hh:mm]</div>
        </div>
        <div style={{ overflowX: 'auto', border: '1px solid var(--color-divider)', borderRadius: '6px', marginBottom: '16px' }}>
          <table>
            <thead>
              <tr>
                <th>Gen</th>
                <th>Variante</th>
                <th>Clasificación</th>
                <th>En informe</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>[GEN 1]</td>
                <td style={{ fontFamily: 'monospace' }}>{'[c.XXXX>X]'}</td>
                <td>[Clasificación]</td>
                <td>Sí</td>
              </tr>
              <tr>
                <td>[GEN 2]</td>
                <td style={{ fontFamily: 'monospace' }}>{'[c.XXXX>X]'}</td>
                <td>[Clasificación]</td>
                <td>No</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <Button variant="primary" type="button">Descargar informe (PDF)</Button>
          <Tag variant="out">3 · SALIDA: PDF</Tag>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '12px' }}>
          <Tag variant="pend">P-05</Tag> Reanálisis: reutiliza datos crudos sin nueva extracción.
          <Tag variant="pend">A definir</Tag> Corrección de un informe ya emitido.
        </p>
      </Card>
    </div>
  );
}