import { Card, SectionHeader, Table, Tag, StatePill, Button, Input } from '@/components/ui';

const mockEstudios = [
  { id: 'EST-0001', paciente: 'Fernández, Lucía', patologias: 'Fabry', genes: 7, hallazgos: 'Sí', estado: 'Informado', fecha: '15/03/2024' },
  { id: 'EST-0002', paciente: 'Rojas, Mateo', patologias: 'Pompe', genes: 4, hallazgos: 'No', estado: 'En análisis de un bioinformático', fecha: '20/03/2024' },
  { id: 'EST-0003', paciente: 'García, Sofía', patologias: 'Gaucher', genes: 5, hallazgos: 'Sí', estado: 'Datos crudos recibidos', fecha: '10/03/2024' },
  { id: 'EST-0004', paciente: 'López, Diego', patologias: 'ASMD', genes: 6, hallazgos: 'No', estado: 'Por pagar', fecha: '05/03/2024' },
  { id: 'EST-0005', paciente: 'Martínez, Ana', patologias: 'Mucopolisacaridosis I', genes: 8, hallazgos: 'Sí', estado: 'Turno sacado', fecha: '01/03/2024' },
];

export function MisEstudios() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Estudios de mis pacientes</h1>
        <p className="page-subtitle">Seguimiento de estudios solicitados. D-15: acceso a estudios propios.</p>
      </div>

      <Card>
        <SectionHeader
          title="Filtros"
          actions={
            <div style={{ display: 'flex', gap: '8px' }}>
              <Input placeholder="Buscar por paciente, estudio, patología..." style={{ width: '300px' }} />
              <Input placeholder="Estado" style={{ width: '200px' }} />
            </div>
          }
        />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'patologias', header: 'Patologías' },
            { key: 'genes', header: 'Genes' },
            { key: 'hallazgos', header: 'Hallazgos secundarios' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item) => (
                <StatePill variant={item.estado === 'Informado' ? 'success' : 'default'}>
                  {item.estado}
                </StatePill>
              ),
            },
            {
              key: 'actions',
              header: 'Acciones',
              render: (item) => (
                <div style={{ display: 'flex', gap: '8px' }}>
                  {item.estado === 'Informado' && (
                    <Button size="sm" variant="secondary">Ver informe</Button>
                  )}
                  {item.estado === 'En análisis de un bioinformático' && (
                    <Button size="sm" variant="secondary">Ver progreso</Button>
                  )}
                  <Button size="sm" variant="secondary">Ver detalle</Button>
                </div>
              ),
            },
          ]}
          data={mockEstudios}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay estudios registrados"
        />
      </Card>

      <Card>
        <SectionHeader title="Reanálisis" tag={<Tag variant="pend">P-05</Tag>} />
        <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '12px' }}>
          Reanálisis del exoma sin nueva extracción. Actor que lo solicita, costo e inicio pendientes.
        </p>
        <Button variant="secondary" type="button">Solicitar reanálisis</Button>
      </Card>
    </div>
  );
}