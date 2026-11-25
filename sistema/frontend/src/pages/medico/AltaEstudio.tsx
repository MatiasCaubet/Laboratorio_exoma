import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, SectionHeader, Input, Button, Tag, Chip } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { BuscadorSintomas, type SintomaElegido } from '@/components/sintomas/BuscadorSintomas';
import { ApiError } from '@/services/api';
import { consultarCDSS, type CDSSConsultaResponse } from '@/services/estudios';
import type { AltaEstudioPayload, PatologiaOut } from '@/types';

export function AltaEstudio() {
  const navigate = useNavigate();
  const [paciente, setPaciente] = useState<string>('');
  const [dni, setDni] = useState<string>('');
  const [patologias, setPatologias] = useState<number[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<number[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [sintomas, setSintomas] = useState<SintomaElegido[]>([]);
  const [sugerencia, setSugerencia] = useState<CDSSConsultaResponse | null>(null);
  const [consultandoCdss, setConsultandoCdss] = useState(false);
  const [errorCdss, setErrorCdss] = useState<string | null>(null);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [patologiaFiltradas, setPatologiaFiltradas] = useState<PatologiaOut[]>([]);
  const [mostrarPatologias, setMostrarPatologias] = useState(false);
  const [tipoSospechaClinica, setTipoSospechaClinica] = useState(true);
  const [tipoSospechaFamiliar, setTipoSospechaFamiliar] = useState(false);

  const {
    darAltaEstudio,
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

  // Al cambiar los síntomas, la sugerencia anterior deja de corresponder.
  const agregarSintoma = (s: SintomaElegido) => {
    setSintomas((actuales) => (actuales.some((x) => x.sctid === s.sctid) ? actuales : [...actuales, s]));
  };
  const quitarSintoma = (sctid: string) => {
    const quedan = sintomas.filter((x) => x.sctid !== sctid);
    setSintomas(quedan);
    if (quedan.length === 0) {
      setSugerencia(null);
      setErrorCdss(null);
      setConsultandoCdss(false);
    }
  };

  // Códigos del catálogo fijo del CDSS (contrato: Fabry, Pompe, Gaucher, ASMD y MPS I) → nombre del catálogo
  // del laboratorio (D-01). Criterio técnico: se relaciona por código, no por nombre (GenLab P05).
  const relacionarConCatalogo = (codigo: string) => {
    const c = codigo.trim().toUpperCase();
    const nombre = c === 'FABRY' ? 'fabry' : c === 'POMPE' ? 'pompe' : c === 'GAUCHER' ? 'gaucher'
      : c === 'ASMD' ? 'asmd' : c === 'MPS1' ? 'mucopolisacaridosis i' : null;
    return nombre ? patologiasDisponibles.find((p) => p.nombre.trim().toLowerCase() === nombre) : undefined;
  };

  // D-10 / CA-01: El sistema consulta el CDSS con los síntomas y autocompleta las Patologías sugeridas, sin que el
  // Médico las elija a mano. P-19 (decisión del usuario del 2026-11-25): se incluyen todas las que están en el
  // catálogo; el Médico puede quitar alguna. Espera 400 ms después del último cambio y descarta respuestas viejas.
  const ultimaConsulta = useRef(0);
  const descartadas = useRef(new Set<number>());   // las que el Médico quitó: una nueva consulta no las repone
  useEffect(() => {
    const pedido = ++ultimaConsulta.current;
    if (sintomas.length === 0) return undefined;
    const espera = window.setTimeout(() => {
      setConsultandoCdss(true);
      setErrorCdss(null);
      consultarCDSS({ sctids: sintomas.map((x) => x.sctid) })
        .then((r) => {
          if (pedido !== ultimaConsulta.current) return;
          setSugerencia(r);
          const ids = r.patologias.map((x) => relacionarConCatalogo(x.codigo)?.id_patologia)
            .filter((id): id is number => typeof id === 'number');
          const nuevas = ids.filter((id) => !descartadas.current.has(id));
          if (nuevas.length) setPatologias((actuales) => [...actuales, ...nuevas.filter((id) => !actuales.includes(id))]);
        })
        .catch((e) => {
          if (pedido !== ultimaConsulta.current) return;
          setSugerencia(null);
          setErrorCdss(e instanceof ApiError ? e.detail : 'No se pudo consultar las patologías sugeridas.');
        })
        .finally(() => {
          if (pedido === ultimaConsulta.current) setConsultandoCdss(false);
        });
    }, 400);
    return () => window.clearTimeout(espera);
    // relacionarConCatalogo depende solo del catálogo, que se carga una vez.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sintomas, patologiasDisponibles]);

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
    descartadas.current.delete(id);
    if (!patologias.includes(id)) {
      setPatologias([...patologias, id]);
      setMostrarPatologias(false);
    }
  };

  const quitarPatologia = (id: number) => {
    descartadas.current.add(id);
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
            <SectionHeader title="Paciente" />
            <div className="grid-2" style={{ marginBottom: '12px' }}>
              <Input label="Paciente" value={paciente} onChange={(e) => setPaciente(e.target.value)} />
              <Input label="DNI" value={dni} onChange={(e) => setDni(e.target.value)} />
            </div>
          </Card>

          <Card>
            <SectionHeader title="Patologías incluidas" />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
              {patologias.map((id) => {
                const pat = patologiasDisponibles.find(p => p.id_patologia === id);
                return (
                  <Chip key={id} removable etiquetaQuitar={`Quitar ${pat?.nombre || `patología ${id}`}`} onRemove={() => quitarPatologia(id)} style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', color: 'var(--color-text)' }}>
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
          </Card>

          {/* Genes obligatorios por patología */}
          <Card>
            <SectionHeader title="Genes obligatorios por patología" />
            {patologias.length > 0 ? (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
                {patologias.map((id) => {
                  const pat = patologiasDisponibles.find(p => p.id_patologia === id);
                  return (
                    <div key={id} style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center', padding: '8px 12px', background: 'var(--color-success-bg)', border: '1px solid var(--color-primary)', borderRadius: '6px' }}>
                      <span style={{ fontWeight: 600, color: 'var(--color-primary)' }}>{pat?.nombre || `Patología ${id}`}:</span>
                      <Chip style={{ background: 'var(--color-success-bg)', border: '1px solid var(--color-success-border)', color: 'var(--color-success-text)' }}><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-label="Gen obligatorio" role="img"><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg> Genes de {pat?.nombre || `Patología ${id}`}</Chip>
                      <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '0.625rem' }}>Obligatorio</Tag>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Seleccione patologías para ver sus genes obligatorios.</p>
            )}
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              Los genes de cada patología incluida son obligatorios y no se pueden quitar.
            </p>
          </Card>

          <Card>
            <SectionHeader title="Genes adicionales (opcionales)" />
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
            <SectionHeader title="Hallazgos secundarios" />
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)' }}>
              <input
                type="checkbox"
                checked={solicitaHallazgos}
                onChange={(e) => setSolicitaHallazgos(e.target.checked)}
              />
              Solicitar conjunto completo de hallazgos secundarios
            </label>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
              Se solicita el conjunto completo de genes de hallazgos secundarios; no se eligen genes de a uno.
            </p>
          </Card>

          <Card>
            <SectionHeader title="Diagnóstico presuntivo" />
            <BuscadorSintomas label="Síntomas del paciente" seleccionados={sintomas}
              onAgregar={agregarSintoma} onQuitar={quitarSintoma} />
            <div className="sugerencia-cdss" aria-live="polite" aria-busy={consultandoCdss}>
              {sintomas.length === 0 ? (
                <p className="text-sm text-muted">Elegí los síntomas: el sistema sugiere la patología y la agrega a «Patologías incluidas».</p>
              ) : consultandoCdss ? (
                <p className="text-sm text-muted">Consultando las patologías sugeridas…</p>
              ) : errorCdss ? (
                <p className="text-error text-sm" role="alert">{errorCdss}</p>
              ) : sugerencia && (
                sugerencia.patologias.length === 0 ? (
                  <p className="text-sm">
                    {sugerencia.mensaje || (sugerencia.compatible
                      ? 'No hay patologías sugeridas para estos síntomas.'
                      : 'Los síntomas no son compatibles con las patologías lisosomales.')}
                  </p>
                ) : (
                  <>
                    {sugerencia.mensaje && <p className="text-sm">{sugerencia.mensaje}</p>}
                    <p className="text-sm"><strong>Patología sospechada:</strong></p>
                    <ul className="sugerencia-lista">
                      {sugerencia.patologias.map((sug) => (
                        <li key={sug.codigo}>
                          <span>{sug.nombre}</span>
                          <span className="text-muted text-sm">
                            {(() => { const pat = relacionarConCatalogo(sug.codigo); return !pat ? 'No está en el catálogo del laboratorio' : patologias.includes(pat.id_patologia) ? 'En «Patologías incluidas»' : 'Quitada por vos'; })()}
                          </span>
                        </li>
                      ))}
                    </ul>
                    <p className="text-sm text-muted">Si alguna no corresponde, quitala de «Patologías incluidas».</p>
                  </>
                )
              )}
            </div>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: 8 }}>
              Es una sospecha, no un diagnóstico definitivo.
            </p>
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
          </div>
        </main>

      </div>
    </div>
  );
}