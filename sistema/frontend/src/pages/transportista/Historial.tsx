import { Card, SectionHeader, Table, Tag, StatePill } from '@/components/ui';

const mockHistorial = [
  { fecha: '10/03/2024', recorrido: 'Buenos Aires', paradas: 5, muestras: 12, estado: 'Completado' },
  { fecha: '08/03/2024', recorrido: 'Buenos Aires', paradas: 5, muestras: 10, estado: 'Completado' },
  { fecha: '06/03/2024', recorrido: 'Buenos Aires', paradas: 5, muestras: 11, estado: 'Completado' },
];

export function Historial() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <header style={{ padding: '16px', background: 'var(--color-header)', color: '#FFFFFF', display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontWeight: 600, fontSize: '0.9375rem' }}>Historial de recorridos</span>
          <Tag variant="pend">MAQUETA</Tag>
        </div>
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-light)' }}>Transportista · [Provincia]</span>
      </header>

      <Card>
        <SectionHeader title="Recorridos realizados" tag={<Tag variant="bd">1 · BD: recorridos del transportista</Tag>} />
        <Table
          columns={[
            { key: 'fecha', header: 'Fecha' },
            { key: 'recorrido', header: 'Recorrido' },
            { key: 'paradas', header: 'Paradas' },
            { key: 'muestras', header: 'Muestras' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item) =>
                item.estado === 'Completado' ? (
                  <StatePill variant="success">{item.estado}</StatePill>
                ) : (
                  <StatePill variant="default">{item.estado}</StatePill>
                ),
            },
            {
              key: 'actions',
              header: 'Detalle',
              render: () => <a href="#" style={{ color: 'var(--color-primary)', fontSize: 'var(--text-sm)' }}>Ver detalle</a>,
            },
          ]}
          data={mockHistorial}
          keyExtractor={(item) => item.fecha}
          emptyMessage="No hay recorridos registrados"
        />
      </Card>

      <div style={{ padding: '12px', borderRadius: '8px', background: 'var(--color-card-bg)', border: '1px solid var(--color-border)', fontSize: 'var(--text-xs)', lineHeight: 1.5, color: 'var(--color-text)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura del historial de recorridos del transportista.</span>
        <span><Tag variant="pend">P-11</Tag> Optimización de recorrido (deseable) - API rutas.</span>
        <span><Tag variant="pend">P-26</Tag> Quién arma la orden del día.</span>
      </div>
    </div>
  );
}