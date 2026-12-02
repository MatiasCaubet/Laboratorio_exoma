import { useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Chip, Input, SectionHeader, Tag } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { ApiError } from '@/services/api';
import { buscarGenes, genesPorPatologia } from '@/services/estudios';
import { pacientesService } from '@/services/pacientes';
import type { AltaEstudioPayload, PatologiaOut, PatologiaSugerida } from '@/types';

export function AltaEstudio() {
  const navigate = useNavigate();
  const location = useLocation();
  const idInicial = (location.state as { idPaciente?: number } | null)?.idPaciente;
  const [paciente, setPaciente] = useState(idInicial ? String(idInicial) : '');
  const [dni, setDni] = useState('');
  const [patologias, setPatologias] = useState<PatologiaSugerida[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<string[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [patologiaFiltradas, setPatologiaFiltradas] = useState<PatologiaOut[]>([]);
  const [mostrarPatologias, setMostrarPatologias] = useState(false);
  const [pacienteValido, setPacienteValido] = useState(false);
  const [cargandoPaciente, setCargandoPaciente] = useState(false);
  const [cargandoGenesPatologia, setCargandoGenesPatologia] = useState(false);
  const [errorPaciente, setErrorPaciente] = useState<string | null>(null);
  const [busquedaGen, setBusquedaGen] = useState('');
  const [candidatosGenes, setCandidatosGenes] = useState<string[]>([]);
  const [buscandoGenes, setBuscandoGenes] = useState(false);
  const [errorGenes, setErrorGenes] = useState<string | null>(null);
  const solicitudPaciente = useRef(0);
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
    const id = Number(paciente);
    const espera = window.setTimeout(() => {
      setPacienteValido(false);
      setErrorPaciente(null);
      if (!Number.isInteger(id) || id <= 0) {
        setPatologias([]);
        setGenesAdicionales([]);
        setCargandoPaciente(false);
        return;
      }
      setCargandoPaciente(true);
      pacientesService.preconfiguracionEstudio(id)
        .then((resultado) => {
          if (pedido !== solicitudPaciente.current) return;
          setPatologias(resultado.patologias);
          setGenesAdicionales([]);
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

  const cambiarPaciente = (valor: string) => {
    // Invalida la precarga anterior antes del debounce: nunca se combina con el ID del Paciente nuevo.
    ++solicitudPaciente.current;
    setPaciente(valor);
    setPacienteValido(false);
    setCargandoPaciente(Number.isInteger(Number(valor)) && Number(valor) > 0);
    setPatologias([]);
    setGenesAdicionales([]);
    setErrorPaciente(null);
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
    setCargandoGenesPatologia(true);
    setErrorGenes(null);
    try {
      const { genes } = await genesPorPatologia(patologia.id_patologia);
      setPatologias((actuales) => [...actuales, { ...patologia, genes_obligatorios: genes }]);
      setMostrarPatologias(false);
    } catch (e) {
      setErrorGenes(e instanceof ApiError ? e.detail : 'No se pudieron obtener los genes de la patología.');
    } finally {
      setCargandoGenesPatologia(false);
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
    setGuardando(true);
    setMensajeExito(null);
    clearError();
    try {
      const payload: AltaEstudioPayload = {
        id_paciente: Number(paciente),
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
              <Input label="Paciente" required inputMode="numeric" value={paciente}
                onChange={(e) => cambiarPaciente(e.target.value)} />
              <Input label="DNI" value={dni} onChange={(e) => setDni(e.target.value)} />
            </div>
            {cargandoPaciente && <p className="text-sm text-muted">Cargando patologías y genes del paciente…</p>}
          </Card>

          <Card>
            <SectionHeader title="Patologías incluidas" />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
              {patologias.map((patologia) => (
                <Chip key={patologia.id_patologia} style={{ background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', color: 'var(--color-text)' }}>
                  {patologia.nombre}
                  <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '0.625rem' }}>Obligatorio</Tag>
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
            {cargandoGenesPatologia && <p className="text-sm text-muted">Consultando genes en Apigen…</p>}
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
              disabled={guardando || cargandoPaciente || cargandoGenesPatologia || !pacienteValido || patologias.length === 0}>
              {guardando ? 'Guardando…' : 'Crear estudio'}
            </Button>
          </div>
        </main>
      </div>
    </div>
  );
}
