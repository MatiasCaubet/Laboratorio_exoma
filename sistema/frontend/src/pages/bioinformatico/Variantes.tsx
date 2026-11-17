import { Card, SectionHeader, Tag, Button, Table, Label } from '@/components/ui';

export function Variantes() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Registro de variantes e informe · [EST-0006]</h1>
        <p className="page-subtitle">Pompe · Tomado por [Nombre Bioinformático] · [dd/mm/aaaa]</p>
      </div>

      <Card>
        <SectionHeader title="Datos del estudio" tag={<Tag variant="bd">1 · BD: estudio</Tag>} />
        <div className="grid-3" style={{ marginBottom: '16px', fontSize: '14px' }}>
          <div><Label>Paciente</Label> [Apellido, Nombre] · DNI [DNI]</div>
          <div><Label>Médico tratante</Label> Dr/a. [Nombre Apellido]</div>
          <div><Label>Patologías incluidas</Label> Pompe</div>
          <div><Label>Genes obligatorios</Label> 4</div>
          <div><Label>Hallazgos secundarios solicitados</Label> No</div>
          <div><Label>Datos crudos</Label> [dd/mm] · ACTG</div>
        </div>
      </Card>

      <Card>
        <SectionHeader title="Variantes registradas" tag={<Tag variant="bd">2 · BD: variantes</Tag>} />
        <div style={{ overflowX: 'auto', border: '1px solid var(--color-divider)', borderRadius: '6px', marginBottom: '16px' }}>
          <Table
            columns={[
              { key: 'gen', header: 'Gen' },
              { key: 'variante', header: 'Variante (HGVS)' },
              { key: 'clasificacion', header: 'Clasificación' },
              { key: 'enInforme', header: 'En informe' },
              {
                key: 'actions',
                header: 'Acciones',
                render: () => (
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <Button size="sm" variant="secondary">Editar</Button>
                    <Button size="sm" variant="secondary" style={{ color: '#8F3E07', borderColor: '#E3A877' }}>Eliminar</Button>
                  </div>
                ),
              },
            ]}
            data={[
              { gen: 'GAA', variante: 'c.525delT', clasificacion: 'Patogénica', enInforme: 'Sí' },
              { gen: 'GAA', variante: 'c.-32-13T>G', clasificacion: 'Probablemente patogénica', enInforme: 'Sí' },
            ]}
            keyExtractor={(item) => item.gen + item.variante}
          />
        </div>
        <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
          <Button variant="primary" type="button">Agregar variante</Button>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="api">3 · API ← Bioinformática: variantes por gen (ClinVar)</Tag>
          <Tag variant="pend">P-08</Tag> Clasificación de variantes (benignas/inocuas) pendiente.
          <Tag variant="pend">P-31</Tag> Uso Apigen (confirmaDiagnostico, hallazgosSecundarios) no confirmado en prototipo.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Generar informe" tag={<Tag variant="src">4 · FUENTE: bioinformático</Tag>} />
        <div className="form-group" style={{ marginBottom: '16px' }}>
          <Label>Resultado del informe</Label>
          <textarea className="in" rows={4} placeholder="[Resultado del informe: patogénico, probablemente patogénico, VUS, etc.]" />
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <Button variant="primary" type="button">Emitir informe y avisar</Button>
          <Tag variant="out">5 · SALIDA: PDF de informe + aviso a médico y paciente</Tag>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
          El informe incluye resultado y variantes según correspondan. Se avisa al médico y al paciente.
        </p>
      </Card>

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura del estudio, genes y datos crudos.</span>
        <span><Tag variant="bd">2</Tag> Lectura/escritura de variantes registradas.</span>
        <span><Tag variant="api">3</Tag> API Bioinformática: genes por patología, variantes (ClinVar).</span>
        <span><Tag variant="out">4</Tag> SALIDA: PDF de informe individual.</span>
        <span><Tag variant="out">5</Tag> SALIDA: Aviso a médico y paciente.</span>
        <span><Tag variant="pend">P-05 · P-08 · P-31</Tag> Reanálisis, clasificación variantes, uso Apigen pendientes.</span>
      </div>
    </div>
  );
}