// Cupones del Médico tratante (D-19): asignar a un Paciente uno de los cupones que le entregó el Gerente médico.
// La asignación no se puede deshacer (un cupón por Paciente): se confirma y se avisa el resultado (Nielsen N1, N5).
import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { Alert, Button, Card, Combobox, Modal, PageHeader, Skeleton, Table, useConfirmar } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import { asignarCuponAPaciente } from '@/services/gestionEconomica';
import { pacientesService } from '@/services/pacientes';
import { ApiError } from '@/services/api';
import { avisarExito } from '@/lib/toast';
import { codigoEstudio } from '@/lib/formato';
import { nombrePaciente } from '@/lib/personas';
import type { Cupon, PacienteResumen } from '@/types';
import { DetalleCupon, EstadoCupon, VigenciaCupon } from '@/components/cupones/DetalleCupon';

export function Cupones() {
  const { user } = useAuth();
  const { listarCuponesMedico, error } = useGestionEconomica();
  const confirmar = useConfirmar();

  const [cupones, setCupones] = useState<Cupon[] | null>(null);
  const [pacientes, setPacientes] = useState<PacienteResumen[]>([]);
  const [errorPacientes, setErrorPacientes] = useState<string | null>(null);
  const [cupon, setCupon] = useState<Cupon | null>(null);
  const [detalle, setDetalle] = useState<Cupon | null>(null);
  const [pacienteElegido, setPacienteElegido] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [errorAsignar, setErrorAsignar] = useState<string | null>(null);

  const cargarCupones = useCallback(async () => {
    const result = await listarCuponesMedico(1, 50);
    setCupones(result ? result.items : []);
  }, [listarCuponesMedico]);

  useEffect(() => {
    listarCuponesMedico(1, 50).then((r) => setCupones(r ? r.items : []));
    // D-32: propios por id_medico_alta o con Estudios del Médico, para el buscador y la tabla.
    pacientesService.buscar('')
      .then(setPacientes)
      .catch((e) => setErrorPacientes(e instanceof ApiError ? e.detail : 'No se pudieron cargar tus pacientes.'));
  }, [listarCuponesMedico]);

  const nombreDe = useMemo(() => {
    const porId = new Map(pacientes.map((p) => [p.id_paciente, p]));
    return (c: Cupon) => {
      if (!c.id_paciente) return '—';
      const p = porId.get(c.id_paciente);
      return p ? nombrePaciente(p) : c.paciente_nombre || 'Paciente asignado';
    };
  }, [pacientes]);

  const abrirAsignar = (c: Cupon) => {
    setCupon(c);
    setPacienteElegido('');
    setErrorAsignar(null);
  };

  const asignar = async (e: FormEvent) => {
    e.preventDefault();
    if (!cupon || !pacienteElegido || enviando) return;
    const paciente = pacientes.find((p) => String(p.id_paciente) === pacienteElegido);
    const ok = await confirmar({
      titulo: `¿Asignar el cupón ${cupon.codigo}?`,
      descripcion: `Queda asignado a ${nombrePaciente(paciente)} con ${cupon.porcentaje_descuento}% de descuento. No se puede deshacer y cada paciente puede tener un solo cupón.`,
      confirmar: 'Asignar cupón',
    });
    if (!ok) return;
    setEnviando(true);
    setErrorAsignar(null);
    try {
      await asignarCuponAPaciente(cupon.codigo, { medico_id: String(user?.id_usuario), paciente_id: pacienteElegido });
      avisarExito(`Cupón ${cupon.codigo} asignado`, nombrePaciente(paciente));
      setCupon(null);
      await cargarCupones();
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : err instanceof Error ? err.message : 'No se pudo asignar el cupón.';
      setErrorAsignar(msg);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Cupones"
        description="Asigná a tus pacientes los cupones de descuento que te entregó el gerente médico. Cada paciente puede recibir un solo cupón."
      />

      {error && <Alert variant="danger">{error}</Alert>}
      {errorPacientes && <Alert variant="warn">{errorPacientes} Igual podés ver tus cupones.</Alert>}

      <Card className="p-0">
        {cupones === null ? (
          <div className="p-4"><Skeleton etiqueta="Cargando cupones" lineas={4} /></div>
        ) : (
          <Table<Cupon>
            columns={[
              { key: 'codigo', header: 'Cupón', render: (c) => <span className="font-mono">{c.codigo}</span> },
              { key: 'porcentaje', header: 'Descuento', render: (c) => `${c.porcentaje_descuento}%` },
              { key: 'paciente', header: 'Paciente', render: (c) => nombreDe(c) },
              { key: 'estudio', header: 'Aplicado en', render: (c) => (c.id_estudio_uso ? <span className="font-mono">{codigoEstudio(c.id_estudio_uso)}</span> : '—') },
              { key: 'estado', header: 'Estado', render: (c) => <EstadoCupon estado={c.estado} /> },
              { key: 'vigencia', header: 'Vigencia', render: (c) => <VigenciaCupon cupon={c} /> },
              {
                key: 'acciones', header: 'Acciones', render: (c) =>
                  c.estado === 'disponible' || c.estado === 'medico'
                    ? <Button size="sm" variant="primary" onClick={() => abrirAsignar(c)}>Asignar a paciente</Button>
                    : <Button size="sm" onClick={() => setDetalle(c)}>Ver detalle</Button>,
              },
            ]}
            data={cupones}
            keyExtractor={(c) => String(c.id_cupon || c.codigo)}
            emptyMessage="Todavía no tenés cupones"
          />
        )}
      </Card>

      <DetalleCupon cupon={detalle} onClose={() => setDetalle(null)} paciente={detalle ? nombreDe(detalle) : undefined} />

      <Modal isOpen={cupon !== null} onClose={() => setCupon(null)} title={`Asignar el cupón ${cupon?.codigo ?? ''}`}
        description={cupon ? `${cupon.porcentaje_descuento}% de descuento sobre el estudio del paciente.` : undefined}>
        <form onSubmit={asignar} className="flex flex-col gap-4">
          <Combobox
            label="Paciente"
            required
            options={pacientes.map((p) => ({ value: String(p.id_paciente), label: nombrePaciente(p), detalle: p.dni ? `DNI ${p.dni}` : undefined }))}
            value={pacienteElegido}
            onChange={setPacienteElegido}
            placeholder="Buscá por apellido, nombre o DNI"
            vacio="No encontramos pacientes con ese dato entre los tuyos."
            disabled={enviando}
          />
          {errorAsignar && <Alert variant="danger">{errorAsignar}</Alert>}
          <div className="flex justify-end gap-2">
            <Button variant="ghost" type="button" onClick={() => setCupon(null)} disabled={enviando}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={enviando} disabled={!pacienteElegido}>Asignar</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
