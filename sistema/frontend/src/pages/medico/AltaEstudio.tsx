// Alta de estudio (D-30): el Paciente se elige por nombre o DNI (no por su número interno), las Patologías del alta
// del Paciente se precargan con sus Genes, y se pueden sumar Patologías y Genes adicionales con búsqueda. Al crear,
// se avisa y se abre el detalle del estudio (Nielsen N1, N5, N6; Mandel 2).
import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Checkbox, Chip, Combobox, PageHeader, SectionHeader, Tag, type OpcionCombobox } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { useDebounce } from '@/hooks/useDebounce';
import { ApiError } from '@/services/api';
import { buscarGenes, genesPorPatologia } from '@/services/estudios';
import { pacientesService } from '@/services/pacientes';
import { avisarExito } from '@/lib/toast';
import { codigoEstudio } from '@/lib/formato';
import { nombrePaciente } from '@/lib/personas';
import type { AltaEstudioPayload, PacienteResumen, PatologiaOut, PatologiaSugerida } from '@/types';

interface EstadoNavegacion { idPaciente?: number; nombrePaciente?: string }

export function AltaEstudio() {
  const navigate = useNavigate();
  const location = useLocation();
  const inicial = (location.state as EstadoNavegacion | null) ?? {};
  const [paciente, setPaciente] = useState(inicial.idPaciente ? String(inicial.idPaciente) : '');
  const [busquedaPaciente, setBusquedaPaciente] = useState('');
  const textoPaciente = useDebounce(busquedaPaciente);
  const [encontrados, setEncontrados] = useState<PacienteResumen[]>([]);
  const [buscandoPacientes, setBuscandoPacientes] = useState(true);

  const [patologias, setPatologias] = useState<PatologiaSugerida[]>([]);
  const [precargadas, setPrecargadas] = useState<number[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<string[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [pacienteValido, setPacienteValido] = useState(false);
  const [cargandoPaciente, setCargandoPaciente] = useState(Boolean(inicial.idPaciente));
  const [cargandoGenesPatologia, setCargandoGenesPatologia] = useState(false);
  const [errorPaciente, setErrorPaciente] = useState<string | null>(null);
  const [busquedaGen, setBusquedaGen] = useState('');
  const textoGen = useDebounce(busquedaGen);
  const [candidatosGenes, setCandidatosGenes] = useState<string[]>([]);
  const [buscandoGenes, setBuscandoGenes] = useState(false);
  const [errorGenes, setErrorGenes] = useState<string | null>(null);
  const solicitudPaciente = useRef(0);

  const { darAltaEstudio, listarPatologias, error, clearError } = useEstudios();
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    listarPatologias().then((data) => { if (data) setPatologiasDisponibles(data); });
  }, [listarPatologias]);

  // Búsqueda de Pacientes por DNI, nombre o apellido (alcance del Médico tratante: los de sus Estudios).
  useEffect(() => {
    let activo = true;
    pacientesService.buscar(textoPaciente)
      .then((r) => { if (activo) setEncontrados(r); })
      .catch(() => { if (activo) setEncontrados([]); })
      .finally(() => { if (activo) setBuscandoPacientes(false); });
    return () => { activo = false; };
  }, [textoPaciente]);

  // Precarga D-30: Patologías y Genes registrados en el alta del Paciente. El reinicio del formulario lo hace
  // `elegirPaciente`; acá solo se consulta.
  useEffect(() => {
    const pedido = ++solicitudPaciente.current;
    const id = Number(paciente);
    if (!Number.isInteger(id) || id <= 0) return;
    pacientesService.preconfiguracionEstudio(id)
      .then((resultado) => {
        if (pedido !== solicitudPaciente.current) return;
        setPatologias(resultado.patologias);
        setPrecargadas(resultado.patologias.map((p) => p.id_patologia));
        setPacienteValido(true);
      })
      .catch((e) => {
        if (pedido !== solicitudPaciente.current) return;
        setErrorPaciente(e instanceof ApiError ? e.detail : 'No se pudieron cargar las patologías del paciente.');
      })
      .finally(() => {
        if (pedido === solicitudPaciente.current) setCargandoPaciente(false);
      });
  }, [paciente]);

  useEffect(() => {
    const consulta = textoGen.trim();
    if (!consulta) return undefined;
    let activo = true;
    buscarGenes(consulta)
      .then((r) => { if (activo) setCandidatosGenes(r.resultados); })
      .catch((e) => {
        if (!activo) return;
        setCandidatosGenes([]);
        setErrorGenes(e instanceof ApiError ? e.detail : 'No se pudo buscar genes. Probá de nuevo en unos segundos.');
      })
      .finally(() => { if (activo) setBuscandoGenes(false); });
    return () => { activo = false; };
  }, [textoGen]);

  const elegirPaciente = (valor: string) => {
    setPaciente(valor);
    setPacienteValido(false);
    setErrorPaciente(null);
    setPatologias([]);
    setPrecargadas([]);
    setGenesAdicionales([]);
    setCargandoPaciente(Boolean(valor));
  };

  const buscarPaciente = (texto: string) => {
    setBusquedaPaciente(texto);
    setBuscandoPacientes(true);
  };

  const buscarGen = (texto: string) => {
    setBusquedaGen(texto);
    setErrorGenes(null);
    if (texto.trim()) setBuscandoGenes(true);
    else setCandidatosGenes([]);
  };

  const opcionesPaciente: OpcionCombobox[] = useMemo(() => {
    const opciones = encontrados.map((p) => ({
      value: String(p.id_paciente), label: nombrePaciente(p), detalle: p.dni ? `DNI ${p.dni}` : undefined,
    }));
    if (inicial.idPaciente && !opciones.some((o) => o.value === String(inicial.idPaciente))) {
      opciones.unshift({ value: String(inicial.idPaciente), label: inicial.nombrePaciente ?? 'Paciente recién dado de alta', detalle: undefined });
    }
    return opciones;
  }, [encontrados, inicial.idPaciente, inicial.nombrePaciente]);

  const opcionesPatologia: OpcionCombobox[] = patologiasDisponibles
    .filter((p) => !patologias.some((x) => x.id_patologia === p.id_patologia))
    .map((p) => ({ value: String(p.id_patologia), label: p.nombre }));

  const agregarPatologia = async (valor: string) => {
    const patologia = patologiasDisponibles.find((p) => String(p.id_patologia) === valor);
    if (!patologia) return;
    setCargandoGenesPatologia(true);
    setErrorGenes(null);
    try {
      const { genes } = await genesPorPatologia(patologia.id_patologia);
      setPatologias((actuales) => [...actuales, { ...patologia, genes_obligatorios: genes }]);
    } catch (e) {
      setErrorGenes(e instanceof ApiError ? e.detail : 'No se pudieron obtener los genes de la patología.');
    } finally {
      setCargandoGenesPatologia(false);
    }
  };

  const agregarGenAdicional = (gen: string) => {
    if (gen && !genesAdicionales.includes(gen)) setGenesAdicionales((actuales) => [...actuales, gen]);
    setBusquedaGen('');
  };

  const motivoDeshabilitado = !paciente
    ? 'Elegí un paciente para continuar.'
    : cargandoPaciente || cargandoGenesPatologia
      ? 'Esperá a que terminen de cargarse las patologías y genes.'
      : !pacienteValido
        ? 'No se pudieron cargar los datos del paciente elegido.'
        : patologias.length === 0
          ? 'Agregá al menos una patología.'
          : null;

  const manejarGuardar = async (e: FormEvent) => {
    e.preventDefault();
    if (motivoDeshabilitado) return;
    setGuardando(true);
    clearError();
    try {
      const payload: AltaEstudioPayload = {
        id_paciente: Number(paciente),
        patologias: patologias.map((p) => p.id_patologia),
        genes_adicionales: genesAdicionales,
        solicita_hallazgos_secundarios: solicitaHallazgos,
      };
      const resultado = await darAltaEstudio(payload);
      if (resultado) {
        avisarExito(`Estudio ${codigoEstudio(resultado.id_estudio)} creado`, `Estado: ${resultado.estado}.`);
        navigate(`/medico/estudios/${resultado.id_estudio}`);
      }
    } catch {
      // El hook ya expone el error.
    } finally {
      setGuardando(false);
    }
  };

  return (
    <form onSubmit={manejarGuardar} className="flex flex-col gap-4" noValidate>
      <PageHeader
        title="Alta de estudio"
        description="Elegí el paciente; sus patologías y genes obligatorios se cargan solos. Podés sumar patologías, genes adicionales y hallazgos secundarios."
        breadcrumbs={[{ label: 'Estudios de mis pacientes', to: '/medico/estudios' }, { label: 'Alta de estudio' }]}
      />

      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <SectionHeader title="1. Paciente" />
        <div className="max-w-xl">
          <Combobox
            label="Paciente"
            required
            options={opcionesPaciente}
            value={paciente}
            onChange={elegirPaciente}
            onBuscar={buscarPaciente}
            cargando={buscandoPacientes}
            placeholder="Buscá por apellido, nombre o DNI"
            buscarPlaceholder="Apellido, nombre o DNI"
            vacio="No encontramos pacientes con ese dato entre los tuyos."
            error={errorPaciente ?? undefined}
            helperText={cargandoPaciente ? 'Cargando patologías y genes del paciente…' : 'Si es un paciente nuevo, primero hacé su alta.'}
          />
        </div>
      </Card>

      <Card>
        <SectionHeader title="2. Patologías y genes obligatorios" />
        {patologias.length === 0 ? (
          <p className="m-0 mb-3 text-sm text-muted-foreground">
            {paciente ? 'El paciente no tiene patologías registradas; agregá al menos una.' : 'Elegí un paciente para ver sus patologías.'}
          </p>
        ) : (
          <ul className="m-0 mb-4 flex list-none flex-col gap-3 p-0">
            {patologias.map((p) => {
              const precargada = precargadas.includes(p.id_patologia);
              return (
                <li key={p.id_patologia} className="rounded-lg border border-border p-3">
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    <span className="font-medium">{p.nombre}</span>
                    {precargada ? <Tag variant="muted">Del alta del paciente</Tag> : <Tag variant="api">Agregada ahora</Tag>}
                    {!precargada && (
                      <Button size="sm" variant="ghost" onClick={() => setPatologias((a) => a.filter((x) => x.id_patologia !== p.id_patologia))}>
                        Quitar
                      </Button>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-1.5" aria-label={`Genes obligatorios de ${p.nombre}`}>
                    {p.genes_obligatorios.length
                      ? p.genes_obligatorios.map((gen) => <Chip key={gen} className="font-mono">{gen}</Chip>)
                      : <span className="text-sm text-muted-foreground">Sin genes informados.</span>}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
        <div className="max-w-xl">
          <Combobox
            label="Agregar patología"
            options={opcionesPatologia}
            value=""
            onChange={(v) => { if (v) void agregarPatologia(v); }}
            placeholder={cargandoGenesPatologia ? 'Consultando genes…' : 'Buscá una patología del catálogo'}
            disabled={!pacienteValido || cargandoGenesPatologia}
            vacio="No hay más patologías para agregar."
          />
        </div>
      </Card>

      <Card>
        <SectionHeader title="3. Genes adicionales (opcional)" />
        {genesAdicionales.length > 0 && (
          <div className="mb-3 flex flex-wrap gap-1.5">
            {genesAdicionales.map((gen) => (
              <Chip key={gen} className="font-mono" removable etiquetaQuitar={`Quitar ${gen}`}
                onRemove={() => setGenesAdicionales((a) => a.filter((g) => g !== gen))}>{gen}</Chip>
            ))}
          </div>
        )}
        <div className="max-w-xl">
          <Combobox
            label="Buscar gen por símbolo"
            options={candidatosGenes.filter((g) => !genesAdicionales.includes(g)).map((g) => ({ value: g, label: g }))}
            value=""
            onChange={agregarGenAdicional}
            onBuscar={buscarGen}
            cargando={buscandoGenes}
            placeholder="Escribí el símbolo, por ejemplo GLA"
            buscarPlaceholder="Símbolo del gen"
            vacio={busquedaGen.trim() ? 'No encontramos genes con ese símbolo.' : 'Escribí al menos una letra.'}
            error={errorGenes ?? undefined}
            disabled={!pacienteValido}
          />
        </div>
      </Card>

      <Card>
        <SectionHeader title="4. Hallazgos secundarios" />
        <Checkbox
          checked={solicitaHallazgos}
          onChange={setSolicitaHallazgos}
          label="Solicitar el conjunto completo de hallazgos secundarios"
          description="Solicita el análisis del conjunto completo de genes de hallazgos secundarios; no se eligen genes individuales."
        />
      </Card>

      <div className="flex flex-wrap items-center justify-end gap-3">
        {motivoDeshabilitado && <span className="text-sm text-muted-foreground" role="status">{motivoDeshabilitado}</span>}
        <Button variant="ghost" onClick={() => navigate('/medico/estudios')} disabled={guardando}>Cancelar</Button>
        <Button variant="primary" size="lg" type="submit" isLoading={guardando} disabled={Boolean(motivoDeshabilitado)}>
          Crear estudio
        </Button>
      </div>
    </form>
  );
}
