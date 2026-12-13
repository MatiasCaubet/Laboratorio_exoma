// Cupones del Gerente médico (D-19): crear un lote y asignar unidades a un médico. Validación con mensajes claros (falta
// el médico, más unidades por médico que las creadas), confirmación antes de crear y asignar, diálogo accesible y
// avisos de resultado (Nielsen N1, N5, N9).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Alert, Button, Card, Combobox, Input, Modal, PageHeader, Paginador, SectionHeader, Skeleton, Table, Tag, useConfirmar } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import { api } from '@/services/api';
import { avisarExito } from '@/lib/toast';
import type { Cupon } from '@/types';
import { DetalleCupon, EstadoCupon, VigenciaCupon } from '@/components/cupones/DetalleCupon';
import { formatearFechaCupon } from '@/components/cupones/estadoCupon';

interface UsuarioMedico {
  id_usuario: number;
  nombre_completo?: string;
  login?: string;
}

interface FormCrear { cantidad: string; porcentaje: string; medico: string; porMedico: string }
const FORM_INICIAL: FormCrear = { cantidad: '1', porcentaje: '10', medico: '', porMedico: '1' };
const MAX_CUPONES_POR_LOTE = 100;

export function Cupones() {
  const { user } = useAuth();
  const { crearCuponesGerencia, listarCuponesGerente, asignarCuponAMedico, error, errorDetalleProveedor } = useGestionEconomica();
  const confirmar = useConfirmar();

  const [cupones, setCupones] = useState<Cupon[] | null>(null);
  const [totalCupones, setTotalCupones] = useState(0);
  const [medicos, setMedicos] = useState<Array<{ value: string; label: string }>>([]);
  const [errorMedicos, setErrorMedicos] = useState<string | null>(null);
  const [form, setForm] = useState<FormCrear>(FORM_INICIAL);
  const [errores, setErrores] = useState<Partial<Record<keyof FormCrear, string>>>({});
  const [creando, setCreando] = useState(false);
  const [asignando, setAsignando] = useState<Cupon | null>(null);
  const [medicoAsignar, setMedicoAsignar] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [detalle, setDetalle] = useState<Cupon | null>(null);
  const [paginaActual, setPaginaActual] = useState(1);
  const POR_PAGINA = 20;
  const [filtroEstado, setFiltroEstado] = useState<string | undefined>(undefined);
  const [cuponesNuevos, setCuponesNuevos] = useState<Set<string>>(new Set());

  const cargarCupones = useCallback(async () => {
    const r = await listarCuponesGerente(paginaActual, POR_PAGINA, filtroEstado);
    setCupones(r ? r.items : []);
    setTotalCupones(r ? r.count : 0);
  }, [listarCuponesGerente, paginaActual, POR_PAGINA, filtroEstado]);

  useEffect(() => {
    listarCuponesGerente(paginaActual, POR_PAGINA, filtroEstado).then((r) => {
      setCupones(r ? r.items : []);
      setTotalCupones(r ? r.count : 0);
    });
    api.get<UsuarioMedico[] | { items: UsuarioMedico[] }>('/usuarios/medicos')
      .then((data) => {
        const lista = Array.isArray(data) ? data : data.items ?? [];
        setMedicos(lista.map((m) => ({ value: String(m.id_usuario), label: m.nombre_completo || m.login || 'Médico sin nombre' })));
      })
      .catch(() => setErrorMedicos('No se pudo cargar la lista de médicos. Recargá la página para intentar de nuevo.'));
  }, [listarCuponesGerente, paginaActual, POR_PAGINA, filtroEstado]);

  const nombreMedico = (id: string) => medicos.find((m) => m.value === id)?.label ?? 'el médico elegido';
  const editar = (campo: keyof FormCrear, valor: string) => {
    setForm((f) => ({ ...f, [campo]: valor }));
    setErrores((e) => ({ ...e, [campo]: undefined }));
  };

  const validar = () => {
    const e: Partial<Record<keyof FormCrear, string>> = {};
    const cantidad = Number(form.cantidad);
    const porcentaje = Number(form.porcentaje);
    const porMedico = Number(form.porMedico);
    if (!Number.isSafeInteger(cantidad) || cantidad < 1 || cantidad > MAX_CUPONES_POR_LOTE) {
      e.cantidad = `La cantidad va de 1 a ${MAX_CUPONES_POR_LOTE} cupones.`;
    }
    if (!Number.isInteger(porcentaje) || porcentaje < 1 || porcentaje > 100) {
      e.porcentaje = 'El descuento va de 1 a 100 %.';
    }
    if (!form.medico) e.medico = 'Elegí a qué médico asignarlos.';
    if (!Number.isSafeInteger(porMedico) || porMedico < 1 || porMedico > MAX_CUPONES_POR_LOTE) {
      e.porMedico = `La cantidad va de 1 a ${MAX_CUPONES_POR_LOTE} cupones.`;
    }
    else if (porMedico > cantidad) {
      e.porMedico = `No puede superar la cantidad creada (${form.cantidad}).`;
    }
    setErrores(e);
    return Object.keys(e).length === 0;
  };

  const crear = async (ev: FormEvent) => {
    ev.preventDefault();
    if (!validar()) return;
    const cantidad = Number(form.cantidad);
    const porMedico = Number(form.porMedico);
    const ok = await confirmar({
      titulo: `¿Crear ${cantidad} cupón${cantidad === 1 ? '' : 'es'} del ${form.porcentaje} %?`,
      descripcion: `${porMedico} se asigna${porMedico === 1 ? '' : 'n'} a ${nombreMedico(form.medico)}. Cada cupón se usa una sola vez; la vigencia se informa en el listado.`,
      confirmar: 'Crear cupones',
    });
    if (!ok) return;
    setCreando(true);
    try {
      const lote = await crearCuponesGerencia({ gerente_id: String(user?.id_usuario), cantidad, porcentaje_descuento: Number(form.porcentaje) });
      if (!lote) return;
      let asignados = 0;
      for (const cupon of lote.cupones.slice(0, porMedico)) {
        const r = await asignarCuponAMedico(cupon.codigo, { gerente_id: String(user?.id_usuario), medico_id: form.medico });
        if (!r) break;
        asignados += 1;
      }
      avisarExito(`${lote.cupones.length} cupones creados`, `${asignados} asignado${asignados === 1 ? '' : 's'} a ${nombreMedico(form.medico)}.`);
      setForm(FORM_INICIAL);
      const codigosNuevos = new Set(lote.cupones.map((c) => c.codigo));
      setCuponesNuevos(codigosNuevos);
      setPaginaActual(1);
      await cargarCupones();
    } finally {
      setCreando(false);
    }
  };

  const asignar = async (ev: FormEvent) => {
    ev.preventDefault();
    if (!asignando || !medicoAsignar) return;
    setEnviando(true);
    try {
      const r = await asignarCuponAMedico(asignando.codigo, { gerente_id: String(user?.id_usuario), medico_id: medicoAsignar });
      if (r) {
        avisarExito(`Cupón ${asignando.codigo} asignado`, nombreMedico(medicoAsignar));
        setAsignando(null);
        await cargarCupones();
      }
    } finally {
      setEnviando(false);
    }
  };

  const cambiarPagina = (pagina: number) => setPaginaActual(pagina);

  const cambiarFiltroEstado = (estado: string) => {
    setFiltroEstado(estado === 'todos' ? undefined : estado);
    setPaginaActual(1);
  };

  const mensajeError = errorDetalleProveedor || error;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Cupones" description="Creá cupones de descuento y asignalos a los médicos, que los entregan a sus pacientes." />

      {mensajeError && <Alert variant="danger">{mensajeError}</Alert>}
      {errorMedicos && <Alert variant="warn">{errorMedicos}</Alert>}

      <Card>
        <SectionHeader title="Crear cupones" subtitle="Cada cupón se puede usar una sola vez, al pagar un estudio; la vigencia figura en el listado." />
        <form onSubmit={crear} className="flex flex-col gap-4" noValidate>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Input label="Cantidad de cupones" type="number" min={1} required value={form.cantidad}
              onChange={(e) => editar('cantidad', e.target.value)} error={errores.cantidad} />
            <Input label="Descuento (%)" type="number" min={1} max={100} required value={form.porcentaje}
              onChange={(e) => editar('porcentaje', e.target.value)} error={errores.porcentaje} />
            <Combobox label="Médico" required options={medicos} value={form.medico} onChange={(v) => editar('medico', v)}
              placeholder="Buscá al médico" vacio="No encontramos ese médico." error={errores.medico} disabled={Boolean(errorMedicos)} />
            <Input label="Cupones para ese médico" type="number" min={1} required value={form.porMedico}
              onChange={(e) => editar('porMedico', e.target.value)} error={errores.porMedico} />
          </div>
          <div className="flex justify-end">
            <Button variant="primary" type="submit" isLoading={creando}>Crear cupones</Button>
          </div>
        </form>
      </Card>

      <Card className="p-0">
        <div className="px-4 pt-4 pb-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <SectionHeader title="Cupones creados" />
          <div className="flex flex-col sm:flex-row gap-2 items-end">
            <label className="text-sm text-muted-foreground">Estado</label>
            <Combobox
              value={filtroEstado ?? 'todos'}
              onChange={cambiarFiltroEstado}
              options={[
                { value: 'todos', label: 'Todos' },
                { value: 'disponible', label: 'Disponible' },
                { value: 'medico', label: 'Asignado a médico' },
                { value: 'paciente', label: 'Asignado a paciente' },
                { value: 'usado', label: 'Usado' },
              ]}
              placeholder="Filtrar por estado"
            />
          </div>
        </div>
        {cupones === null ? <div className="p-4"><Skeleton etiqueta="Cargando cupones" /></div> : (
          <>
            <Table<Cupon>
              columns={[
                {
                  key: 'codigo',
                  header: 'Cupón',
                  render: (c) => (
                    <span className="flex items-center gap-1.5">
                      <span className="font-mono">{c.codigo}</span>
                      {cuponesNuevos.has(c.codigo) && <Tag variant="default" size="sm">Nuevo</Tag>}
                    </span>
                  ),
                },
                { key: 'porcentaje', header: 'Descuento', render: (c) => `${c.porcentaje_descuento}%` },
                { key: 'medico', header: 'Médico asignado', render: (c) => c.medico_nombre || (c.id_medico ? 'Médico asignado' : '—') },
                { key: 'paciente', header: 'Paciente', render: (c) => (c.id_paciente ? c.paciente_nombre || 'Asignado' : '—') },
                { key: 'estado', header: 'Estado', render: (c) => <EstadoCupon estado={c.estado} /> },
                { key: 'vigencia', header: 'Vigencia', render: (c) => <VigenciaCupon cupon={c} /> },
                { key: 'creado', header: 'Creado', render: (c) => c.fecha_creacion ? formatearFechaCupon(c.fecha_creacion) : '—' },
                {
                  key: 'acciones', header: 'Acciones', render: (c) => c.estado === 'disponible'
                    ? <Button size="sm" onClick={() => { setAsignando(c); setMedicoAsignar(''); }}>Asignar a médico</Button>
                    : <Button size="sm" variant="ghost" onClick={() => setDetalle(c)}>Ver detalle</Button>,
                },
              ]}
              data={cupones}
              keyExtractor={(c) => String(c.id_cupon || c.codigo)}
              emptyMessage="Todavía no creaste cupones"
            />
            <Paginador
              pagina={paginaActual}
              total={totalCupones}
              tamanio={POR_PAGINA}
              unidad="cupones"
              onCambiar={cambiarPagina}
            />
          </>
        )}
      </Card>

      <DetalleCupon cupon={detalle} onClose={() => setDetalle(null)} />

      <Modal isOpen={asignando !== null} onClose={() => setAsignando(null)} title={`Asignar el cupón ${asignando?.codigo ?? ''}`}
        description="El médico lo va a poder entregar a uno de sus pacientes.">
        <form onSubmit={asignar} className="flex flex-col gap-4">
          <Combobox label="Médico" required options={medicos} value={medicoAsignar} onChange={setMedicoAsignar}
            placeholder="Buscá al médico" vacio="No encontramos ese médico." disabled={Boolean(errorMedicos)} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" type="button" onClick={() => setAsignando(null)}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={enviando} disabled={!medicoAsignar}>Asignar</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
