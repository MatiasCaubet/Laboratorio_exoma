import { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Chip, Input, SectionHeader } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { ApiError } from '@/services/api';
import { buscarGenes, genesPorPatologia } from '@/services/estudios';
import { pacientesService } from '@/services/pacientes';
import type { AltaEstudioPayload, PacienteResumen, PatologiaOut, PatologiaSugerida } from '@/types';
import { avanzarSolicitud, esSolicitudVigente, fusionarPatologiasPrecargadas } from './altaEstudioUtils';

function nombrePaciente(paciente: PacienteResumen): string {
  return [paciente.nombre, paciente.apellido].filter(Boolean).join(' ') || 'Paciente sin nombre';
}

export function AltaEstudio() {
  const navigate = useNavigate();
  const location = useLocation();
  const estadoInicial = location.state as { idPaciente?: number; paciente?: PacienteResumen } | null;
  const idInicial = estadoInicial?.idPaciente;
  const pacienteInicial = estadoInicial?.paciente ?? null;
  const [paciente, setPaciente] = useState<number | null>(idInicial ?? null);
  const [busquedaPaciente, setBusquedaPaciente] = useState(pacienteInicial ? nombrePaciente(pacienteInicial) : '');
  const [pacienteSeleccionado, setPacienteSeleccionado] = useState<PacienteResumen | null>(pacienteInicial);
  const [candidatosPacientes, setCandidatosPacientes] = useState<PacienteResumen[]>([]);
  const [buscandoPacientes, setBuscandoPacientes] = useState(false);
  const [consultaPacienteResuelta, setConsultaPacienteResuelta] = useState('');
  const [busquedaDni, setBusquedaDni] = useState(pacienteInicial?.dni ?? '');
  const [candidatosDni, setCandidatosDni] = useState<PacienteResumen[]>([]);
  const [buscandoDni, setBuscandoDni] = useState(false);
  const [consultaDniResuelta, setConsultaDniResuelta] = useState('');
  const [patologias, setPatologias] = useState<PatologiaSugerida[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<string[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [patologiaFiltradas, setPatologiaFiltradas] = useState<PatologiaOut[]>([]);
  const [mostrarPatologias, setMostrarPatologias] = useState(false);
  const [pacienteValido, setPacienteValido] = useState(false);
  const [cargandoPaciente, setCargandoPaciente] = useState(false);
  const [cargandoGenesPatologia, setCargandoGenesPatologia] = useState(0);
  const [errorPaciente, setErrorPaciente] = useState<string | null>(null);
  const [busquedaGen, setBusquedaGen] = useState('');
  const [candidatosGenes, setCandidatosGenes] = useState<string[]>([]);
  const [buscandoGenes, setBuscandoGenes] = useState(false);
  const [errorGenes, setErrorGenes] = useState<string | null>(null);
  const solicitudPaciente = useRef(0);
  const solicitudBusquedaPaciente = useRef(0);
  const solicitudDni = useRef(0);
  const solicitudGenes = useRef(0);

  const {
    darAltaEstudio,
    listarPatologias,
    error,
    clearError,
  } = useEstudios();

  const [guardando, setGuardando] = useState(false);
  const [mensajeExito, setMensajeExito] = useState<string | null>(null);

  useEffect(() => {
    listarPatologias().then((data) => {
      if (data) {
        setPatologiasDisponibles(data);
        setPatologiaFiltradas(data);
      }
    });
  }, [listarPatologias]);

  useEffect(() => {
    const pedido = ++solicitudPaciente.current;
    const id = paciente;
    const espera = window.setTimeout(() => {
      setPacienteValido(false);
      setErrorPaciente(null);
      if (id === null || !Number.isInteger(id) || id <= 0) {
        setPatologias([]);
        setGenesAdicionales([]);
        setCargandoPaciente(false);
        return;
      }
      setCargandoPaciente(true);
      pacientesService.preconfiguracionEstudio(id)
        .then((resultado) => {
          if (pedido !== solicitudPaciente.current) return;
          setPatologias((actuales) => fusionarPatologiasPrecargadas(resultado.patologias, actuales));
          setPacienteValido(true);
        })
        .catch((e) => {
          if (pedido !== solicitudPaciente.current) return;
          setPatologias([]);
          setGenesAdicionales([]);
          setErrorPaciente(e instanceof ApiError ? e.detail : 'No se pudo cargar el paciente.');
        })
        .finally(() => {
          if (pedido === solicitudPaciente.current) setCargandoPaciente(false);
        });
    }, 300);
    return () => window.clearTimeout(espera);
  }, [paciente]);

  useEffect(() => {
    const consulta = busquedaPaciente.trim();
    const pedido = avanzarSolicitud(solicitudBusquedaPaciente);
    if (pacienteSeleccionado || consulta.length < 2) return undefined;
    const espera = window.setTimeout(() => {
      setBuscandoPacientes(true);
      setErrorPaciente(null);
      pacientesService.buscar(consulta)
        .then((resultado) => {
          if (!esSolicitudVigente(solicitudBusquedaPaciente, pedido)) return;
          setConsultaPacienteResuelta(consulta);
          setCandidatosPacientes(resultado);
        })
        .catch((e) => {
          if (!esSolicitudVigente(solicitudBusquedaPaciente, pedido)) return;
          setCandidatosPacientes([]);
          setErrorPaciente(e instanceof ApiError ? e.detail : 'No se pudo buscar el paciente.');
        })
        .finally(() => {
          if (esSolicitudVigente(solicitudBusquedaPaciente, pedido)) setBuscandoPacientes(false);
        });
    }, 300);
    return () => window.clearTimeout(espera);
  }, [busquedaPaciente, pacienteSeleccionado]);

  useEffect(() => {
    const consulta = busquedaDni.trim();
    const pedido = avanzarSolicitud(solicitudDni);
    if (pacienteSeleccionado || consulta.length < 2) return undefined;
    const espera = window.setTimeout(() => {
      setBuscandoDni(true);
      setErrorPaciente(null);
      pacientesService.buscar(consulta)
        .then((resultado) => {
          if (!esSolicitudVigente(solicitudDni, pedido)) return;
          setConsultaDniResuelta(consulta);
          setCandidatosDni(resultado);
        })
        .catch((e) => {
          if (!esSolicitudVigente(solicitudDni, pedido)) return;
          setCandidatosDni([]);
          setErrorPaciente(e instanceof ApiError ? e.detail : 'No se pudo buscar el paciente por DNI.');
        })
        .finally(() => {
          if (esSolicitudVigente(solicitudDni, pedido)) setBuscandoDni(false);
        });
    }, 300);
    return () => window.clearTimeout(espera);
  }, [busquedaDni, pacienteSeleccionado]);

  useEffect(() => {
    const pedido = ++solicitudGenes.current;
    const consulta = busquedaGen.trim();
    const espera = window.setTimeout(() => {
      if (!consulta) {
        setCandidatosGenes([]);
        setBuscandoGenes(false);
        setErrorGenes(null);
        return;
      }
      setBuscandoGenes(true);
      setErrorGenes(null);
      buscarGenes(consulta)
        .then((resultado) => {
          if (pedido === solicitudGenes.current) setCandidatosGenes(resultado.resultados);
        })
        .catch((e) => {
          if (pedido !== solicitudGenes.current) return;
          setCandidatosGenes([]);
          setErrorGenes(e instanceof ApiError ? e.detail : 'No se pudo buscar genes en Apigen.');
        })
        .finally(() => {
          if (pedido === solicitudGenes.current) setBuscandoGenes(false);
        });
    }, 300);
    return () => window.clearTimeout(espera);
  }, [busquedaGen]);

  const cambiarPaciente = (id: number | null) => {
    // Invalida la precarga anterior: nunca se combinan datos de Pacientes diferentes.
    ++solicitudPaciente.current;
    setPaciente(id);
    setPacienteValido(false);
    setCargandoPaciente(id !== null && id > 0);
    setPatologias([]);
    setGenesAdicionales([]);
    setErrorPaciente(null);
  };

  const escribirPaciente = (valor: string) => {
    avanzarSolicitud(solicitudBusquedaPaciente);
    avanzarSolicitud(solicitudDni);
    setConsultaPacienteResuelta('');
    setConsultaDniResuelta('');
    setBusquedaPaciente(valor);
    setBusquedaDni('');
    setPacienteSeleccionado(null);
    setCandidatosPacientes([]);
    setCandidatosDni([]);
    setBuscandoPacientes(false);
    setBuscandoDni(false);
    cambiarPaciente(null);
  };

  const escribirDni = (valor: string) => {
    avanzarSolicitud(solicitudDni);
    avanzarSolicitud(solicitudBusquedaPaciente);
    setConsultaDniResuelta('');
    setConsultaPacienteResuelta('');
    setBusquedaDni(valor);
    setBusquedaPaciente('');
    setPacienteSeleccionado(null);
    setCandidatosDni([]);
    setCandidatosPacientes([]);
    setBuscandoDni(false);
    setBuscandoPacientes(false);
    cambiarPaciente(null);
  };

  const seleccionarPaciente = (elegido: PacienteResumen) => {
    avanzarSolicitud(solicitudBusquedaPaciente);
    avanzarSolicitud(solicitudDni);
    setBusquedaPaciente(nombrePaciente(elegido));
    setBusquedaDni(elegido.dni ?? '');
    setPacienteSeleccionado(elegido);
    setCandidatosPacientes([]);
    setCandidatosDni([]);
    setBuscandoPacientes(false);
    setBuscandoDni(false);
    setConsultaPacienteResuelta('');
    setConsultaDniResuelta('');
    cambiarPaciente(elegido.id_paciente);
  };

  const filtrarPatologias = (query: string) => {
    const lower = query.toLowerCase();
    setPatologiaFiltradas(
      patologiasDisponibles.filter(
        (p) => p.nombre.toLowerCase().includes(lower) || String(p.id_patologia).includes(lower),
      ),
    );
    setMostrarPatologias(true);
  };

  const agregarPatologia = async (patologia: PatologiaOut) => {
    if (patologias.some((p) => p.id_patologia === patologia.id_patologia)) {
      setMostrarPatologias(false);
      return;
    }
    const pacienteVigente = solicitudPaciente.current;
    setCargandoGenesPatologia((cantidad) => cantidad + 1);
    setErrorGenes(null);
    try {
      const { genes } = await genesPorPatologia(patologia.id_patologia);
      // Una respuesta de una selección anterior no debe mezclarse con el Paciente recién identificado.
      if (pacienteVigente !== solicitudPaciente.current) return;
      setPatologias((actuales) => actuales.some((p) => p.id_patologia === patologia.id_patologia)
        ? actuales
        : [...actuales, { ...patologia, genes_obligatorios: genes }]);
      setMostrarPatologias(false);
    } catch (e) {
      if (pacienteVigente === solicitudPaciente.current) {
        setErrorGenes(e instanceof ApiError ? e.detail : 'No se pudieron obtener los genes de la patología.');
      }
    } finally {
      setCargandoGenesPatologia((cantidad) => Math.max(0, cantidad - 1));
    }
  };

  const agregarGenAdicional = (gen: string) => {
    if (!genesAdicionales.includes(gen)) setGenesAdicionales((actuales) => [...actuales, gen]);
    setBusquedaGen('');
    setCandidatosGenes([]);
  };

  const quitarGenAdicional = (gen: string) => {
    setGenesAdicionales((actuales) => actuales.filter((g) => g !== gen));
  };

  const manejarGuardar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (paciente === null || !pacienteValido) {
      setErrorPaciente('Buscá y seleccioná un paciente antes de crear el estudio.');
      return;
    }
    setGuardando(true);
    setMensajeExito(null);
    clearError();
    try {
      const payload: AltaEstudioPayload = {
        id_paciente: paciente as number,
        patologias: patologias.map((p) => p.id_patologia),
        genes_adicionales: genesAdicionales,
        solicita_hallazgos_secundarios: solicitaHallazgos,
      };
      const resultado = await darAltaEstudio(payload);
      if (resultado) setMensajeExito(`Estudio ${resultado.id_estudio} creado en estado ${resultado.estado}`);
    } catch {
      // El hook ya maneja el error.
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

      {mensajeExito && <Alert variant="success">{mensajeExito}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}
      {errorPaciente && <Alert variant="danger">{errorPaciente}</Alert>}
      {errorGenes && <Alert variant="danger">{errorGenes}</Alert>}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '24px', alignItems: 'flex-start' }}>
        <main style={{ flex: '999 1 560px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <Card>
            <SectionHeader title="Paciente" />
            <div className="grid-2" style={{ marginBottom: '12px' }}>
              <div style={{ position: 'relative' }}>
                <Input
                  label="Buscar por nombre o apellido"
                  value={busquedaPaciente}
                  onChange={(e) => escribirPaciente(e.target.value)}
                  onBlur={() => window.setTimeout(() => setCandidatosPacientes([]), 150)}
                  placeholder="Nombre, apellido o ambos"
                  autoComplete="off"
                  role="combobox"
                  aria-autocomplete="list"
                  aria-expanded={candidatosPacientes.length > 0}
                  aria-controls="pacientes-candidatos"
                  helperText={buscandoPacientes ? 'Buscando pacientes…' : undefined}
                />
                {candidatosPacientes.length > 0 && !pacienteSeleccionado && (
                  <ul id="pacientes-candidatos" role="listbox" className="menu-panel" aria-label="Pacientes encontrados por nombre o apellido"
                    style={{ left: 0, right: 0, top: 'calc(100% - 4px)', listStyle: 'none', margin: 0, maxHeight: 280, overflowY: 'auto' }}>
                    {candidatosPacientes.map((candidato) => (
                      <li key={candidato.id_paciente} role="option" aria-selected={false}>
                        <button type="button" className="menu-item" onMouseDown={(e) => e.preventDefault()}
                          onClick={() => seleccionarPaciente(candidato)}>
                          <span style={{ flex: 1 }}>{nombrePaciente(candidato)}</span>
                          <span className="codigo text-muted">DNI {candidato.dni ?? 'sin dato'}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <div style={{ position: 'relative' }}>
                <Input
                  label="Buscar por DNI"
                  inputMode="numeric"
                  value={busquedaDni}
                  onChange={(e) => escribirDni(e.target.value)}
                  onBlur={() => window.setTimeout(() => setCandidatosDni([]), 150)}
                  placeholder="DNI del paciente"
                  autoComplete="off"
                  role="combobox"
                  aria-autocomplete="list"
                  aria-expanded={candidatosDni.length > 0}
                  aria-controls="pacientes-candidatos-dni"
                  helperText={buscandoDni ? 'Buscando por DNI…' : undefined}
                />
                {candidatosDni.length > 0 && !pacienteSeleccionado && (
                  <ul id="pacientes-candidatos-dni" role="listbox" className="menu-panel" aria-label="Pacientes encontrados por DNI"
                    style={{ left: 0, right: 0, top: 'calc(100% - 4px)', listStyle: 'none', margin: 0, maxHeight: 280, overflowY: 'auto' }}>
                    {candidatosDni.map((candidato) => (
                      <li key={candidato.id_paciente} role="option" aria-selected={false}>
                        <button type="button" className="menu-item" onMouseDown={(e) => e.preventDefault()}
                          onClick={() => seleccionarPaciente(candidato)}>
                          <span style={{ flex: 1 }}>{nombrePaciente(candidato)}</span>
                          <span className="codigo text-muted">DNI {candidato.dni ?? 'sin dato'}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
            {pacienteSeleccionado && (
              <p className="text-sm text-muted">
                Paciente seleccionado: {nombrePaciente(pacienteSeleccionado)}
                {pacienteSeleccionado.dni ? ` · DNI ${pacienteSeleccionado.dni}` : ''}
              </p>
            )}
            {!buscandoPacientes && !pacienteSeleccionado && !errorPaciente
              && consultaPacienteResuelta === busquedaPaciente.trim()
              && busquedaPaciente.trim().length >= 2 && candidatosPacientes.length === 0 && (
              <p className="text-sm text-muted">No se encontraron pacientes para esa búsqueda.</p>
            )}
            {!buscandoDni && !pacienteSeleccionado && !errorPaciente
              && consultaDniResuelta === busquedaDni.trim()
              && busquedaDni.trim().length >= 2 && candidatosDni.length === 0 && (
              <p className="text-sm text-muted">No se encontraron pacientes para ese DNI.</p>
            )}
            {cargandoPaciente && <p className="text-sm text-muted">Cargando patologías y genes del paciente…</p>}
          </Card>

          <Card>
            <SectionHeader title="Patologías incluidas" />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
              {patologias.map((patologia) => (
                <Chip key={patologia.id_patologia} style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', color: 'var(--color-text)' }}>
                  {patologia.nombre}
                </Chip>
              ))}
              <div style={{ position: 'relative', display: 'inline-flex' }}>
                <input
                  type="text"
                  placeholder="Buscar patología (mín. 2 caracteres)..."
                  aria-label="Buscar otra patología"
                  onChange={(e) => {
                    const valor = e.target.value;
                    if (valor.length >= 2) filtrarPatologias(valor);
                    else setMostrarPatologias(false);
                  }}
                  onFocus={() => setMostrarPatologias(true)}
                  onBlur={() => setTimeout(() => setMostrarPatologias(false), 200)}
                  style={{ padding: '4px 8px', fontSize: 'var(--text-sm)', border: '1px solid var(--color-input-border)', borderRadius: '4px', minWidth: '280px' }}
                  autoComplete="off"
                />
                {mostrarPatologias && patologiaFiltradas.length > 0 && (
                  <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--color-card-bg)', border: '1px solid var(--color-input-border)', borderRadius: '4px', marginTop: '4px', maxHeight: '200px', overflowY: 'auto', zIndex: 10, boxShadow: 'var(--shadow-card)' }}>
                    {patologiaFiltradas.map((p) => (
                      <button key={p.id_patologia} type="button" onClick={() => agregarPatologia(p)}
                        style={{ width: '100%', padding: '10px 12px', textAlign: 'left', border: 'none', background: 'transparent', fontSize: 'var(--text-sm)', color: 'var(--color-text)', cursor: 'pointer' }}>
                        {p.nombre} <span className="codigo text-muted">({p.id_patologia})</span>
                      </button>
                    ))}
                  </div>
                )}
                {mostrarPatologias && patologiaFiltradas.length === 0 && (
                  <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--color-card-bg)', border: '1px solid var(--color-input-border)', borderRadius: '4px', marginTop: '4px', padding: '12px', textAlign: 'center', color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)', zIndex: 10, boxShadow: 'var(--shadow-card)' }}>
                    No se encontraron patologías
                  </div>
                )}
              </div>
            </div>
            {cargandoGenesPatologia > 0 && <p className="text-sm text-muted">Consultando genes en Apigen…</p>}
          </Card>

          <Card>
            <SectionHeader title="Genes obligatorios por patología" />
            {patologias.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {patologias.map((patologia) => (
                  <div key={patologia.id_patologia} style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' }}>
                    <span style={{ fontWeight: 600, color: 'var(--color-primary)' }}>{patologia.nombre}:</span>
                    {patologia.genes_obligatorios.map((gen) => <Chip key={gen}>{gen}</Chip>)}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <SectionHeader title="Genes adicionales (opcionales)" />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
              {genesAdicionales.map((gen) => (
                <Chip key={gen} removable etiquetaQuitar={`Quitar ${gen}`} onRemove={() => quitarGenAdicional(gen)}>{gen}</Chip>
              ))}
              <div style={{ position: 'relative' }}>
                <input
                  type="text"
                  placeholder="Buscar gen por símbolo"
                  aria-label="Buscar gen adicional por símbolo"
                  value={busquedaGen}
                  onChange={(e) => setBusquedaGen(e.target.value)}
                  style={{ padding: '6px 10px', fontSize: 'var(--text-sm)', border: '1px solid var(--color-input-border)', borderRadius: '6px', minHeight: '44px' }}
                  autoComplete="off"
                />
                {busquedaGen && !buscandoGenes && candidatosGenes.length > 0 && (
                  <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--color-card-bg)', border: '1px solid var(--color-input-border)', borderRadius: '4px', marginTop: '4px', maxHeight: '200px', overflowY: 'auto', zIndex: 10, boxShadow: 'var(--shadow-card)' }}>
                    {candidatosGenes.map((gen) => (
                      <button key={gen} type="button" onClick={() => agregarGenAdicional(gen)}
                        style={{ width: '100%', padding: '10px 12px', textAlign: 'left', border: 'none', background: 'transparent', fontSize: 'var(--text-sm)', color: 'var(--color-text)', cursor: 'pointer' }}>
                        {gen}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
            {buscandoGenes && <p className="text-sm text-muted">Buscando genes en Apigen…</p>}
          </Card>

          <Card>
            <SectionHeader title="Hallazgos secundarios" />
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)' }}>
              <input type="checkbox" checked={solicitaHallazgos} onChange={(e) => setSolicitaHallazgos(e.target.checked)} />
              Solicitar conjunto completo de hallazgos secundarios
            </label>

          </Card>

          <div style={{ display: 'flex', gap: '12px', alignItems: 'center', marginTop: 'var(--space-lg)' }}>
            <Button variant="secondary" type="button" onClick={() => navigate('/medico/estudios')} disabled={guardando}>
              Cancelar
            </Button>
            <Button variant="primary" type="button" onClick={manejarGuardar}
              disabled={guardando || cargandoPaciente || cargandoGenesPatologia > 0 || !pacienteValido || patologias.length === 0}>
              {guardando ? 'Guardando…' : 'Crear estudio'}
            </Button>
          </div>
        </main>
      </div>
    </div>
  );
}
