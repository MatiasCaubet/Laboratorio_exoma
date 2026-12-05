import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import {
  Alert, Card, DatoLectura, PageHeader, Paginador, SectionHeader, Sheet, SheetContent, SheetDescription, SheetHeader,
  SheetTitle, StatePill, Table, Tag, Skeleton,
} from '@/components/ui';
import { cn } from '@/lib/utils';
import { notificacionesService } from '@/services/notificaciones';
import { formatearFechaHora } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { ElementoBandeja, GrupoBandeja } from '@/types';

// Circuito del Estudio (N-01). Cada paso agrupa estados alternativos: Por pagar (particular) o Pendiente de
// autorización (obra social), ambos llevan a Turno sacado (D-28). Como la maqueta Admin_Bandeja, no es lineal.
const CIRCUITO: string[][] = [
  ['Creado'],
  ['Por pagar', 'Pendiente de autorización'],
  ['Turno sacado'],
  ['Listo para retirar'],
  ['En viaje a la Facility de secuenciación'],
  ['Siendo procesado en la Facility de secuenciación'],
  ['Datos crudos recibidos desde la Facility de secuenciación'],
  ['En análisis de un bioinformático'],
  ['Informado'],
];

/** Bandeja inicial del Administrativo (D-17, O47, ESC-70). Compartida y de solo lectura: no transiciona estados. */
export function Bandeja() {
  const [grupos, setGrupos] = useState<GrupoBandeja[] | null>(null);
  const [grupo, setGrupo] = useState<GrupoBandeja | null>(null);
  const [elementos, setElementos] = useState<ElementoBandeja[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(false);
  const [seleccionado, setSeleccionado] = useState<ElementoBandeja | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Solo se aplica la respuesta del último pedido: si se cambia de grupo mientras carga, la anterior se descarta.
  const ultimoPedido = useRef(0);

  useEffect(() => {
    notificacionesService.bandeja()
      .then(setGrupos)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar la bandeja.'));
  }, []);

  const abrir = useCallback((g: GrupoBandeja, numero = 1) => {
    const pedido = ++ultimoPedido.current;
    setGrupo(g);
    setCargando(true);
    setError(null);
    notificacionesService.elementosBandeja(g.clave, numero)
      .then((p) => {
        if (pedido !== ultimoPedido.current) return;
        setElementos(p.items);
        setTotal(p.count);
        setPagina(numero);
        setSeleccionado(null);
      })
      .catch((e) => {
        if (pedido === ultimoPedido.current) setError(e instanceof Error ? e.message : 'No se pudieron cargar los elementos.');
      })
      .finally(() => {
        if (pedido === ultimoPedido.current) setCargando(false);
      });
  }, []);

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Bandeja de actividades pendientes"
        description="Elegí un grupo para ver sus elementos. La bandeja es compartida por todos los administrativos." />

      {error && <Alert variant="danger">{error}</Alert>}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {grupos === null && !error && <Card><Skeleton etiqueta="Cargando la bandeja" /></Card>}
        {grupos?.length === 0 && <Card><p className="m-0 text-sm text-muted-foreground">No hay actividades pendientes.</p></Card>}
        {grupos?.map((g) => (
          <button key={g.clave} type="button" onClick={() => abrir(g)} aria-pressed={grupo?.clave === g.clave}
            className={cn('flex cursor-pointer flex-col items-start gap-1 rounded-xl border border-border bg-card p-4 text-left shadow-xs outline-none transition-colors',
              'hover:border-primary hover:bg-accent/40 focus-visible:ring-[3px] focus-visible:ring-ring/30',
              grupo?.clave === g.clave && 'border-primary bg-accent/60')}>
            <span className="text-sm font-medium text-foreground">{g.nombre}</span>
            <span className="text-3xl font-semibold tabular-nums">{g.cantidad}</span>
            {g.solo_lectura && <Tag variant="muted">Informativo · se actualiza solo</Tag>}
          </button>
        ))}
      </div>

      {grupo && (
        <Card className="p-0">
          <div className="px-4 pt-4"><SectionHeader title={`${grupo.nombre} · ${total} elemento${total === 1 ? '' : 's'}`} subtitle="Elegí una fila para ver el detalle." /></div>
          {grupo.solo_lectura && (
            <Alert variant="info">
              La Autorización del Ministerio se recibe automáticamente: este grupo es informativo y no requiere acción.
            </Alert>
          )}
          {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando elementos" /></div> : (
            <Table<ElementoBandeja>
              columns={[
                { key: 'codigo', header: grupo.tipo === 'estudio' ? 'Estudio' : 'Sample set', render: (e) => e.codigo },
                { key: 'detalle', header: grupo.tipo === 'estudio' ? 'Paciente' : 'Muestras', render: (e) => e.detalle },
                // Para los lotes es la etapa del envío (CT de la fase 10), no un estado del LEL.
                { key: 'estado', header: grupo.tipo === 'estudio' ? 'Estado' : 'Etapa',
                  render: (e) => <StatePill variant="default">{e.estado}</StatePill> },
                { key: 'fecha', header: 'Creado', render: (e) => formatearFechaHora(e.fecha) },
              ]}
              data={elementos}
              keyExtractor={(e) => `${e.tipo}-${e.id}`}
              onRowClick={setSeleccionado}
              selectedKey={seleccionado ? `${seleccionado.tipo}-${seleccionado.id}` : null}
              emptyMessage="No hay elementos pendientes en este grupo."
            />
          )}
          <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
            unidad="elementos" onCambiar={(n) => abrir(grupo, n)} />
        </Card>
      )}

      <Sheet open={Boolean(grupo && seleccionado)} onOpenChange={(abierto) => { if (!abierto) setSeleccionado(null); }}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-md">
          {grupo && seleccionado && (
            <>
              <SheetHeader>
                <SheetTitle>{seleccionado.codigo}</SheetTitle>
                <SheetDescription>{grupo.nombre}</SheetDescription>
              </SheetHeader>
              <div className="flex flex-col gap-5 px-4 pb-6">
                <dl className="m-0 grid gap-3">
                  <DatoLectura etiqueta={seleccionado.tipo === 'estudio' ? 'Paciente' : 'Muestras'}>{seleccionado.detalle}</DatoLectura>
                  <DatoLectura etiqueta={seleccionado.tipo === 'estudio' ? 'Estado actual' : 'Etapa'}>
                    <StatePill>{seleccionado.estado}</StatePill>
                  </DatoLectura>
                  <DatoLectura etiqueta="Creado">{formatearFechaHora(seleccionado.fecha)}</DatoLectura>
                </dl>
                {seleccionado.tipo === 'estudio' && (
                  <div className="border-t border-[var(--color-divider)] pt-4">
                    <p className="m-0 mb-2 text-sm font-medium">Circuito del estudio</p>
                    <ol className="m-0 flex list-none flex-col gap-1.5 p-0 text-xs">
                      {CIRCUITO.map((paso) => (
                        <li key={paso.join('/')} className="flex flex-wrap items-center gap-1">
                          {paso.map((estado, j) => (
                            <span key={estado} className="inline-flex items-center gap-1">
                              {j > 0 && <span aria-hidden="true">o</span>}
                              <StatePill variant={estado === seleccionado.estado ? 'default' : 'muted'}
                                aria-current={estado === seleccionado.estado ? 'step' : undefined}>{estado}</StatePill>
                            </span>
                          ))}
                        </li>
                      ))}
                    </ol>
                    <p className="m-0 mt-2 text-xs text-muted-foreground">Los estados de la Muestra y del Sample set se registran aparte.</p>
                  </div>
                )}
                <Link to={grupo.ruta} className="inline-flex h-10 w-fit items-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground no-underline hover:text-primary-foreground hover:no-underline hover:opacity-90">
                  {grupo.solo_lectura ? 'Ver en Muestras y sample sets' : 'Ir a resolverlo'} <ArrowRight className="size-4" aria-hidden="true" />
                </Link>
              </div>
            </>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}
