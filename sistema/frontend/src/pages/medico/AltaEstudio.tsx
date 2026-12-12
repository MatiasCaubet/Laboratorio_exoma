// Alta de estudio (D-30/D-32): dos búsquedas independientes por nombre/apellido y DNI, precarga del Paciente,
// Patologías adicionales y Genes adicionales mediante Apigen. La nueva UI usa los primitivos compartidos.
import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

import {
  Alert, Button, Card, Checkbox, Chip, Combobox, PageHeader, SectionHeader, Tag, type OpcionCombobox,
} from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { ApiError } from '@/services/api';
import { buscarGenes, genesPorPatologia } from '@/services/estudios';
import { pacientesService } from '@/services/pacientes';
import { avisarExito } from '@/lib/toast';
import { codigoEstudio } from '@/lib/formato';
import { nombrePaciente } from '@/lib/personas';
import type { AltaEstudioPayload, PacienteResumen, PatologiaOut, PatologiaSugerida } from '@/types';
import { avanzarSolicitud, esSolicitudVigente, fusionarPatologiasPrecargadas } from './altaEstudioUtils';
import { filtrarPatologiasDisponibles } from './altaPacienteUtils';

function opcionPaciente(paciente: PacienteResumen): OpcionCombobox {
  return {
    value: String(paciente.id_paciente),
    label: nombrePaciente(paciente),
    detalle: paciente.dni ? `DNI ${paciente.dni}` : undefined,
  };
}

export function AltaEstudio() {
  const navigate = useNavigate();
  const location = useLocation();
  const estadoInicial = location.state as { idPaciente?: number; paciente?: PacienteResumen } | null;
  const idInicial = estadoInicial?.idPaciente;
  const pacienteInicial = estadoInicial?.paciente ?? null;

  const [paciente, setPaciente] = useState<number | null>(idInicial ?? null);
  const [pacienteSeleccionado, setPacienteSeleccionado] = useState<PacienteResumen | null>(pacienteInicial);
  const [busquedaPaciente, setBusquedaPaciente] = useState(pacienteInicial ? nombrePaciente(pacienteInicial) : '');
  const [candidatosPacientes, setCandidatosPacientes] = useState<PacienteResumen[]>([]);
  const [buscandoPacientes, setBuscandoPacientes] = useState(false);
  const [consultaPacienteResuelta, setConsultaPacienteResuelta] = useState('');
  const [busquedaDni, setBusquedaDni] = useState(pacienteInicial?.dni ?? '');
  const [candidatosDni, setCandidatosDni] = useState<PacienteResumen[]>([]);
  const [buscandoDni, setBuscandoDni] = useState(false);
  const [consultaDniResuelta, setConsultaDniResuelta] = useState('');

  const [patologias, setPatologias] = useState<PatologiaSugerida[]>([]);
  const [precargadas, setPrecargadas] = useState<number[]>([]);
  const [genesAdicionales, setGenesAdicionales] = useState<string[]>([]);
  const [solicitaHallazgos, setSolicitaHallazgos] = useState(false);
  const [patologiasDisponibles, setPatologiasDisponibles] = useState<PatologiaOut[]>([]);
  const [pacienteValido, setPacienteValido] = useState(false);
  const [cargandoPaciente, setCargandoPaciente] = useState(false);
  const [cargandoGenesPatologia, setCargandoGenesPatologia] = useState(0);
  const [errorPaciente, setErrorPaciente] = useState<string | null>(null);
  const [busquedaGen, setBusquedaGen] = useState('');
  const [candidatosGenes, setCandidatosGenes] = useState<string[]>([]);
  const [buscandoGenes, setBuscandoGenes] = useState(false);
  const [errorGenes, setErrorGenes] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  const solicitudPaciente = useRef(0);
  const solicitudBusquedaPaciente = useRef(0);
  const solicitudDni = useRef(0);
  const solicitudGenes = useRef(0);

  const { darAltaEstudio, listarPatologias, error, clearError } = useEstudios();

  useEffect(() => {
    listarPatologias().then((data) => {
      if (data) setPatologiasDisponibles(data);
    });
  }, [listarPatologias]);

  // Las Patologías del Paciente se precargan sin repetir CDSS; sus Genes se obtienen con Apigen en Alta Estudio.
  // Las respuestas viejas se descartan.
  useEffect(() => {
    const pedido = ++solicitudPaciente.current;
    const id = paciente;
    const espera = window.setTimeout(() => {
      setPacienteValido(false);
      setErrorPaciente(null);
      if (id === null || !Number.isInteger(id) || id <= 0) {
        setPatologias([]);
        setPrecargadas([]);
        setGenesAdicionales([]);
        setCargandoPaciente(false);
        return;
      }
      setCargandoPaciente(true);
      pacientesService.preconfiguracionEstudio(id)
        .then((resultado) => {
          if (pedido !== solicitudPaciente.current) return;
          setPatologias((actuales) => fusionarPatologiasPrecargadas(resultado.patologias, actuales));
          setPrecargadas(resultado.patologias.map((p) => p.id_patologia));
          setPacienteValido(true);
        })
        .catch((e) => {
          if (pedido !== solicitudPaciente.current) return;
          setPatologias([]);
          setPrecargadas([]);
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
    ++solicitudPaciente.current;
    setPaciente(id);
    setPacienteValido(false);
    setCargandoPaciente(id !== null && id > 0);
    setPatologias([]);
    setPrecargadas([]);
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

  const elegirPaciente = (valor: string) => {
    if (!valor) {
      setPacienteSeleccionado(null);
      setBusquedaPaciente('');
      setBusquedaDni('');
      cambiarPaciente(null);
      return;
    }
    const elegido = [...candidatosPacientes, ...candidatosDni, pacienteSeleccionado]
      .find((p) => p?.id_paciente === Number(valor));
    if (elegido) seleccionarPaciente(elegido);
  };

  const agregarPatologia = async (valor: string) => {
    const patologia = patologiasDisponibles.find((p) => String(p.id_patologia) === valor);
    if (!patologia || patologias.some((p) => p.id_patologia === patologia.id_patologia)) return;
    const pacienteVigente = solicitudPaciente.current;
    setCargandoGenesPatologia((cantidad) => cantidad + 1);
    setErrorGenes(null);
    try {
      const { genes } = await genesPorPatologia(patologia.id_patologia);
      if (pacienteVigente !== solicitudPaciente.current) return;
      setPatologias((actuales) => actuales.some((p) => p.id_patologia === patologia.id_patologia)
        ? actuales
        : [...actuales, { ...patologia, genes_obligatorios: genes }]);
    } catch (e) {
      if (pacienteVigente === solicitudPaciente.current) {
        setErrorGenes(e instanceof ApiError ? e.detail : 'No se pudieron obtener los genes de la patología.');
      }
    } finally {
      setCargandoGenesPatologia((cantidad) => Math.max(0, cantidad - 1));
    }
  };

  const agregarGenAdicional = (gen: string) => {
    if (gen && !genesAdicionales.includes(gen)) {
      setGenesAdicionales((actuales) => [...actuales, gen]);
    }
    setBusquedaGen('');
    setCandidatosGenes([]);
  };

  const quitarGenAdicional = (gen: string) => {
    setGenesAdicionales((actuales) => actuales.filter((g) => g !== gen));
  };

  const opcionesPaciente = useMemo(() => {
    const opciones = candidatosPacientes.map(opcionPaciente);
    if (pacienteSeleccionado && !opciones.some((o) => o.value === String(pacienteSeleccionado.id_paciente))) {
      opciones.unshift(opcionPaciente(pacienteSeleccionado));
    }
    return opciones;
  }, [candidatosPacientes, pacienteSeleccionado]);

  const opcionesDni = useMemo(() => {
    const opciones = candidatosDni.map(opcionPaciente);
    if (pacienteSeleccionado && !opciones.some((o) => o.value === String(pacienteSeleccionado.id_paciente))) {
      opciones.unshift(opcionPaciente(pacienteSeleccionado));
    }
    return opciones;
  }, [candidatosDni, pacienteSeleccionado]);

  const opcionesPatologia: OpcionCombobox[] = filtrarPatologiasDisponibles(
    patologiasDisponibles, patologias.map((p) => p.id_patologia),
  ).map((p) => ({ value: String(p.id_patologia), label: p.nombre }));

  const opcionesGenes: OpcionCombobox[] = candidatosGenes.map((gen) => ({ value: gen, label: gen }));

  const motivoDeshabilitado = !paciente
    ? 'Elegí un paciente para continuar.'
    : cargandoPaciente || cargandoGenesPatologia > 0
      ? 'Esperá a que terminen de cargarse las patologías y genes.'
      : !pacienteValido
        ? 'No se pudieron cargar los datos del paciente elegido.'
        : patologias.length === 0
          ? 'Agregá al menos una patología.'
          : null;

  const manejarGuardar = async (e: FormEvent) => {
    e.preventDefault();
    if (paciente === null || !pacienteValido) {
      setErrorPaciente('Buscá y seleccioná un paciente antes de crear el estudio.');
      return;
    }
    if (motivoDeshabilitado) return;
    setGuardando(true);
    clearError();
    try {
      const payload: AltaEstudioPayload = {
        id_paciente: paciente,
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
      {errorPaciente && <Alert variant="danger">{errorPaciente}</Alert>}
      {errorGenes && <Alert variant="danger">{errorGenes}</Alert>}

      <Card>
        <SectionHeader title="1. Paciente" />
        <div className="grid gap-4 sm:grid-cols-2">
          <Combobox
            label="Buscar por nombre o apellido"
            options={opcionesPaciente}
            value={pacienteSeleccionado ? String(pacienteSeleccionado.id_paciente) : ''}
            onChange={elegirPaciente}
            onBuscar={escribirPaciente}
            cargando={buscandoPacientes}
            placeholder="Nombre, apellido o ambos"
            buscarPlaceholder="Nombre, apellido o ambos"
            vacio={consultaPacienteResuelta === busquedaPaciente.trim() && busquedaPaciente.trim().length >= 2
              ? 'No encontramos pacientes con ese dato entre los tuyos.'
              : 'Escribí al menos 2 letras para buscar.'}
          />
          <Combobox
            label="Buscar por DNI"
            options={opcionesDni}
            value={pacienteSeleccionado ? String(pacienteSeleccionado.id_paciente) : ''}
            onChange={elegirPaciente}
            onBuscar={escribirDni}
            cargando={buscandoDni}
            placeholder="DNI del paciente"
            buscarPlaceholder="DNI del paciente"
            vacio={consultaDniResuelta === busquedaDni.trim() && busquedaDni.trim().length >= 2
              ? 'No encontramos pacientes con ese DNI entre los tuyos.'
              : 'Escribí al menos 2 números para buscar.'}
          />
        </div>
        {pacienteSeleccionado && (
          <p className="mb-0 mt-3 text-sm text-muted-foreground">
            Paciente seleccionado: {nombrePaciente(pacienteSeleccionado)}
            {pacienteSeleccionado.dni ? ` · DNI ${pacienteSeleccionado.dni}` : ''}
          </p>
        )}
        {cargandoPaciente && <p className="mb-0 mt-3 text-sm text-muted-foreground">Cargando patologías y genes del paciente…</p>}
      </Card>

      <Card>
        <SectionHeader title="2. Patologías y genes obligatorios" />
        {patologias.length === 0 ? (
          <p className="m-0 mb-3 text-sm text-muted-foreground">
            {paciente ? 'El paciente no tiene patologías registradas; agregá al menos una.' : 'Elegí un paciente para ver sus patologías.'}
          </p>
        ) : (
          <ul className="m-0 mb-4 flex list-none flex-col gap-3 p-0">
            {patologias.map((p) => (
              <li key={p.id_patologia} className="rounded-lg border border-border p-3">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="font-medium">{p.nombre}</span>
                  {precargadas.includes(p.id_patologia)
                    ? <Tag variant="muted">Del alta del paciente</Tag>
                    : <Tag variant="api">Agregada ahora</Tag>}
                </div>
                <div className="flex flex-wrap gap-1.5" aria-label={`Genes obligatorios de ${p.nombre}`}>
                  {p.genes_obligatorios.length
                    ? p.genes_obligatorios.map((gen) => <Chip key={gen} className="font-mono">{gen}</Chip>)
                    : <span className="text-sm text-muted-foreground">Sin genes informados.</span>}
                </div>
              </li>
            ))}
          </ul>
        )}
        <div className="max-w-xl">
          <Combobox
            label="Agregar patología"
            options={opcionesPatologia}
            value=""
            onChange={(valor) => { if (valor) void agregarPatologia(valor); }}
            placeholder={cargandoGenesPatologia > 0 ? 'Consultando genes…' : 'Buscá una patología del catálogo'}
            disabled={!pacienteValido || cargandoGenesPatologia > 0}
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
                onRemove={() => quitarGenAdicional(gen)}>{gen}</Chip>
            ))}
          </div>
        )}
        <div className="max-w-xl">
          <Combobox
            label="Buscar gen adicional por símbolo"
            options={opcionesGenes}
            value=""
            onChange={agregarGenAdicional}
            onBuscar={(texto) => {
              setBusquedaGen(texto);
              setErrorGenes(null);
            }}
            cargando={buscandoGenes}
            placeholder="Escribí letras o parte del símbolo"
            buscarPlaceholder="Símbolo del gen"
            vacio="No hay genes coincidentes en Apigen."
          />
        </div>
      </Card>

      <Card>
        <SectionHeader title="4. Hallazgos secundarios" />
        <Checkbox
          checked={solicitaHallazgos}
          onChange={setSolicitaHallazgos}
          label="Solicitar el conjunto completo de hallazgos secundarios"
          description="Se solicita para todo el exoma del estudio, no para genes individuales."
        />
      </Card>

      <div className="flex flex-wrap items-center justify-end gap-3">
        {motivoDeshabilitado && <p className="m-0 mr-auto text-sm text-muted-foreground">{motivoDeshabilitado}</p>}
        <Button variant="ghost" type="button" onClick={() => navigate('/medico/estudios')} disabled={guardando}>
          Cancelar
        </Button>
        <Button variant="primary" size="lg" type="submit" isLoading={guardando} disabled={Boolean(motivoDeshabilitado)}>
          Crear estudio
        </Button>
      </div>
    </form>
  );
}
