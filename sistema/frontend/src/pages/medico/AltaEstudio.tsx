import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, SectionHeader, Input, Button, Tag, Chip } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import type { AltaEstudioPayload, PatologiaOut } from '@/types';

export function AltaEstudio() {
  const navigate = useNavigate();
  const [paciente, setPaciente] = useState<string>('');
  const [dni, setDni] = useState<string>('');
  const [patologias, setPatologias] = useState<number[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<number[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [buscarSintoma, setBuscarSintoma] = useState<string>('');
  const [sintomasSugeridos, setSintomasSugeridos] = useState<Array<{ sctid: string; termino_preferido: string }>>([]);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [patologiaFiltradas, setPatologiaFiltradas] = useState<PatologiaOut[]>([]);
  const [mostrarPatologias, setMostrarPatologias] = useState(false);
  const [tipoSospechaClinica, setTipoSospechaClinica] = useState(true);
  const [tipoSospechaFamiliar, setTipoSospechaFamiliar] = useState(false);

  const {
    darAltaEstudio,
    listarSintomas,
    listarPatologias,
    error,
    clearError,
  } = useEstudios();

  const [guardando, setGuardando] = useState(false);
  const [mensajeExito, setMensajeExito] = useState<string | null>(null);

  // Cargar catálogo de patologías al montar
  useEffect(() => {
    listarPatologias().then((data) => {
      if (data) {
        setPatologiasDisponibles(data);
        setPatologiaFiltradas(data);
      }
    });
  }, [listarPatologias]);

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

  const filtrarPatologias = (query: string) => {
    const lower = query.toLowerCase();
    setPatologiaFiltradas(
      patologiasDisponibles.filter(
        (p) => p.nombre.toLowerCase().includes(lower) || String(p.id_patologia).includes(lower)
      )
    );
    setMostrarPatologias(true);
  };

  const agregarPatologia = (id: number) => {
    if (!patologias.includes(id)) {
      setPatologias([...patologias, id]);
      setMostrarPatologias(false);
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

  const manejarCancelar = () => {
    navigate('/medico/estudios');
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Alta de estudio</h1>
        <p className="page-subtitle">Patologías sospechadas, genes obligatorios y adicionales, hallazgos secundarios.</p>
      </div>

      {mensajeExito && (
        <div style={{ background: 'var(--color-success-bg)', border: '1px solid var(--color-primary)', borderRadius: '6px', padding: '12px', color: 'var(--color-primary)', marginBottom: '16px' }}>
          {mensajeExito}
        </div>
      )}

      {error && <div style={{ color: 'var(--color-danger-text)', marginBottom: '16px' }}>{error}</div>}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '24px', alignItems: 'flex-start' }}>
        <main style={{ flex: '999 1 560px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <Card>
            <SectionHeader title="Paciente" tag={<Tag variant="bd">1 · BD: paciente</Tag>} />
            <div className="grid-2" style={{ marginBottom: '12px' }}>
              <Input label="Paciente" value={paciente} onChange={(e) => setPaciente(e.target.value)} />
              <Input label="DNI" value={dni} onChange={(e) => setDni(e.target.value)} />
            </div>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              <Tag variant="bd">2 · BD: patología sospechada del paciente</Tag> Se autocompleta desde la alta del paciente.
            </p>
          </Card>

          <Card>
            <SectionHeader title="Patologías incluidas" tag={<Tag variant="api">3 · API Bioinformática: genes por patología</Tag>} />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
              {patologias.map((id) => {
                const pat = patologiasDisponibles.find(p => p.id_patologia === id);
                return (
                  <Chip key={id} removable onRemove={() => quitarPatologia(id)} style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', color: 'var(--color-text)' }}>
                    {pat?.nombre || `Patología ${id}`}
                    <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '0.625rem' }}>Obligatorio</Tag>
                  </Chip>
                );
              })}
              <div style={{ position: 'relative', display: 'inline-flex' }}>
                <input
                  type="text"
                  placeholder="Buscar patología (mín. 2 caracteres)..."
                  onChange={(e) => {
                    const val = e.target.value;
                    if (val.length >= 2) filtrarPatologias(val);
                    else setMostrarPatologias(false);
                  }}
                  onFocus={() => setMostrarPatologias(true)}
                  onBlur={() => setTimeout(() => setMostrarPatologias(false), 200)}
                  style={{ padding: '4px 8px', fontSize: 'var(--text-sm)', border: '1px solid var(--color-input-border)', borderRadius: '4px', minWidth: '280px' }}
                  autoComplete="off"
                />
                {mostrarPatologias && patologiaFiltradas.length > 0 && (
                  <div style={{
                    position: 'absolute',
                    top: '100%',
                    left: 0,
                    right: 0,
                    background: 'var(--color-card-bg)',
                    border: '1px solid var(--color-input-border)',
                    borderRadius: '4px',
                    marginTop: '4px',
                    maxHeight: '200px',
                    overflowY: 'auto',
                    zIndex: 10,
                    boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
                  }}>
                    {patologiaFiltradas.map((p) => (
                      <button
                        key={p.id_patologia}
                        type="button"
                        onClick={() => agregarPatologia(p.id_patologia)}
                        style={{
                          width: '100%',
                          padding: '10px 12px',
                          textAlign: 'left',
                          border: 'none',
                          background: 'transparent',
                          fontSize: 'var(--text-sm)',
                          color: 'var(--color-text)',
                          cursor: 'pointer',
                        }}
                        onMouseOver={(e) => e.currentTarget.style.background = 'var(--color-success-bg)'}
                        onMouseOut={(e) => e.currentTarget.style.background = 'transparent'}
                      >
                        {p.nombre} <span style={{ fontFamily: 'IBM Plex Mono', fontSize: 'var(--text-2xs)', color: 'var(--color-text-muted)' }}>({p.id_patologia})</span>
                      </button>
                    ))}
                  </div>
                )}
                {mostrarPatologias && patologiaFiltradas.length === 0 && (
                  <div style={{
                    position: 'absolute',
                    top: '100%',
                    left: 0,
                    right: 0,
                    background: 'var(--color-card-bg)',
                    border: '1px solid var(--color-input-border)',
                    borderRadius: '4px',
                    marginTop: '4px',
                    padding: '12px',
                    textAlign: 'center',
                    color: 'var(--color-text-muted)',
                    fontSize: 'var(--text-sm)',
                    zIndex: 10,
                    boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
                  }}>
                    No se encontraron patologías
                  </div>
                )}
              </div>
            </div>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              <Tag variant="bd">4 · BD: catálogo patologías/genes</Tag> Genes obligatorios bloqueados mientras la patología esté incluida.
              <Tag variant="pend">P-21</Tag> Retiro de patología y tratamiento de genes que dejan de ser obligatorios.
            </p>
          </Card>

          {/* Genes obligatorios por patología */}
          <Card>
            <SectionHeader title="Genes obligatorios por patología" tag={<Tag variant="api">3 · Bioinformática API: genes por patología</Tag>} />
            {patologias.length > 0 ? (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
                {patologias.map((id) => {
                  const pat = patologiasDisponibles.find(p => p.id_patologia === id);
                  return (
                    <div key={id} style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center', padding: '8px 12px', background: 'var(--color-success-bg)', border: '1px solid var(--color-primary)', borderRadius: '6px' }}>
                      <span style={{ fontWeight: 600, color: 'var(--color-primary)' }}>{pat?.nombre || `Patología ${id}`}:</span>
                      <Chip style={{ background: 'var(--color-success-bg)', border: '1px solid var(--color-success-border)', color: 'var(--color-success-text)' }}><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-label="Gen obligatorio" role="img"><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg> [GEN] · {pat?.nombre || `Patología ${id}`}</Chip>
                      <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '0.625rem' }}>Obligatorio</Tag>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Seleccione patologías para ver sus genes obligatorios.</p>
            )}
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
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
                placeholder="ID gen adicional (Enter para agregar)"
                aria-label="ID de gen adicional"
                onKeyDown={(e) => {
                  // Agregar recién al confirmar con Enter: con onChange, un ID de varios dígitos se cortaba en el primero.
                  if (e.key !== 'Enter') return;
                  e.preventDefault();
                  const input = e.currentTarget;
                  const id = parseInt(input.value, 10);
                  if (!isNaN(id) && id > 0) {
                    agregarGenAdicional(id);
                    input.value = '';
                  }
                }}
                style={{ padding: '6px 10px', fontSize: 'var(--text-sm)', border: '1px solid var(--color-input-border)', borderRadius: '6px', minHeight: '44px' }}
              />
            </div>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>El médico puede agregar genes adicionales; no puede quitar los obligatorios.</p>
          </Card>

          <Card>
            <SectionHeader title="Hallazgos secundarios" tag={<Tag variant="api">6 · API Bioinformática: hallazgos secundarios (ACMG SF)</Tag>} />
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)' }}>
              <input
                type="checkbox"
                checked={solicitaHallazgos}
                onChange={(e) => setSolicitaHallazgos(e.target.checked)}
              />
              Solicitar conjunto completo de hallazgos secundarios
            </label>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
              Solicitud global del conjunto completo, distinta de resultados encontrados.
              <Tag variant="pend">P-04</Tag> Costo pendiente.
              <Tag variant="pend">P-22</Tag> Versión del catálogo pendiente.
            </p>
          </Card>

          <Card>
            <SectionHeader title="Diagnóstico presuntivo" tag={<Tag variant="api">7 · API EXTERNA: patologías a partir de síntomas</Tag>} />
            <div style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', borderRadius: '6px', padding: '14px' }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', marginBottom: '8px' }}>
                <input
                  type="text"
                  placeholder="Buscar síntoma (mín. 3 caracteres)"
                  value={buscarSintoma}
                  onChange={(e) => setBuscarSintoma(e.target.value)}
                  onBlur={buscarSintomasSNOMED}
                  style={{ padding: '6px 10px', fontSize: 'var(--text-sm)', border: '1px solid var(--color-input-border)', borderRadius: '4px', minHeight: '40px' }}
                />
                {sintomasSugeridos.map((s) => (
                  <Chip key={s.sctid} style={{ background: 'var(--color-info-bg)', color: 'var(--color-text)' }}>
                    {s.termino_preferido}
                  </Chip>
                ))}
              </div>
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                El sistema consulta la API con los síntomas del paciente y autocompleta la patología sospechada.
                <Tag variant="pend">P-19</Tag> Identidad y contrato de la API; respuesta sin coincidencias o con varias, y confirmación o descarte por el médico.
                <Tag variant="pend">P-28</Tag> Estrategia CDSS pendiente.
              </p>
            </div>
            <fieldset style={{ border: 0, padding: 0, margin: '12px 0 0' }}>
              <legend className="lbl">Tipo de sospecha</legend>
              <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)', marginBottom: '8px' }}>
                <input
                  type="checkbox"
                  checked={tipoSospechaClinica}
                  onChange={(e) => setTipoSospechaClinica(e.target.checked)}
                />
                Sospecha clínica
              </label>
              <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)' }}>
                <input
                  type="checkbox"
                  checked={tipoSospechaFamiliar}
                  onChange={(e) => setTipoSospechaFamiliar(e.target.checked)}
                />
                Sospecha familiar (antecedentes)
                <Tag variant="pend">P-29</Tag> Umbral tutor pendiente.
              </label>
            </fieldset>
          </Card>

          <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: '16px' }}>
            <Button variant="secondary" type="button" onClick={manejarCancelar} disabled={guardando}>
              Cancelar
            </Button>
            <Button variant="primary" type="button" onClick={manejarGuardar} disabled={guardando || !patologias.length}>
              {guardando ? 'Guardando…' : 'Crear estudio'}
            </Button>
            <Tag variant="bd">8 · BD: alta de estudio</Tag>
            <Tag variant="out">9 · SALIDA: bandeja del administrativo</Tag>
          </div>
        </main>

        <aside className="card" style={{ flex: '1 1 300px', maxWidth: '380px', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <h2 className="sec" style={{ marginBottom: '8px' }}>Flujo de datos de esta pantalla</h2>
          <div className="fl"><Tag variant="bd" style={{ alignSelf: 'flex-start' }}>1 · BD ⇄ Pacientes</Tag> Lectura del paciente y sus síntomas.</div>
          <div className="fl"><Tag variant="api" style={{ alignSelf: 'flex-start' }}>2 · API ← Patologías a partir de síntomas</Tag> Patologías sospechadas obtenidas a partir de los síntomas (D-10). Si se reutiliza el dato del alta o se vuelve a consultar: P-19.</div>
          <div className="fl"><Tag variant="api" style={{ alignSelf: 'flex-start' }}>3 · API ← Bioinformática</Tag> Genes de cada patología incluida, todos obligatorios (D-12).</div>
          <div className="fl"><Tag variant="api" style={{ alignSelf: 'flex-start' }}>4 · API ← Bioinformática</Tag> Conjunto completo de genes de hallazgos secundarios cuando el médico activa la solicitud (D-13).</div>
          <div className="fl"><Tag variant="bd" style={{ alignSelf: 'flex-start' }}>5 · BD ⇄ Estudios / Genes</Tag> Escritura del estudio en estado Creado. El backend rechaza guardar sin los genes obligatorios, también ante una solicitud directa; la casilla bloqueada no alcanza (CT-02).</div>
          <div className="fl"><Tag variant="out" style={{ alignSelf: 'flex-start' }}>6 · SALIDA interna</Tag> El estudio aparece en la Bandeja de actividades pendientes del administrativo, grupo Generación de presupuesto.</div>
          <div className="fl"><Tag variant="pend" style={{ alignSelf: 'flex-start' }}>P-04 · P-19 · P-21 · P-22</Tag> Costo de hallazgos, contrato de la API de patologías, retiro de patología y versión del catálogo: pendientes.</div>
        </aside>
      </div>
    </div>
  );
}