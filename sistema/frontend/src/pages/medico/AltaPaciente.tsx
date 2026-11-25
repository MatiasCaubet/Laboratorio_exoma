import { useCallback, useState } from 'react';
import { Alert, Card, SectionHeader, Input, Button, Label } from '@/components/ui';
import { useDictado } from '@/hooks/useDictado';
import { BuscadorSintomas, type SintomaElegido } from '@/components/sintomas/BuscadorSintomas';

export function AltaPaciente() {
  // Dictado por voz del resumen (t-3-12-4, Deseable): agrega al texto actual, que sigue editable.
  const [resumen, setResumen] = useState('');
  const agregarDictado = useCallback(
    (fragmento: string) => setResumen((actual) => (actual.trim() ? `${actual.trimEnd()} ${fragmento}` : fragmento)),
    [],
  );
  const dictado = useDictado(agregarDictado);
  const [sintomas, setSintomas] = useState<SintomaElegido[]>([]);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de paciente</h1>
        <p className="page-subtitle">Solo el médico tratante puede dar de alta pacientes y estudios.</p>
      </div>

      <Card>
        <SectionHeader title="Datos personales" />
        <div className="grid-2">
          <Input label="DNI" placeholder="Sin puntos" />
          <Input label="Nombre" />
          <Input label="Apellido" />
          <Input label="Fecha de nacimiento" type="date" placeholder="dd/mm/aaaa" />
          <Input label="Teléfono" />
          <Input label="Email" type="email" placeholder="nombre@ejemplo.com" />
        </div>
        <div className="grid-2" style={{ marginTop: '12px', paddingTop: '12px', borderTop: '1px solid var(--color-divider)' }}>
          <Input label="Padre, madre o tutor (menor de 18 años)" placeholder="Apellido, Nombre del tutor" />
          <Input label="Email del tutor" type="email" placeholder="email del tutor" />
        </div>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
          Si el DNI ya está registrado, se muestran los datos del paciente para no duplicar el alta.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Datos clínicos" />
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
          <textarea id="resumen-historia" className="in" rows={3} placeholder="Antecedentes y motivo de la consulta"
            value={resumen} onChange={(e) => setResumen(e.target.value)} />
          {dictado.soportado && (
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginTop: '6px' }} aria-live="polite">
              {dictado.dictando ? 'Escuchando… ' : ''}El dictado usa el reconocimiento de voz del navegador: el audio
              lo procesa el proveedor del navegador. Revisá el texto antes de guardar.
            </p>
          )}
          {dictado.error && <Alert variant="warn">{dictado.error}</Alert>}
        </div>
        <div className="form-group">
          <BuscadorSintomas
            seleccionados={sintomas}
            onAgregar={(s) => setSintomas((a) => (a.some((x) => x.sctid === s.sctid) ? a : [...a, s]))}
            onQuitar={(sctid) => setSintomas((a) => a.filter((x) => x.sctid !== sctid))}
          />
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
            Ingresá un síntoma cardinal o al menos dos síntomas secundarios.
          </p>
        </div>
        <div style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', borderRadius: '6px', padding: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <Label style={{ margin: 0 }}>Diagnóstico presuntivo · Patología sospechada</Label>
          </div>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginBottom: '8px' }}>
            El sistema completa la patología sospechada a partir de los síntomas ingresados; no se escribe a mano. Es presuntiva: no es un diagnóstico definitivo.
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
        <SectionHeader title="Información familiar (opcional)" />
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
                <td colSpan={4} className="text-muted">Sin parientes cargados.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: '12px' }}>
          <Button type="button">Agregar pariente</Button>
        </div>
      </Card>

      <Card>
        <SectionHeader title="Familiograma" />
        <div style={{ background: 'var(--color-warn-bg)', border: '1px solid var(--color-warn-border)', borderRadius: '6px', padding: '10px 12px', marginBottom: '8px', display: 'flex', gap: '10px', alignItems: 'center' }}>
          <strong>Desactualizado:</strong> la información familiar cambió después de generar este PDF. No se presenta como actual hasta obtener uno nuevo del módulo.
        </div>
        <div style={{ height: '140px', border: '1px dashed var(--color-info-border)', borderRadius: '6px', background: 'var(--color-info-bg)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 'var(--text-sm)', color: 'var(--color-info-text)', textAlign: 'center', padding: '12px' }}>
          El familiograma se genera a partir de la información familiar.
        </div>
      </Card>

      <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
        <Button variant="primary" type="button">Guardar paciente</Button>
        <Button type="button">Guardar y crear estudio</Button>
      </div>
    </div>
  );
}