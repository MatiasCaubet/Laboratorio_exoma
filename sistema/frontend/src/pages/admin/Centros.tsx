// Centros de extracción (Administrativo): alta y edición en un diálogo, con el punto del mapa opcional. No hay baja
// porque los turnos ya reservados los referencian. Validación al salir de cada campo y resultado con toast
// (Nielsen N3, N5, N9; Mandel 1 y 3).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { MapPin, Pencil, Plus } from 'lucide-react';
import { Alert, Button, Card, Input, Modal, PageHeader, Paginador, Select, Skeleton, Table, Tag } from '@/components/ui';
import { MapaElegirPunto } from '@/components/extracciones/MapaElegirPunto';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { centrosAdminService } from '@/services/extracciones';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { CentroExtraccion, ProvinciaOut } from '@/types';

interface Formulario {
  nombre: string;
  ubicacion: string;
  id_provincia: string;
  punto: { lat: number; lon: number } | null;
}

type Errores = Partial<Record<'nombre' | 'ubicacion' | 'id_provincia', string>>;

const VACIO: Formulario = { nombre: '', ubicacion: '', id_provincia: '', punto: null };

function validar(f: Formulario): Errores {
  const errores: Errores = {};
  if (!f.nombre.trim()) errores.nombre = 'Escribí el nombre del centro.';
  if (!f.ubicacion.trim()) errores.ubicacion = 'Escribí la dirección del centro.';
  if (!f.id_provincia) errores.id_provincia = 'Elegí la provincia.';
  return errores;
}

export function Centros() {
  const [centros, setCentros] = useState<CentroExtraccion[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [provincias, setProvincias] = useState<ProvinciaOut[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editando, setEditando] = useState<{ id: number | null; form: Formulario } | null>(null);
  const [errores, setErrores] = useState<Errores>({});
  const [errorDialogo, setErrorDialogo] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback((numero: number) => {
    return centrosAdminService.listar(numero)
      .then((p) => {
        setCentros(p.items);
        setTotal(p.count);
        setPagina(numero);
      })
      .catch((e) => setError(e instanceof ApiError ? e.detail : 'No se pudieron cargar los centros.'))
      .finally(() => setCargando(false));
  }, []);

  useEffect(() => {
    void cargar(1);
    centrosAdminService.provincias()
      .then(setProvincias)
      .catch((e) => setError(e instanceof ApiError ? e.detail : 'No se pudieron cargar las provincias.'));
  }, [cargar]);

  const abrir = (centro?: CentroExtraccion) => {
    setErrores({});
    setErrorDialogo(null);
    if (!centro) {
      setEditando({ id: null, form: VACIO });
      return;
    }
    setEditando({
      id: centro.id_centro,
      form: {
        nombre: centro.nombre || centro.ubicacion,
        ubicacion: centro.ubicacion,
        id_provincia: String(centro.id_provincia),
        punto: centro.lat !== null && centro.lon !== null ? { lat: centro.lat, lon: centro.lon } : null,
      },
    });
  };

  const cambiar = <K extends keyof Formulario>(campo: K, valor: Formulario[K]) => {
    setEditando((e) => (e ? { ...e, form: { ...e.form, [campo]: valor } } : e));
    if (campo !== 'punto') setErrores((actual) => ({ ...actual, [campo]: undefined }));
  };

  const guardar = async (ev: FormEvent) => {
    ev.preventDefault();
    if (!editando) return;
    const nuevos = validar(editando.form);
    setErrores(nuevos);
    if (Object.keys(nuevos).length) {
      window.setTimeout(() => document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus(), 0);
      return;
    }
    const { form, id } = editando;
    const datos = {
      nombre: form.nombre.trim(),
      ubicacion: form.ubicacion.trim(),
      id_provincia: Number(form.id_provincia),
      lat: form.punto?.lat ?? null,
      lon: form.punto?.lon ?? null,
    };
    setGuardando(true);
    setErrorDialogo(null);
    try {
      const centro = id === null ? await centrosAdminService.crear(datos) : await centrosAdminService.editar(id, datos);
      avisarExito(id === null ? `Centro «${centro.nombre}» dado de alta.` : `Centro «${centro.nombre}» actualizado.`);
      setEditando(null);
      await cargar(id === null ? 1 : pagina);
    } catch (e) {
      setErrorDialogo(e instanceof ApiError ? e.detail : 'No se pudo guardar el centro.');
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Centros de extracción"
        description="Los centros donde los pacientes se extraen la muestra. El paciente los ve al sacar el turno y el transportista los recorre en su provincia."
        actions={<Button variant="primary" onClick={() => abrir()} disabled={provincias.length === 0}><Plus aria-hidden="true" /> Nuevo centro</Button>}
      />

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <Card className="p-0">
        {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando centros" /></div> : (
          <Table<CentroExtraccion>
            columns={[
              { key: 'nombre', header: 'Nombre', render: (c) => c.nombre || c.ubicacion },
              { key: 'ubicacion', header: 'Dirección', render: (c) => c.ubicacion },
              { key: 'provincia', header: 'Provincia', render: (c) => c.provincia },
              {
                key: 'mapa', header: 'Mapa', render: (c) => (c.lat !== null
                  ? <Tag variant="bd"><MapPin aria-hidden="true" className="size-3" /> Con punto</Tag>
                  : <span className="text-muted-foreground">Sin punto</span>),
              },
              {
                key: 'accion', header: 'Acción', render: (c) => (
                  <Button size="sm" onClick={() => abrir(c)} aria-label={`Editar ${c.nombre || c.ubicacion}`}>
                    <Pencil aria-hidden="true" /> Editar
                  </Button>
                ),
              },
            ]}
            data={centros}
            keyExtractor={(c) => String(c.id_centro)}
            emptyMessage="Todavía no hay centros de extracción. Dalos de alta con «Nuevo centro»."
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
          unidad="centros" onCambiar={(n) => { setCargando(true); void cargar(n); }} />
      </Card>

      <Modal isOpen={editando !== null} onClose={() => setEditando(null)} size="lg"
        title={editando?.id === null ? 'Nuevo centro de extracción' : 'Editar centro de extracción'}
        description="El punto del mapa es opcional: sin él, el centro se ofrece igual en la lista del turno.">
        {editando && (
          <form onSubmit={guardar} className="flex flex-col gap-4" noValidate>
            {errorDialogo && <Alert variant="danger" role="alert">{errorDialogo}</Alert>}
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Nombre" required maxLength={150} value={editando.form.nombre}
                onChange={(e) => cambiar('nombre', e.target.value)} error={errores.nombre} disabled={guardando} />
              <Select label="Provincia" required value={editando.form.id_provincia}
                options={provincias.map((p) => ({ value: String(p.id_provincia), label: p.nombre }))}
                onValueChange={(v) => cambiar('id_provincia', v)} placeholder="Elegí la provincia"
                error={errores.id_provincia} disabled={guardando} />
            </div>
            <Input label="Dirección" required maxLength={255} value={editando.form.ubicacion}
              placeholder="Calle, número y localidad"
              onChange={(e) => cambiar('ubicacion', e.target.value)} error={errores.ubicacion} disabled={guardando} />
            <MapaElegirPunto punto={editando.form.punto} onCambiar={(p) => cambiar('punto', p)} />
            {editando.id !== null && (
              <p className="m-0 text-sm text-muted-foreground">Los turnos ya reservados en este centro no cambian.</p>
            )}
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setEditando(null)} disabled={guardando}>Cancelar</Button>
              <Button variant="primary" type="submit" isLoading={guardando}>
                {editando.id === null ? 'Dar de alta' : 'Guardar cambios'}
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
