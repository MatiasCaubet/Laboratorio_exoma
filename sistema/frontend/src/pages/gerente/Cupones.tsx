// Cupones del Gerente médico (D-19): crear un lote y asignar unidades a un médico. Validación con mensajes claros (falta
// el médico, más unidades por médico que las creadas), confirmación antes de crear y asignar, diálogo accesible y
// avisos de resultado (Nielsen N1, N5, N9).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Alert, Button, Card, Combobox, Input, Modal, PageHeader, SectionHeader, Skeleton, Table, useConfirmar } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import { api } from '@/services/api';
import { avisarExito } from '@/lib/toast';
import type { Cupon } from '@/types';
import { DetalleCupon, EstadoCupon, VigenciaCupon } from '@/components/cupones/DetalleCupon';

interface UsuarioMedico {
  id_usuario: number;
  nombre_completo?: string;
  login?: string;
}

interface FormCrear { cantidad: string; porcentaje: string; medico: string; porMedico: string }
const FORM_INICIAL: FormCrear = { cantidad: '1', porcentaje: '10', medico: '', porMedico: '1' };

export function Cupones() {
  const { user } = useAuth();
  const { crearCuponesGerencia, listarCuponesGerente, asignarCuponAMedico, error, errorDetalleProveedor } = useGestionEconomica();
  const confirmar = useConfirmar();

  const [cupones, setCupones] = useState<Cupon[] | null>(null);
  const [medicos, setMedicos] = useState<Array<{ value: string; label: string }>>([]);
  const [errorMedicos, setErrorMedicos] = useState<string | null>(null);
  const [form, setForm] = useState<FormCrear>(FORM_INICIAL);
  const [errores, setErrores] = useState<Partial<Record<keyof FormCrear, string>>>({});
  const [creando, setCreando] = useState(false);
  const [asignando, setAsignando] = useState<Cupon | null>(null);
  const [medicoAsignar, setMedicoAsignar] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [detalle, setDetalle] = useState<Cupon | null>(null);

  const cargarCupones = useCallback(async () => {
    const r = await listarCuponesGerente(1, 50);
    setCupones(r ? r.items : []);
  }, [listarCuponesGerente]);

  useEffect(() => {
    listarCuponesGerente(1, 50).then((r) => setCupones(r ? r.items : []));
    api.get<UsuarioMedico[] | { items: UsuarioMedico[] }>('/usuarios/medicos')
      .then((data) => {
        const lista = Array.isArray(data) ? data : data.items ?? [];
        setMedicos(lista.map((m) => ({ value: String(m.id_usuario), label: m.nombre_completo || m.login || 'Médico sin nombre' })));
      })
      .catch(() => setErrorMedicos('No se pudo cargar la lista de médicos. Recargá la página para intentar de nuevo.'));
  }, [listarCuponesGerente]);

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
    if (!Number.isInteger(cantidad) || cantidad < 1) e.cantidad = 'Ingresá cuántos cupones crear (1 o más).';
    if (!Number.isInteger(porcentaje) || porcentaje < 1 || porcentaje > 100) e.porcentaje = 'El descuento va de 1 a 100 %.';
    if (!form.medico) e.medico = 'Elegí a qué médico asignarlos.';
    if (!Number.isInteger(porMedico) || porMedico < 1) e.porMedico = 'Asigná al menos 1 cupón.';
    else if (porMedico > cantidad) e.porMedico = `No puede superar la cantidad creada (${form.cantidad}).`;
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
        <div className="px-4 pt-4"><SectionHeader title="Cupones creados" /></div>
        {cupones === null ? <div className="p-4"><Skeleton etiqueta="Cargando cupones" /></div> : (
          <Table<Cupon>
            columns={[
              { key: 'codigo', header: 'Cupón', render: (c) => <span className="font-mono">{c.codigo}</span> },
              { key: 'porcentaje', header: 'Descuento', render: (c) => `${c.porcentaje_descuento}%` },
              { key: 'medico', header: 'Médico asignado', render: (c) => c.medico_nombre || (c.id_medico ? 'Médico asignado' : '—') },
              { key: 'paciente', header: 'Paciente', render: (c) => (c.id_paciente ? c.paciente_nombre || 'Asignado' : '—') },
              { key: 'estado', header: 'Estado', render: (c) => <EstadoCupon estado={c.estado} /> },
              { key: 'vigencia', header: 'Vigencia', render: (c) => <VigenciaCupon cupon={c} /> },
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
