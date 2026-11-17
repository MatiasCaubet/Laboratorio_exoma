import { Card, SectionHeader, Input, Button, Tag, Chip } from '@/components/ui';

export function AltaEstudio() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de estudio</h1>
        <p className="page-subtitle">Patologías sospechadas, genes obligatorios y adicionales, hallazgos secundarios.</p>
      </div>

      <Card>
        <SectionHeader title="Paciente" tag={<Tag variant="bd">1 · BD: paciente</Tag>} />
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Paciente" defaultValue="[Apellido, Nombre] · DNI [DNI]" readOnly />
          <Input label="Médico tratante" defaultValue="Dr/a. [Nombre Apellido]" readOnly />
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="bd">2 · BD: patología sospechada del paciente</Tag> Se autocompleta desde la alta del paciente.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Patologías incluidas" tag={<Tag variant="api">3 · API Bioinformática: genes por patología</Tag>} />
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
          <Chip removable>
            <Tag variant="bd">Fabry</Tag> · Genes obligatorios: 7
            <button type="button" onClick={() => {}} style={{ background: 'none', border: 'none', cursor: 'pointer', marginLeft: '4px' }}>×</button>
          </Chip>
          <Chip>
            <Tag variant="api">+ Agregar patología</Tag>
          </Chip>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="bd">4 · BD: catálogo patologías/genes</Tag> Genes obligatorios bloqueados mientras la patología esté incluida.
          <Tag variant="pend">P-21</Tag> Retiro de patología y tratamiento de genes que dejan de ser obligatorios.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Genes adicionales (opcionales)" tag={<Tag variant="src">5 · FUENTE: médico</Tag>} />
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
          <Chip removable>
            <Tag variant="src">GEN_ADIC_1</Tag>
            <button type="button" onClick={() => {}} style={{ background: 'none', border: 'none', cursor: 'pointer', marginLeft: '4px' }}>×</button>
          </Chip>
          <Chip>
            <Tag variant="api">+ Agregar gen</Tag>
          </Chip>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>El médico puede agregar genes adicionales; no puede quitar los obligatorios.</p>
      </Card>

      <Card>
        <SectionHeader title="Hallazgos secundarios" tag={<Tag variant="api">6 · API Bioinformática: hallazgos secundarios (ACMG SF)</Tag>} />
        <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '14px' }}>
          <input type="checkbox" defaultChecked /> Solicitar conjunto completo de hallazgos secundarios
        </label>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
          Solicitud global del conjunto completo, distinta de resultados encontrados.
          <Tag variant="pend">P-04</Tag> Costo pendiente.
          <Tag variant="pend">P-22</Tag> Versión del catálogo pendiente.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Diagnóstico presuntivo" tag={<Tag variant="api">7 · API EXTERNA: patologías a partir de síntomas</Tag>} />
        <div style={{ background: '#F6F9FE', border: '1px solid #8FAAE0', borderRadius: '6px', padding: '14px' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', marginBottom: '8px' }}>
            <Chip style={{ background: '#EAF0FB', color: '#1B2A4A' }}>
              <Tag variant="api">autocompletada</Tag> [Patología sospechada] · autocompletada
            </Chip>
          </div>
          <p style={{ fontSize: '13px', color: '#4A5563' }}>
            El sistema consulta la API con los síntomas del paciente y autocompleta la patología sospechada.
            <Tag variant="pend">P-19</Tag> Identidad y contrato de la API; respuesta sin coincidencias o con varias, y confirmación o descarte por el médico.
            <Tag variant="pend">P-28</Tag> Estrategia CDSS pendiente.
          </p>
        </div>
        <fieldset style={{ border: 0, padding: 0, margin: '12px 0 0' }}>
          <legend className="lbl">Tipo de sospecha</legend>
          <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '14px', marginBottom: '8px' }}>
            <input type="checkbox" defaultChecked /> Sospecha clínica
          </label>
          <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '14px' }}>
            <input type="checkbox" /> Sospecha familiar (antecedentes)
            <Tag variant="pend">P-29</Tag> Umbral tutor pendiente.
          </label>
        </fieldset>
      </Card>

      <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
        <Button variant="primary" type="button">Guardar estudio</Button>
        <Tag variant="bd">8 · BD: alta de estudio</Tag>
      </div>
    </div>
  );
}