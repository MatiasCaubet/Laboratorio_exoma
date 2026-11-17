import { Card, SectionHeader, Tag, StatePill, Button, Table } from '@/components/ui';

const mockMuestras = [
  { id: 'MUE-0021', estudio: 'EST-0002', centro: 'Centro A', volumen: 3.0, estado: 'Recibida', transportista: 'Transp. 1', fecha: '10/03/2024' },
  { id: 'MUE-0022', estudio: 'EST-0013', centro: 'Centro B', volumen: 2.4, estado: 'Recibida', transportista: 'Transp. 2', fecha: '11/03/2024' },
  { id: 'MUE-0023', estudio: 'EST-0008', centro: 'Centro C', volumen: 2.5, estado: 'Recibida', transportista: 'Transp. 1', fecha: '12/03/2024', pompe: true },
];

const mockSampleSets = [
  { id: 'SS-0031', estado: 'Completo', muestras: 10, sellado: true, fecha: '15/03/2024' },
  { id: 'SS-0032', estado: 'Incompleto', muestras: 7, sellado: false, fecha: '—' },
];

export function Muestras() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Muestras y sample sets</h1>
        <p className="page-subtitle">Muestras recibidas y sample sets generados automáticamente al registrar la llegada. D-18</p>
      </div>

      <Card>
        <SectionHeader
          title="Muestras recibidas en laboratorio central"
          tag={<Tag variant="bd">1 · BD: muestras estado Recibida</Tag>}
        />
        <Table
          columns={[
            { key: 'id', header: 'Muestra' },
            { key: 'estudio', header: 'Estudio' },
            { key: 'centro', header: 'Centro' },
            {
              key: 'volumen',
              header: 'Volumen (ml)',
              render: (item) => (
                <>
                  {item.volumen}
                  {item.pompe && <Tag variant="urgent" style={{ marginLeft: '8px', fontSize: '10px' }}>Pompe urgente</Tag>}
                </>
              ),
            },
            {
              key: 'estado',
              header: 'Estado',
              render: (item) => <StatePill variant={item.estado === 'Recibida' ? 'success' : 'default'}>{item.estado}</StatePill>,
            },
            { key: 'transportista', header: 'Transportista' },
            { key: 'fecha', header: 'Fecha llegada' },
          ]}
          data={mockMuestras}
          keyExtractor={(item) => item.id}
        />
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
          <Tag variant="bd">2 · BD: muestra → Recibida en laboratorio central</Tag>
          <Tag variant="out">3 · SALIDA: armado automático de sample sets</Tag>
          <Tag variant="pend">P-16</Tag> Origen/formato aviso bot.
          <Tag variant="pend">P-17</Tag> Quién comunica muestra inutilizable.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Sample sets generados automáticamente" tag={<Tag variant="bd">4 · BD: sample sets</Tag>} />
        <Table
          columns={[
            { key: 'id', header: 'Sample set' },
            {
              key: 'estado',
              header: 'Estado cantidad',
              render: (item) =>
                item.estado === 'Completo' ? (
                  <StatePill variant="success">Completo (10)</StatePill>
                ) : (
                  <StatePill variant="default">Incompleto ({item.muestras})</StatePill>
                ),
            },
            { key: 'muestras', header: 'Muestras' },
            {
              key: 'sellado',
              header: 'Sellado',
              render: (item) =>
                item.sellado ? (
                  <StatePill variant="success">Sellado</StatePill>
                ) : (
                  <StatePill variant="muted">No sellado</StatePill>
                ),
            },
            { key: 'fecha', header: 'Fecha sellado' },
            {
              key: 'actions',
              header: 'Acciones',
              render: (item) =>
                item.sellado ? (
                  <Tag variant="bd">Sellado - no editable</Tag>
                ) : (
                  <Button size="sm" variant="secondary">Ver detalle</Button>
                ),
            },
          ]}
          data={mockSampleSets}
          keyExtractor={(item) => item.id}
        />
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
          Armado/completado automático al registrar llegada, mezclando transportistas, conservando origen.
          <Tag variant="pend">P-24</Tag> Orden/elección entre incompletos.
          <Tag variant="pend">P-18</Tag> Actor/sellado lote.
          Pompe urgente (menor 4 meses) sale tal como esté.
        </p>
      </Card>
    </div>
  );
}