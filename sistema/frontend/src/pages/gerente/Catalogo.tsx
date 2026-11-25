import { useEffect, useRef, useState } from 'react';
import { Alert, Card, SectionHeader, Tag, StatePill, Button, Input, Label, Skeleton } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { obtenerSintomasPatologia } from '@/services/estudios';
import type { PatologiaOut } from '@/types';

export function Catalogo() {
  const {
    listarPatologias,
    listarSintomas,
    configurarSintomasPatologia,
    loading,
    error,
  } = useEstudios();
  const [patologias, setPatologias] = useState<PatologiaOut[]>([]);
  const [patologiaSeleccionada, setPatologiaSeleccionada] = useState<PatologiaOut | null>(null);
  const [sintomas, setSintomas] = useState<Array<{ codigo: string; nombre: string; tipo: string }>>([]);
  const [busqueda, setBusqueda] = useState('');
  const [candidatos, setCandidatos] = useState<Array<{ sctid: string; termino_preferido: string }>>([]);
  const [buscando, setBuscando] = useState(false);
  const [busquedaSimulada, setBusquedaSimulada] = useState(false);
  const [elegido, setElegido] = useState<{ sctid: string; termino_preferido: string } | null>(null);
  const [nuevoSintomaTipo, setNuevoSintomaTipo] = useState<'Cardinal' | 'Secundario'>('Cardinal');
  const [guardandoSintoma, setGuardandoSintoma] = useState(false);
  const [editandoSintoma, setEditandoSintoma] = useState<{ codigo: string; nombre: string; tipo: string } | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const ultimaBusqueda = useRef(0);

  useEffect(() => {
    listarPatologias().then((data) => {
      if (data) setPatologias(data);
    }).catch(() => {});
  }, [listarPatologias]);

  const cargarSintomas = async (idPatologia: number) => {
    try {
      const data = await obtenerSintomasPatologia(idPatologia);
      setSintomas(data.map((s) => ({
        codigo: s.sctid,
        nombre: s.termino_preferido,
        tipo: s.tipo,
      })));
    } catch {
      setSintomas([]);
    }
  };

  const seleccionarPatologia = (p: PatologiaOut) => {
    setPatologiaSeleccionada(p);
    cargarSintomas(p.id_patologia);
    setEditandoSintoma(null);
  };

  // Buscador SNOMED (P-33): espera 300 ms tras el último tecleo y descarta respuestas viejas.
  useEffect(() => {
    const texto = busqueda.trim();
    const pedido = ++ultimaBusqueda.current;
    if (texto.length < 3 || (elegido && elegido.termino_preferido === texto)) {
      return undefined;
    }
    const espera = window.setTimeout(() => {
      setBuscando(true);
      listarSintomas(texto, 8)
        .then((r) => {
          if (pedido !== ultimaBusqueda.current) return;
          setCandidatos(r ? r.resultados.map((c) => ({ sctid: c.sctid, termino_preferido: c.termino_preferido })) : []);
          setBusquedaSimulada(Boolean(r?.simulado));
        })
        .finally(() => {
          if (pedido === ultimaBusqueda.current) setBuscando(false);
        });
    }, 300);
    return () => window.clearTimeout(espera);
  }, [busqueda, elegido, listarSintomas]);

  const elegirCandidato = (c: { sctid: string; termino_preferido: string }) => {
    setElegido(c);
    setBusqueda(c.termino_preferido);
    setCandidatos([]);
  };

  const aplicarResultado = (resultado: Array<{ sctid: string; termino_preferido: string; tipo: string }> | null) => {
    if (!resultado) return false;
    setSintomas(resultado.map((s) => ({ codigo: s.sctid, nombre: s.termino_preferido, tipo: s.tipo })));
    return true;
  };

  const manejarAgregarSintoma = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patologiaSeleccionada || !elegido) return;
    setAviso(null);
    const codigo = elegido.sctid;
    if (sintomas.some((s) => s.codigo === codigo)) {
      setAviso(`El síntoma ${elegido.termino_preferido} ya está en el catálogo de esta patología.`);
      return;
    }
    // El backend reemplaza la configuración completa (un cardinal + secundarios): se arma con los actuales.
    const cardinalActual = sintomas.find((s) => s.tipo === 'Cardinal')?.codigo ?? '';
    const secundariosActuales = sintomas.filter((s) => s.tipo === 'Secundario').map((s) => s.codigo);
    if (nuevoSintomaTipo === 'Secundario' && !cardinalActual) {
      setAviso('Primero definí el síntoma cardinal de la patología.');
      return;
    }
    const cardinal = nuevoSintomaTipo === 'Cardinal' ? codigo : cardinalActual;
    // ESC-08/09: el Gerente define o modifica el cardinal; el nuevo reemplaza al anterior (no se reclasifica).
    const secundarios = nuevoSintomaTipo === 'Secundario' ? [...secundariosActuales, codigo] : secundariosActuales;

    setGuardandoSintoma(true);
    try {
      const resultado = await configurarSintomasPatologia(patologiaSeleccionada.id_patologia, {
        cardinal,
        secundarios,
        nuevos: [elegido],
      });
      if (aplicarResultado(resultado)) {
        setElegido(null);
        setBusqueda('');
      }
    } finally {
      setGuardandoSintoma(false);
    }
  };

  const iniciarEdicion = (sintoma: { codigo: string; nombre: string; tipo: string }) => {
    setEditandoSintoma({ ...sintoma });
    setNuevoSintomaTipo(sintoma.tipo as 'Cardinal' | 'Secundario');
    setAviso(null);
  };

  // Editar cambia el tipo del síntoma; para reemplazarlo por otro, se quita y se agrega desde SNOMED.
  const manejarActualizarSintoma = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patologiaSeleccionada || !editandoSintoma) return;
    const codigo = editandoSintoma.codigo;
    const otros = sintomas.filter((s) => s.codigo !== codigo);
    const cardinalOtro = otros.find((s) => s.tipo === 'Cardinal')?.codigo ?? '';
    const secundariosOtros = otros.filter((s) => s.tipo === 'Secundario').map((s) => s.codigo);
    const cardinal = nuevoSintomaTipo === 'Cardinal' ? codigo : cardinalOtro;
    // Pasar un secundario a cardinal reemplaza al cardinal anterior, que deja de estar asociado.
    const secundarios = nuevoSintomaTipo === 'Cardinal' ? secundariosOtros : [...secundariosOtros, codigo];
    if (!cardinal) {
      setAviso('La patología necesita un síntoma cardinal.');
      return;
    }
    setGuardandoSintoma(true);
    try {
      const resultado = await configurarSintomasPatologia(patologiaSeleccionada.id_patologia, { cardinal, secundarios });
      if (aplicarResultado(resultado)) setEditandoSintoma(null);
    } finally {
      setGuardandoSintoma(false);
    }
  };

  const manejarQuitarSintoma = async (codigo: string) => {
    if (!patologiaSeleccionada) return;
    setAviso(null);
    if (sintomas.find((s) => s.codigo === codigo)?.tipo === 'Cardinal') {
      setAviso('La patología necesita un síntoma cardinal: agregá otro como cardinal para reemplazarlo.');
      return;
    }
    if (!confirm(`¿Quitar el síntoma ${codigo}?`)) return;

    try {
      // Reconfigurar sin el síntoma a quitar
      const otrosSintomas = sintomas.filter(s => s.codigo !== codigo);
      const cardinales = otrosSintomas.filter(s => s.tipo === 'Cardinal').map(s => s.codigo);
      const secundarios = otrosSintomas.filter(s => s.tipo === 'Secundario').map(s => s.codigo);

      const resultado = await configurarSintomasPatologia(patologiaSeleccionada!.id_patologia, {
        cardinal: cardinales[0] || '',
        secundarios,
      });
      if (resultado) {
        setSintomas(resultado.map((s) => ({
          codigo: s.sctid,
          nombre: s.termino_preferido,
          tipo: s.tipo,
        })));
      }
    } catch {
      setAviso('No se pudo quitar el síntoma.');
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Patologías y síntomas</h1>
        <p className="page-subtitle">Definí el síntoma cardinal y los síntomas secundarios de cada patología. Con este catálogo se valida el alta del paciente: hace falta un síntoma cardinal o al menos dos secundarios.</p>
      </div>

      {error && <div style={{ color: 'var(--color-danger-text)', padding: '0 20px 12px' }}>{error}</div>}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '20px', alignItems: 'flex-start' }}>
        <Card style={{ flex: '1 1 260px' }}>
          <SectionHeader title="Patologías" />
          {loading ? (
            <Skeleton etiqueta="Cargando" />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {patologias.map((p) => (
                <a
                  key={p.id_patologia}
                  href="#"
                  className="pat"
                  onClick={(e) => {
                    e.preventDefault();
                    seleccionarPatologia(p);
                  }}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '12px',
                    borderRadius: '6px',
                    border: '1px solid var(--color-border)',
                    fontSize: 'var(--text-md)',
                    textDecoration: 'none',
                    color: 'var(--color-text)',
                    minHeight: '44px',
                    boxSizing: 'border-box',
                    background: (patologiaSeleccionada?.id_patologia ?? -1) === p.id_patologia ? 'var(--color-success-bg)' : 'var(--color-card-bg)',
                    borderColor: (patologiaSeleccionada?.id_patologia ?? -1) === p.id_patologia ? 'var(--color-primary)' : 'var(--color-border)',
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{p.nombre}</span>
                </a>
              ))}
              {patologias.length === 0 && <p style={{ padding: '12px', color: 'var(--color-text-muted)' }}>No hay patologías registradas.</p>}
            </div>
          )}
        </Card>

        <Card style={{ flex: '3 1 420px', minWidth: 0 }}>
          <SectionHeader title={patologiaSeleccionada ? `Síntomas asociados a ${patologiaSeleccionada.nombre}` : 'Seleccione una patología'} />
          <div style={{ overflowX: 'auto' }}>
            <table>
              <thead>
                <tr>
                  <th>Código SNOMED</th>
                  <th>Síntoma</th>
                  <th>Tipo</th>
                  <th>Acción</th>
                </tr>
              </thead>
              <tbody>
                {sintomas.map((item) => (
                  <tr key={item.codigo}>
                    <td style={{ fontFamily: 'IBM Plex Mono' }}>{item.codigo}</td>
                    <td>{item.nombre}</td>
                    <td>
                      {item.tipo === 'Cardinal' ? (
                        <StatePill variant="default">{item.tipo}</StatePill>
                      ) : (
                        <StatePill variant="muted">{item.tipo}</StatePill>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <a
                          href="#"
                          style={{ color: 'var(--color-primary)', fontSize: 'var(--text-sm)' }}
                          onClick={(e) => {
                            e.preventDefault();
                            iniciarEdicion(item);
                          }}
                        >
                          Editar
                        </a>
                        <span style={{ color: 'var(--color-text-muted)' }}>{' · '}</span>
                        <a
                          href="#"
                          style={{ color: 'var(--color-danger-text)', fontSize: 'var(--text-sm)' }}
                          onClick={(e) => {
                            e.preventDefault();
                            manejarQuitarSintoma(item.codigo);
                          }}
                        >
                          Quitar
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
                {sintomas.length === 0 && patologiaSeleccionada && (
                  <tr>
                    <td colSpan={4} style={{ padding: '12px', color: 'var(--color-text-muted)', textAlign: 'center' }}>
                      No hay síntomas asociados a esta patología.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          {aviso && <Alert variant="warn">{aviso}</Alert>}
          {patologiaSeleccionada && (editandoSintoma ? (
            <form onSubmit={manejarActualizarSintoma} className="form-acciones" style={{ paddingTop: 12, borderTop: '1px solid var(--color-divider)' }}>
              <span>
                <span className="codigo">{editandoSintoma.codigo}</span> · {editandoSintoma.nombre}
              </span>
              <div style={{ minWidth: 160 }}>
                <Label htmlFor="tipo-edicion">Tipo</Label>
                <select id="tipo-edicion" className="in" value={nuevoSintomaTipo}
                  onChange={(e) => setNuevoSintomaTipo(e.target.value as 'Cardinal' | 'Secundario')}>
                  <option value="Cardinal">Cardinal</option>
                  <option value="Secundario">Secundario</option>
                </select>
              </div>
              <Button variant="primary" type="submit" isLoading={guardandoSintoma}>Guardar tipo</Button>
              <Button variant="ghost" type="button" onClick={() => setEditandoSintoma(null)}>Cancelar</Button>
            </form>
          ) : (
            <form onSubmit={manejarAgregarSintoma} style={{ display: 'grid', gridTemplateColumns: 'minmax(220px, 2fr) minmax(140px, 1fr) auto', gap: '12px', alignItems: 'end', paddingTop: 12, borderTop: '1px solid var(--color-divider)' }}>
              <div style={{ position: 'relative' }}>
                <Input
                  label="Buscar síntoma en SNOMED"
                  placeholder="Escribí al menos 3 letras, p. ej. fiebre"
                  value={busqueda}
                  onChange={(e) => {
                    setBusqueda(e.target.value);
                    setElegido(null);
                    if (e.target.value.trim().length < 3) setCandidatos([]);
                  }}
                  autoComplete="off"
                  role="combobox"
                  aria-expanded={candidatos.length > 0}
                  aria-controls="candidatos-snomed"
                  helperText={elegido ? `SCTID ${elegido.sctid}` : buscando ? 'Buscando en SNOMED…' : undefined}
                />
                {busquedaSimulada && <Tag variant="api">Resultados de prueba</Tag>}
                {candidatos.length > 0 && !elegido && (
                  <ul id="candidatos-snomed" role="listbox" className="menu-panel" style={{ left: 0, right: 0, top: 'calc(100% - 4px)', listStyle: 'none', margin: 0, maxHeight: 280, overflowY: 'auto' }}>
                    {candidatos.map((c) => (
                      <li key={c.sctid} role="option" aria-selected={false}>
                        <button type="button" className="menu-item" onClick={() => elegirCandidato(c)}>
                          <span style={{ flex: 1 }}>{c.termino_preferido}</span>
                          <span className="codigo text-muted">{c.sctid}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <div>
                <Label htmlFor="tipo-nuevo">Tipo</Label>
                <select id="tipo-nuevo" className="in" value={nuevoSintomaTipo}
                  onChange={(e) => setNuevoSintomaTipo(e.target.value as 'Cardinal' | 'Secundario')}>
                  <option value="Cardinal">Cardinal</option>
                  <option value="Secundario">Secundario</option>
                </select>
              </div>
              <Button variant="primary" type="submit" disabled={!elegido} isLoading={guardandoSintoma}>
                Agregar síntoma
              </Button>
            </form>
          ))}
        </Card>
      </div>
    </div>
  );
}