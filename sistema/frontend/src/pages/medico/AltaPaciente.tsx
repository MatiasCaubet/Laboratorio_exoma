import { useCallback, useState } from 'react';
import { Alert, Card, SectionHeader, Input, Button, Tag, Chip, Label } from '@/components/ui';
import { useDictado } from '@/hooks/useDictado';

export function AltaPaciente() {
  // Dictado por voz del resumen (t-3-12-4, Deseable): agrega al texto actual, que sigue editable.
  const [resumen, setResumen] = useState('');
  const agregarDictado = useCallback(
    (fragmento: string) => setResumen((actual) => (actual.trim() ? `${actual.trimEnd()} ${fragmento}` : fragmento)),
    [],
  );
  const dictado = useDictado(agregarDictado);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de paciente</h1>
        <p className="page-subtitle">Solo el médico tratante puede dar de alta pacientes y estudios.</p>
      </div>

      <Card>
        <SectionHeader title="Datos personales" tag={<Tag variant="src">1 · FUENTE: médico</Tag>} />
        <div className="grid-2">
          <Input label="DNI" placeholder="DNI" defaultValue="[DNI]" />
          <Input label="Nombre" placeholder="Nombre" defaultValue="[Nombre]" />
          <Input label="Apellido" placeholder="Apellido" defaultValue="[Apellido]" />
          <Input label="Fecha de nacimiento" type="date" placeholder="dd/mm/aaaa" />
          <Input label="Teléfono" placeholder="Teléfono" defaultValue="[Teléfono]" />
          <Input label="Email" type="email" placeholder="email" defaultValue="[email]" />
        </div>
        <div className="grid-2" style={{ marginTop: '12px', paddingTop: '12px', borderTop: '1px solid var(--color-divider)' }}>
          <Input label="Padre, madre o tutor (menor de 18 años)" placeholder="Apellido, Nombre del tutor" />
          <Input label="Email del tutor" type="email" placeholder="email del tutor" />
        </div>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
          <Tag variant="bd">2 · BD: busca paciente por DNI</Tag> Si el DNI ya existe se muestran sus datos para no duplicar el alta.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Datos clínicos" tag={<Tag variant="src">1 · FUENTE: médico</Tag>} />
        <div className="form-group">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <Label htmlFor="resumen-historia" style={{ margin: 0 }}>Resumen de historia clínica</Label>
            {dictado.soportado && (
              <Button size="sm" type="button" aria-pressed={dictado.dictando}
                onClick={dictado.dictando ? dictado.detener : dictado.iniciar}>
                {dictado.dictando ? 'Detener dictado' : 'Dictar'}
              </Button>
            )}
          </div>
          <textarea id="resumen-historia" className="in" rows={3} placeholder="[Resumen clínico]"
            value={resumen} onChange={(e) => setResumen(e.target.value)} />
          {dictado.soportado && (
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginTop: '6px' }} aria-live="polite">
              {dictado.dictando ? 'Escuchando… ' : ''}El dictado usa el reconocimiento de voz del navegador: el audio
              lo procesa el proveedor del navegador. Revisá el texto antes de guardar.{' '}
              <Tag variant="pend">P-42</Tag> Si es aceptable para datos de salud: a definir.
            </p>
          )}
          {dictado.error && <Alert variant="warn">{dictado.error}</Alert>}
        </div>
        <div className="form-group">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <Label style={{ margin: 0 }}>Síntomas</Label>
            <Tag variant="api">3 · API SNOMED: terminología de síntomas</Tag>
          </div>
          <Input placeholder="Buscar síntoma…" />
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '8px' }}>
            <Chip><Tag variant="bd">cardinal</Tag> [Síntoma cardinal] · cardinal</Chip>
            <Chip><Tag variant="bd" style={{ background: 'var(--color-divider)', color: 'var(--color-text-muted)' }}>secundario</Tag> [Síntoma] · secundario</Chip>
            <Chip><Tag variant="bd" style={{ background: 'var(--color-divider)', color: 'var(--color-text-muted)' }}>secundario</Tag> [Síntoma] · secundario</Chip>
          </div>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
            <Tag variant="bd">4 · BD: catálogo cardinal / secundario</Tag> Validación: un síntoma cardinal o al menos dos secundarios.
            <Tag variant="pend">P-01</Tag> Caso asintomático con sospecha familiar sin resolver.
          </p>
        </div>
        <div style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', borderRadius: '6px', padding: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <Label style={{ margin: 0 }}>Diagnóstico presuntivo · Patología sospechada</Label>
            <Tag variant="api">5 · API EXTERNA: patologías a partir de síntomas</Tag>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', marginBottom: '8px' }}>
            <Chip style={{ background: 'var(--color-info-bg)', color: 'var(--color-text)' }}>
              <Tag variant="api">autocompletada</Tag> [Patología sospechada] · autocompletada
            </Chip>
          </div>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginBottom: '8px' }}>
            El sistema consulta la API con los síntomas ingresados y autocompleta la patología sospechada; el médico no la escribe. Es presuntiva: no es un diagnóstico definitivo.
          </p>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            <Tag variant="pend">P-19</Tag> Identidad y contrato de la API; respuesta sin coincidencias o con varias, y confirmación o descarte por el médico: a definir.
          </p>
        </div>
        <fieldset style={{ border: 0, padding: 0, margin: '12px 0 0' }}>
          <legend className="lbl">Tipo de sospecha</legend>
          <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)', marginBottom: '8px' }}>
            <input type="checkbox" defaultChecked /> Sospecha clínica
          </label>
          <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)' }}>
            <input type="checkbox" /> Sospecha familiar (antecedentes)
          </label>
        </fieldset>
      </Card>

      <Card>
        <SectionHeader title="Información familiar (opcional)" tag={<Tag variant="src">1 · FUENTE: médico</Tag>} />
        <div style={{ overflowX: 'auto' }}>
          <table>
            <thead>
              <tr>
                <th>Parentesco</th>
                <th>Nombre</th>
                <th>Síntomas</th>
                <th>Diagnóstico conocido</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>[Parentesco]</td>
                <td>[Nombre]</td>
                <td>[Síntomas]</td>
                <td>[Diagnóstico]</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: '12px' }}>
          <Button type="button">Agregar pariente</Button>
          <Tag variant="bd">6 · BD: información familiar</Tag>
        </div>
      </Card>

      <Card>
        <SectionHeader title="Familiograma" tag={<Tag variant="api">7 · API EXTERNA: Módulo de familiograma</Tag>} />
        <div style={{ background: 'var(--color-warn-bg)', border: '1px solid var(--color-warn-border)', borderRadius: '6px', padding: '10px 12px', marginBottom: '8px', display: 'flex', gap: '10px', alignItems: 'center' }}>
          <strong>Desactualizado:</strong> la información familiar cambió después de generar este PDF. No se presenta como actual hasta obtener uno nuevo del módulo.
        </div>
        <div style={{ height: '140px', border: '1px dashed var(--color-info-border)', borderRadius: '6px', background: 'var(--color-info-bg)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 'var(--text-sm)', color: 'var(--color-info-text)', textAlign: 'center', padding: '12px' }}>
          [Familiograma PDF generado por el módulo a partir de la información familiar]
        </div>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
          <Tag variant="pend">P-20</Tag> Momento de la nueva consulta al módulo (al guardar o al visualizar): a definir.
        </p>
      </Card>

      <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
        <Button variant="primary" type="button">Guardar paciente</Button>
        <Button type="button">Guardar y crear estudio</Button>
        <Tag variant="bd">8 · BD: alta de paciente</Tag>
      </div>
    </div>
  );
}