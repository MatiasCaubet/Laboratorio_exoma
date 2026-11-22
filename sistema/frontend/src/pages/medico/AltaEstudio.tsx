import { useState } from 'react';
import { Card, SectionHeader, Input, Button, Tag, Chip } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import type { AltaEstudioPayload } from '@/types';

export function AltaEstudio() {
  const [paciente, setPaciente] = useState<string>('');
  const [dni, setDni] = useState<string>('');
  const [patologias, setPatologias] = useState<number[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<number[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [buscarSintoma, setBuscarSintoma] = useState<string>('');
  const [sintomasSugeridos, setSintomasSugeridos] = useState<Array<{ sctid: string; termino_preferido: string }>>([]);
  const {
    darAltaEstudio,
    listarSintomas,
    loading,
    error,
    clearError,
  } = useEstudios();
  const [guardando, setGuardando] = useState(false);
  const [mensajeExito, setMensajeExito] = useState<string | null>(null);

  const buscarSintomasSNOMED = async () => {
    if (buscarSintoma.length < 3) {
      setSintomasSugeridos([]);
      return;
    }
    const resultado = await listarSintomas(buscarSintoma, 5);
    if (resultado) {
      setSintomasSugeridos(
        resultado.resultados.map((r) => ({ sctid: r.sctid, termino_preferido: r.termino_preferido }))
      );
    }
  };

  const agregarPatologia = (id: number) => {
    if (!patologias.includes(id)) {
      setPatologias([...patologias, id]);
    }
  };

  const quitarPatologia = (id: number) => {
    setPatologias(patologias.filter((p) => p !== id));
  };

  const agregarGenAdicional = (id: number) => {
    if (!genesAdicionales.includes(id)) {
      setGenesAdicionales([...genesAdicionales, id]);
    }
  };

  const quitarGenAdicional = (id: number) => {
    setGenesAdicionales(genesAdicionales.filter((g) => g !== id));
  };

  const manejarGuardar = async (e: React.FormEvent) => {
    e.preventDefault();
    setGuardando(true);
    setMensajeExito(null);
    clearError();
    try {
      const payload: AltaEstudioPayload = {
        id_paciente: parseInt(paciente, 10) || 0,
        patologias,
        genes_adicionales: genesAdicionales,
        solicita_hallazgos_secundarios: solicitaHallazgos,
      };
      const resultado = await darAltaEstudio(payload);
      if (resultado) {
        setMensajeExito(`Estudio ${resultado.id_estudio} creado en estado ${resultado.estado}`);
      }
    } catch {
      // El hook ya maneja el error
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de estudio</h1>
        <p className="page-subtitle">Patologías sospechadas, genes obligatorios y adicionales, hallazgos secundarios.</p>
      </div>

      {mensajeExito && (
        <div style={{ background: '#F2F8F7', border: '1px solid #0F5F63', borderRadius: '6px', padding: '12px', color: '#0F5F63', marginBottom: '16px' }}>
          {mensajeExito}
        </div>
      )}

      {error && <div style={{ color: '#8F3E07', marginBottom: '16px' }}>{error}</div>}

      <Card>
        <SectionHeader title="Paciente" tag={<Tag variant="bd">1 · BD: paciente</Tag>} />
        <div className="grid-2" style={{ marginBottom: '12px' }}>
          <Input label="Paciente" value={paciente} onChange={(e) => setPaciente(e.target.value)} />
          <Input label="DNI" value={dni} onChange={(e) => setDni(e.target.value)} />
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="bd">2 · BD: patología sospechada del paciente</Tag> Se autocompleta desde la alta del paciente.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Patologías incluidas" tag={<Tag variant="api">3 · API Bioinformática: genes por patología</Tag>} />
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
          {patologias.map((id) => (
            <Chip key={id} removable onRemove={() => quitarPatologia(id)}>
              Patología {id}
              <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '10px' }}>Obligatorio</Tag>
            </Chip>
          ))}
          <Chip>
            <input
              type="number"
              placeholder="ID patología"
              onChange={(e) => {
                const id = parseInt(e.target.value, 10);
                if (!isNaN(id) && !patologias.includes(id)) {
                  agregarPatologia(id);
                  e.target.value = '';
                }
              }}
              style={{ padding: '4px 8px', fontSize: '13px', border: '1px solid #B9C1BF', borderRadius: '4px' }}
            />
            <button type="button" onClick={() => {}}>+</button>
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
          {genesAdicionales.map((id) => (
            <Chip key={id} removable onRemove={() => quitarGenAdicional(id)}>
              Gen {id}
            </Chip>
          ))}
          <input
            type="number"
            placeholder="ID gen adicional"
            onChange={(e) => {
              const id = parseInt(e.target.value, 10);
              if (!isNaN(id) && !genesAdicionales.includes(id)) {
                agregarGenAdicional(id);
                e.target.value = '';
              }
            }}
            style={{ padding: '6px 10px', fontSize: '13px', border: '1px solid #B9C1BF', borderRadius: '6px', minHeight: '44px' }}
          />
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>El médico puede agregar genes adicionales; no puede quitar los obligatorios.</p>
      </Card>

      <Card>
        <SectionHeader title="Hallazgos secundarios" tag={<Tag variant="api">6 · API Bioinformática: hallazgos secundarios (ACMG SF)</Tag>} />
        <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '14px' }}>
          <input
            type="checkbox"
            checked={solicitaHallazgos}
            onChange={(e) => setSolicitaHallazgos(e.target.checked)}
          />
          Solicitar conjunto completo de hallazgos secundarios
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
            <input
              type="text"
              placeholder="Buscar síntoma (mín. 3 caracteres)"
              value={buscarSintoma}
              onChange={(e) => setBuscarSintoma(e.target.value)}
              onBlur={buscarSintomasSNOMED}
              style={{ padding: '6px 10px', fontSize: '13px', border: '1px solid #B9C1BF', borderRadius: '4px', minHeight: '40px' }}
            />
            {sintomasSugeridos.map((s) => (
              <Chip key={s.sctid} style={{ background: '#EAF0FB', color: '#1B2A4A' }}>
                {s.termino_preferido}
              </Chip>
            ))}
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

      <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: '16px' }}>
        <Button variant="primary" type="button" onClick={manejarGuardar} disabled={guardando || !patologias.length}>
          {guardando ? 'Guardando…' : 'Crear estudio'}
        </Button>
        <Tag variant="bd">8 · BD: alta de estudio</Tag>
      </div>
    </div>
  );
}
