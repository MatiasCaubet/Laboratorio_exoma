// Estudios informados del Bioinformático: filtros con calendario y «Limpiar filtros», detalle en un panel lateral que
// se cierra con Esc, paginación estándar y estado de las descargas (Nielsen N1, N3, N4).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Download } from 'lucide-react';
import {
  Alert, Button, Card, DatePicker, DatoLectura, Input, PageHeader, Paginador, Sheet, SheetContent, SheetDescription,
  SheetHeader, SheetTitle, Skeleton, Table,
} from '@/components/ui';
import { TAMANIO_PAGINA, codigoEstudio, formatearFecha, resultadosService, type FiltrosInformados } from '@/services/resultados';
import type { EstudioInformado } from '@/types';
import { LARGO, soloDigitos } from '@/lib/validaciones';

export function Informados() {
  const [filtros, setFiltros] = useState<FiltrosInformados>({});
  const [estudios, setEstudios] = useState<EstudioInformado[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [seleccionado, setSeleccionado] = useState<EstudioInformado | null>(null);
  const [descargando, setDescargando] = useState<number | null>(null);

  const cargar = useCallback((aplicados: FiltrosInformados, numero = 1) =>
    resultadosService.informados(aplicados, numero)
      .then((respuesta) => {
        setEstudios(respuesta.items);
        setTotal(respuesta.count);
        setPagina(numero);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los estudios informados.'))
      .finally(() => setCargando(false)), []);

  const irA = (numero: number, aplicados = filtros) => {
    setCargando(true);
    setError(null);
    void cargar(aplicados, numero);
  };

  useEffect(() => {
    void cargar({});
  }, [cargar]);

  const descargar = (id: number) => {
    setDescargando(id);
    resultadosService.descargarInforme(id)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo descargar el informe.'))
      .finally(() => setDescargando(null));
  };

  const hayFiltros = Object.values(filtros).some(Boolean);
  const editar = (clave: keyof FiltrosInformados, valor: string) => setFiltros({ ...filtros, [clave]: valor });

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Estudios informados" description="Estudios que tomaste y que ya tienen el informe publicado." />

      <Card>
        <form className="grid items-end gap-4 sm:grid-cols-2 lg:grid-cols-5" onSubmit={(e: FormEvent) => { e.preventDefault(); irA(1); }}>
          <Input label="N.º de estudio" inputMode="numeric" maxLength={8} placeholder="Ej.: 42" value={filtros.estudio ?? ''} onChange={(e) => editar('estudio', soloDigitos(e.target.value, 8))} />
          <Input label="Patología" maxLength={LARGO.busqueda} value={filtros.patologia ?? ''} onChange={(e) => editar('patologia', e.target.value)} />
          <DatePicker label="Informado desde" value={filtros.desde ?? ''} max={filtros.hasta} onChange={(v) => editar('desde', v)} />
          <DatePicker label="Informado hasta" value={filtros.hasta ?? ''} min={filtros.desde} onChange={(v) => editar('hasta', v)} />
          <div className="flex gap-2">
            <Button variant="primary" type="submit">Filtrar</Button>
            {hayFiltros && <Button variant="ghost" onClick={() => { setFiltros({}); irA(1, {}); }}>Limpiar</Button>}
          </div>
        </form>
      </Card>

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className="p-0">
        {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando estudios informados" /></div> : (
          <Table<EstudioInformado>
            columns={[
              { key: 'estudio', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id_estudio)}</span> },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') },
              { key: 'genes', header: 'Genes', render: (e) => e.cantidad_genes },
              { key: 'variantes', header: 'Variantes', render: (e) => e.cantidad_variantes },
              { key: 'fecha', header: 'Informado', render: (e) => formatearFecha(e.fecha_publicacion) },
              {
                key: 'acciones', header: 'Informe', render: (e) => (
                  <Button size="sm" isLoading={descargando === e.id_estudio}
                    onClick={(ev) => { ev.stopPropagation(); descargar(e.id_estudio); }}>
                    <Download aria-hidden="true" /> PDF
                  </Button>
                ),
              },
            ]}
            data={estudios}
            keyExtractor={(e) => String(e.id_estudio)}
            onRowClick={setSeleccionado}
            selectedKey={seleccionado ? String(seleccionado.id_estudio) : null}
            emptyMessage={hayFiltros ? 'Ningún estudio coincide con los filtros' : 'Todavía no informaste estudios'}
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando} unidad="estudios" onCambiar={(n) => irA(n)} />
      </Card>

      <Sheet open={seleccionado !== null} onOpenChange={(abierto) => { if (!abierto) setSeleccionado(null); }}>
        <SheetContent side="right" className="w-full sm:max-w-md">
          {seleccionado && (
            <>
              <SheetHeader>
                <SheetTitle>{codigoEstudio(seleccionado.id_estudio)}</SheetTitle>
                <SheetDescription>{seleccionado.patologias.join(', ')}</SheetDescription>
              </SheetHeader>
              <div className="flex flex-col gap-4 px-4 pb-6">
                <dl className="m-0 grid gap-3">
                  <DatoLectura etiqueta="Resultado consignado">{seleccionado.resultado ?? '—'}</DatoLectura>
                  <DatoLectura etiqueta="Variantes registradas">{seleccionado.cantidad_variantes}</DatoLectura>
                  <DatoLectura etiqueta="Genes analizados">{seleccionado.cantidad_genes}</DatoLectura>
                  <DatoLectura etiqueta="Informado">{formatearFecha(seleccionado.fecha_publicacion)}</DatoLectura>
                </dl>
                <Button variant="primary" isLoading={descargando === seleccionado.id_estudio} onClick={() => descargar(seleccionado.id_estudio)}>
                  <Download aria-hidden="true" /> Descargar informe
                </Button>
              </div>
            </>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}
