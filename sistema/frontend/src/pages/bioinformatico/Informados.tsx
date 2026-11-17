import { Card, SectionHeader, Tag, StatePill, Button, Table, Input, Label } from '@/components/ui';

const mockInformados = [
  { id: 'EST-0007', patologias: 'Gaucher', genes: 5, variantes: 3, tomado: '01/03', informado: '10/03', estado: 'Informado' },
  { id: 'EST-0016', patologias: 'Fabry', genes: 6, variantes: 4, tomado: '05/03', informado: '12/03', estado: 'Informado' },
  { id: 'EST-0017', patologias: 'Pompe', genes: 4, variantes: 2, tomado: '08/03', informado: '14/03', estado: 'Informado' },
];

export function Informados() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Estudios informados</h1>
        <p className="page-subtitle">Estudios que este bioinformático analizó y que ya tienen el informe emitido.</p>
      </div>

      <Card>
        <SectionHeader
          title="Filtros"
          actions={
            <div style={{ display: 'flex', gap: '8px' }}>
              <Input placeholder="Buscar estudio" style={{ width: '240px' }} />
              <Input placeholder="Patología" style={{ width: '180px' }} />
              <Input placeholder="Fecha de informe" style={{ width: '200px' }} />
              <Button variant="secondary" type="button">Filtrar</Button>
            </div>
          }
        />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'patologias', header: 'Patologías' },
            { key: 'genes', header: 'Genes' },
            { key: 'variantes', header: 'Variantes registradas' },
            { key: 'tomado', header: 'Tomado' },
            { key: 'informado', header: 'Informado' },
            {
              key: 'estado',
              header: 'Estado',
              render: () => <StatePill variant="success">Informado</StatePill>,
            },
            {
              key: 'actions',
              header: 'Informe',
              render: () => (
                <div style={{ display: 'flex', gap: '8px' }}>
                  <Button size="sm" variant="primary">Ver PDF</Button>
                  <Button size="sm" variant="secondary">Descargar</Button>
                </div>
              ),
            },
          ]}
          data={mockInformados}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay estudios informados"
        />
      </Card>

      <Card>
        <SectionHeader title="Detalle · [EST-0007]" tag={<Tag variant="bd">1 · BD: informe, variantes e historial</Tag>} />
        <div className="grid-3" style={{ marginBottom: '16px', fontSize: '14px' }}>
          <div><Label>Resultado</Label> [Resultado del informe]</div>
          <div><Label>Médico tratante</Label> Dr/a. [Nombre Apellido]</div>
          <div><Label>Aviso enviado</Label> Médico y paciente · [dd/mm/aaaa hh:mm]</div>
        </div>
        <div style={{ overflowX: 'auto', border: '1px solid var(--color-divider)', borderRadius: '6px', marginBottom: '16px' }}>
          <Table
            columns={[
              { key: 'gen', header: 'Gen' },
              { key: 'variante', header: 'Variante' },
              { key: 'clasificacion', header: 'Clasificación' },
              { key: 'enInforme', header: 'En informe' },
            ]}
            data={[
              { gen: '[GEN 1]', variante: '[c.XXXX>X]', clasificacion: '[Clasificación]', enInforme: 'Sí' },
              { gen: '[GEN 2]', variante: '[c.XXXX>X]', clasificacion: '[Clasificación]', enInforme: 'No' },
            ]}
            keyExtractor={(item) => item.gen}
          />
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <Button variant="primary" type="button">Descargar informe (PDF)</Button>
          <Tag variant="out">2 · SALIDA: PDF</Tag>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '12px' }}>
          <Tag variant="pend">P-05</Tag> Reanálisis: reutiliza los datos crudos sin nueva extracción; actor que lo solicita y precio pendientes.
          <Tag variant="pend">A definir</Tag> Corrección de un informe ya emitido.
        </p>
      </Card>

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura de los estudios asignados a este bioinformático que están en estado Informado.</span>
        <span><Tag variant="bd">2</Tag> Lectura del resultado, las variantes registradas, las fechas de toma e informe y el aviso enviado.</span>
        <span><Tag variant="out">3</Tag> Nueva descarga del informe individual ya emitido.</span>
        <span><Tag variant="pend">P-05 · P-08</Tag> Reanálisis y distinción entre variantes benignas e inocuas: pendientes.</span>
      </div>
    </div>
  );
}