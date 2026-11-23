import { Card, SectionHeader, Tag, StatePill, Button, Input, Label } from '@/components/ui';

const mockPatologias = [
  { nombre: 'Fabry', sintomas: 12 },
  { nombre: 'Pompe', sintomas: 8 },
  { nombre: 'Mucopolisacaridosis I', sintomas: 10 },
  { nombre: 'Gaucher', sintomas: 9 },
  { nombre: 'ASMD', sintomas: 7 },
];

const mockSintomas = [
  { codigo: '123456', nombre: 'Angioqueratoma', tipo: 'Cardinal' },
  { codigo: '234567', nombre: 'Acroparestesias', tipo: 'Secundario' },
  { codigo: '345678', nombre: 'Hipoacusia', tipo: 'Secundario' },
];

export function Catalogo() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Patologías y síntomas</h1>
        <p className="page-subtitle">Catálogo de síntomas cardinales y secundarios que El sistema usa para validar el alta del paciente. La patología sospechada la informa otra API (P-19), no este catálogo.</p>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '20px', alignItems: 'flex-start' }}>
        <Card style={{ flex: '1 1 260px' }}>
          <SectionHeader title="Patologías" tag={<Tag variant="bd">1 · BD: patologías</Tag>} />
          {mockPatologias.map((p) => (
            <a
              key={p.nombre}
              href="#"
              className="pat"
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '8px',
                padding: '12px',
                borderRadius: '6px',
                border: '1px solid var(--color-border)',
                fontSize: '14px',
                textDecoration: 'none',
                color: '#1B2430',
                minHeight: '44px',
                boxSizing: 'border-box',
              }}
            >
              <span style={{ fontWeight: 600 }}>{p.nombre}</span>
              <span style={{ fontSize: '12px', color: '#4A5563' }}>{p.sintomas} síntomas</span>
            </a>
          ))}
        </Card>

        <Card style={{ flex: '3 1 420px', minWidth: 0 }}>
          <SectionHeader title="Síntomas asociados a Fabry" tag={<Tag variant="bd">2 · BD: síntomas SNOMED por patología</Tag>} />
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left', fontWeight: 600, color: '#4A5563', padding: '10px', borderBottom: '1px solid #D9DEDC', background: '#F7F9F8' }}>Código SNOMED</th>
                  <th style={{ textAlign: 'left', fontWeight: 600, color: '#4A5563', padding: '10px', borderBottom: '1px solid #D9DEDC', background: '#F7F9F8' }}>Síntoma</th>
                  <th style={{ textAlign: 'left', fontWeight: 600, color: '#4A5563', padding: '10px', borderBottom: '1px solid #D9DEDC', background: '#F7F9F8' }}>Tipo</th>
                  <th style={{ textAlign: 'left', fontWeight: 600, color: '#4A5563', padding: '10px', borderBottom: '1px solid #D9DEDC', background: '#F7F9F8' }}>Acción</th>
                </tr>
              </thead>
              <tbody>
                {mockSintomas.map((item) => (
                  <tr key={item.codigo} style={{ borderBottom: '1px solid #ECEFEE' }}>
                    <td style={{ padding: '10px', fontFamily: 'IBM Plex Mono' }}>{item.codigo}</td>
                    <td style={{ padding: '10px' }}>{item.nombre}</td>
                    <td style={{ padding: '10px' }}>
                      {item.tipo === 'Cardinal' ? (
                        <StatePill variant="default">{item.tipo}</StatePill>
                      ) : (
                        <StatePill variant="muted">{item.tipo}</StatePill>
                      )}
                    </td>
                    <td style={{ padding: '10px' }}>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <a href="#" style={{ color: '#0F5F63', fontSize: '13px' }}>Editar</a>
                        <span style={{ color: '#4A5563' }}>{' · '}</span>
                        <a href="#" style={{ color: '#8F3E07', fontSize: '13px' }}>Quitar</a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '12px', alignItems: 'end', paddingTop: '6px', borderTop: '1px solid var(--color-divider)' }}>
            <div>
              <Label>Código SNOMED</Label>
              <Input label="Código SNOMED" placeholder="[código]" />
            </div>
            <div>
              <Label>Síntoma</Label>
              <Input label="Síntoma" placeholder="[Descripción]" />
            </div>
            <div>
              <Label>Tipo</Label>
              <select className="in">
                <option>Cardinal</option>
                <option>Secundario</option>
              </select>
            </div>
            <Button variant="primary" type="button">Agregar síntoma</Button>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', marginTop: '12px' }}>
            <Tag variant="src">3 · FUENTE: gerente médico</Tag>
            <Tag variant="bd">4 · BD: guarda síntoma</Tag>
            <Tag variant="out">5 · SALIDA: catálogo para el médico</Tag>
          </div>
        </Card>
      </div>

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura de las cinco patologías del alcance.</span>
        <span><Tag variant="bd">2</Tag> Lectura de los síntomas SNOMED de la patología elegida, con tipo cardinal o secundario. Códigos y denominaciones desde la API SNOMED del equipo (D-09), contrato a definir.</span>
        <span><Tag variant="src">3</Tag> El gerente médico carga o edita los síntomas.</span>
        <span><Tag variant="bd">4</Tag> Escritura del catálogo actualizado.</span>
        <span><Tag variant="out">5</Tag> El catálogo se usa en el alta de paciente para validar un síntoma cardinal o dos secundarios. No es la fuente de la patología sospechada.</span>
        <span><Tag variant="pend">P-01 · P-09</Tag> Regla para asintomáticos y quién da de alta a los gerentes médicos: pendientes.</span>
        <span><Tag variant="pend">P-28</Tag> Estrategia CDSS pendiente.</span>
        <span><Tag variant="pend">Endpoint de listado de patologías no implementado en Fase 07 (plan 03 cubre solo /estudios/)</Tag></span>
      </div>
    </div>
  );
}
