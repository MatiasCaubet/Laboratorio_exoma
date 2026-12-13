// Tablero de la Dirección (D-41): pestañas por tema con métricas agregadas y proyecciones, e Inicio configurable con
// métricas fijadas desde cualquier pestaña. Todo con shadcn/ui y sus charts. La pestaña y el período quedan en la
// URL (Nielsen N3, N7); las acciones de configuración se confirman o se avisan (N1, N5); nada identifica Pacientes.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Banknote, ClipboardList, Cpu, Dna, House, Printer, RefreshCw, RotateCcw, ServerCog, Settings2, SlidersHorizontal, Stethoscope, Syringe, TrendingUp, Truck,
  type LucideIcon,
} from 'lucide-react';
import { Alert, Button, DatePicker, PageHeader, SegmentedControl, Select, Skeleton, useConfirmar } from '@/components/ui';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/shadcn/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/shadcn/card';
import { Badge } from '@/components/ui/shadcn/badge';
import {
  TarjetaGrafico, TarjetaIndicador, type ControlesInicio, type EleccionNivel,
} from '@/components/metricas/TarjetaMetrica';
import { ConfigurarTablero, type ConfiguracionTablero } from '@/components/metricas/ConfigurarTablero';
import { TarjetasPersonales } from '@/components/metricas/TarjetasPersonales';
import {
  DropdownMenu as MenuRaiz, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/shadcn/dropdown-menu';
import { Button as BotonShadcn } from '@/components/ui/shadcn/button';
import { metricasService, type Periodo } from '@/services/metricas';
import { aIsoDia, fecha, fechaHora } from '@/lib/formato';
import { avisarError, avisarExito } from '@/lib/toast';
import { cn } from '@/lib/utils';
import type {
  ConsultaNavegacion, DesgloseMetrica, GraficoMetrica, IndicadorMetrica, InicioTablero, NivelTiempo, OpcionesTarjeta, PestanaDatos, PestanaMetricas,
  PreferenciasVista, ResumenTablero, TarjetaEntrada, TarjetaPersonal,
} from '@/types/metricas';

type Pestana = 'inicio' | PestanaMetricas;

const PESTANAS: { valor: Pestana; etiqueta: string; icono: LucideIcon; descripcion: string }[] = [
  { valor: 'inicio', etiqueta: 'Inicio', icono: House, descripcion: 'Tus métricas fijadas, el resumen del período y las alertas.' },
  { valor: 'estudios', etiqueta: 'Estudios', icono: ClipboardList, descripcion: 'Dónde está cada estudio y dónde se traba el circuito.' },
  { valor: 'ingresos', etiqueta: 'Ingresos', icono: Banknote, descripcion: 'Cuánto entra, por qué vía y dónde se pierde la conversión.' },
  { valor: 'clinica', etiqueta: 'Clínica', icono: Dna, descripcion: 'Qué se estudia y qué se encuentra.' },
  { valor: 'extracciones', etiqueta: 'Extracciones', icono: Syringe, descripcion: 'Si alcanza la agenda y cómo salen las muestras.' },
  { valor: 'logistica', etiqueta: 'Logística', icono: Truck, descripcion: 'Si fluyen las muestras del centro a la Facility.' },
  { valor: 'bioinformatica', etiqueta: 'Bioinformática', icono: Cpu, descripcion: 'Si hay capacidad para el trabajo que llega.' },
  { valor: 'medicos', etiqueta: 'Médicos y catálogo', icono: Stethoscope, descripcion: 'Quién deriva estudios y si el catálogo está completo.' },
  { valor: 'sistema', etiqueta: 'Sistema', icono: ServerCog, descripcion: 'Usuarios, bandeja, avisos y envíos por conciliar.' },
  { valor: 'proyecciones', etiqueta: 'Proyecciones', icono: TrendingUp, descripcion: 'Qué pasaría si se mantiene la tendencia. Son estimaciones, no metas.' },
];
const ES_PESTANA = new Set<string>(PESTANAS.map((p) => p.valor));

const ETIQUETA_NIVEL: Record<NivelTiempo, string> = {
  dia: 'Día', semana: 'Semana', mes: 'Mes', trimestre: 'Trimestre', semestre: 'Semestre', anio: 'Año', periodo: 'Todo el período',
};

const PERIODOS = [
  { value: '30', label: 'Últimos 30 días' },
  { value: '90', label: 'Últimos 90 días' },
  { value: '365', label: 'Últimos 12 meses' },
  { value: 'anio', label: 'Este año' },
  { value: 'personalizado', label: 'Personalizado' },
];

function rangoDePreset(preset: string): Periodo {
  const hoy = new Date();
  if (preset === 'anio') return { desde: aIsoDia(new Date(hoy.getFullYear(), 0, 1)), hasta: aIsoDia(hoy) };
  const dias = Number(preset) || 90;
  const desde = new Date(hoy);
  desde.setDate(hoy.getDate() - dias + 1);
  return { desde: aIsoDia(desde), hasta: aIsoDia(hoy) };
}

const pestanaDe = (clave: string) => clave.split('.')[0] as PestanaMetricas;

function buscarMetrica(datos: Partial<Record<PestanaMetricas, PestanaDatos>>, clave: string) {
  const pestana = datos[pestanaDe(clave)];
  if (!pestana) return undefined;
  return pestana.indicadores.find((i) => i.clave === clave) ?? pestana.graficos.find((g) => g.clave === clave);
}

const esIndicador = (m: IndicadorMetrica | GraficoMetrica): m is IndicadorMetrica => 'valor' in m;

function CargandoTarjetas() {
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {Array.from({ length: 4 }, (_, i) => (
        <Card key={i} className="py-5"><CardContent className="px-5"><Skeleton lineas={3} etiqueta="Cargando métricas" /></CardContent></Card>
      ))}
    </div>
  );
}

function Rejilla({ metricas, controles, nivelesValidos, alCambiarNivel, navegar, desglosar }: {
  metricas: (IndicadorMetrica | GraficoMetrica)[];
  controles: (clave: string) => ControlesInicio;
  nivelesValidos?: (clave: string) => NivelTiempo[];
  alCambiarNivel?: (clave: string, eleccion: EleccionNivel) => Promise<void>;
  /** Roll-up y drill-down: recalculan un gráfico o el desglose de un indicador sin guardar nada. */
  navegar?: (clave: string, q: ConsultaNavegacion) => Promise<GraficoMetrica>;
  desglosar?: (clave: string, q: ConsultaNavegacion) => Promise<DesgloseMetrica>;
}) {
  return (
    <div className="grid grid-flow-row-dense gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {metricas.map((m) => (esIndicador(m) ? (
        <TarjetaIndicador key={m.clave} indicador={m} controles={controles(m.clave)}
          desglosar={desglosar ? (q) => desglosar(m.clave, q) : undefined} />
      ) : (
        <TarjetaGrafico key={m.clave} grafico={m} controles={controles(m.clave)} className="sm:col-span-2"
          nivelesValidos={nivelesValidos?.(m.clave)}
          alCambiarNivel={alCambiarNivel ? (eleccion) => alCambiarNivel(m.clave, eleccion) : undefined}
          navegar={navegar ? (q) => navegar(m.clave, q) : undefined} />
      )))}
    </div>
  );
}

/** Menú de shadcn para mostrar u ocultar las métricas de una pestaña (casillas; persiste entre sesiones). */
function PersonalizarPestana({ metricas, ocultos, alCambiar }: {
  metricas: { clave: string; titulo: string }[];
  ocultos: string[];
  alCambiar: (clave: string, visible: boolean) => void;
}) {
  const cantidad = metricas.filter((m) => ocultos.includes(m.clave)).length;
  return (
    <MenuRaiz modal={false}>
      <DropdownMenuTrigger asChild>
        <BotonShadcn variant="outline" className="h-10 gap-2">
          <SlidersHorizontal aria-hidden="true" /> Personalizar pestaña
          {cantidad > 0 && <Badge variant="secondary">{cantidad} ocultas</Badge>}
        </BotonShadcn>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="max-h-96 min-w-72 overflow-y-auto">
        <DropdownMenuLabel>Métricas visibles en esta pestaña</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {metricas.map((m) => (
          <DropdownMenuCheckboxItem key={m.clave} checked={!ocultos.includes(m.clave)}
            onSelect={(e) => e.preventDefault()}
            onCheckedChange={(visible) => alCambiar(m.clave, Boolean(visible))}>
            {m.titulo}
          </DropdownMenuCheckboxItem>
        ))}
        {cantidad > 0 && (
          <>
            <DropdownMenuSeparator />
            <DropdownMenuItem onSelect={() => metricas.filter((m) => ocultos.includes(m.clave))
              .forEach((m) => alCambiar(m.clave, true))}>
              Mostrar todas
            </DropdownMenuItem>
          </>
        )}
      </DropdownMenuContent>
    </MenuRaiz>
  );
}

function ResumenYAlertas({ resumen, irA }: { resumen: ResumenTablero | null; irA: (p: Pestana) => void }) {
  if (!resumen) return <Card className="py-5"><CardContent className="px-5"><Skeleton lineas={2} etiqueta="Cargando el resumen" /></CardContent></Card>;
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <Card className="gap-3 py-5 lg:col-span-2">
        <CardHeader className="px-5">
          <CardTitle className="text-base">Resumen del período</CardTitle>
          <CardDescription>Generado a partir de los datos del sistema.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-1.5 px-5 text-sm">
          {resumen.frases.map((f) => <p key={f} className="m-0">{f}</p>)}
        </CardContent>
      </Card>
      <Card className="gap-3 py-5">
        <CardHeader className="px-5">
          <CardTitle className="text-base">Para mirar hoy</CardTitle>
          <CardDescription>Según tus umbrales de «Configurar tablero»; no son plazos del laboratorio.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2 px-5">
          {resumen.alertas.length === 0 ? (
            <p className="m-0 text-sm text-muted-foreground">No hay alertas en este período.</p>
          ) : resumen.alertas.map((a) => (
            <BotonShadcn key={a.titulo} type="button" variant="outline" onClick={() => irA(a.pestana)}
              className={cn('h-auto w-full flex-col items-start gap-0.5 whitespace-normal px-3 py-2 text-left',
                a.nivel === 'danger' ? 'border-[var(--color-danger-border)]' : 'border-[var(--color-warn-border)]')}>
              <span className="font-medium">{a.titulo}</span>
              <span className="text-xs font-normal text-muted-foreground">{a.detalle}</span>
            </BotonShadcn>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export function Tablero() {
  const confirmar = useConfirmar();
  const [params, setParams] = useSearchParams();
  const pestana: Pestana = ES_PESTANA.has(params.get('pestana') ?? '') ? params.get('pestana') as Pestana : 'inicio';
  const [inicio, setInicio] = useState<InicioTablero | null>(null);
  const [configurando, setConfigurando] = useState(false);
  // Sin período en la URL se usa el período por defecto que eligió el Director/a.
  const preset = params.get('periodo') ?? String(inicio?.periodo_dias ?? 90);
  const rango = preset === 'personalizado'
    ? { desde: params.get('desde') ?? undefined, hasta: params.get('hasta') ?? undefined }
    : rangoDePreset(preset);
  // Solo cambia cuando cambian las fechas (strings): así los efectos no se repiten en cada render.
  const periodo: Periodo = useMemo(() => ({ desde: rango.desde, hasta: rango.hasta }), [rango.desde, rango.hasta]);

  // Caché por período y nivel: «desde|hasta|pestaña|nivel» → datos. Cambiar de pestaña no vuelve a pedir lo que ya está.
  const [cache, setCache] = useState<Record<string, PestanaDatos>>({});
  // Tarjetas personalizadas de Inicio, por período, y opciones del formulario.
  const [tarjetasPorPeriodo, setTarjetasPorPeriodo] = useState<Record<string, TarjetaPersonal[]>>({});
  const [opcionesTarjetas, setOpcionesTarjetas] = useState<OpcionesTarjeta | null>(null);
  const [actualizando, setActualizando] = useState(false);
  const [resumenes, setResumenes] = useState<Record<string, ResumenTablero>>({});
  const [error, setError] = useState<string | null>(null);
  const [recarga, setRecarga] = useState(0);
  const clavePeriodo = `${periodo.desde}|${periodo.hasta}`;
  const periodoCompleto = Boolean(periodo.desde && periodo.hasta);

  const actualizarParams = (cambios: Record<string, string | null>) => {
    const nuevos = new URLSearchParams(params);
    Object.entries(cambios).forEach(([k, v]) => (v === null ? nuevos.delete(k) : nuevos.set(k, v)));
    setParams(nuevos, { replace: true });
  };

  useEffect(() => {
    metricasService.inicio().then(setInicio)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar la configuración de Inicio.'));
  }, []);

  // Pestañas que hacen falta: la activa, o las de las métricas fijadas cuando se mira Inicio.
  const necesarias = useMemo<PestanaMetricas[]>(() => {
    if (pestana !== 'inicio') return [pestana];
    return [...new Set((inicio?.claves ?? []).map(pestanaDe))];
  }, [pestana, inicio]);

  // Nivel de tiempo guardado de cada pestaña (persiste entre sesiones). Si no vale para el período, el servidor usa
  // el automático, así que la pestaña nunca queda trabada.
  const nivelDe = useCallback((p: PestanaMetricas) => inicio?.niveles_pestana?.[p],
    [inicio]);
  /** Descarta todas las copias en caché de una pestaña (cualquier período y nivel): se vuelven a pedir al usarlas. */
  const olvidarPestana = (p: PestanaMetricas) => setCache((previo) => Object.fromEntries(
    Object.entries(previo).filter(([c]) => c.split('|')[2] !== p)));
  const aplicarVista = (vista: PreferenciasVista) => setInicio((previo) => (previo ? { ...previo, ...vista } : previo));
  const elegirNivel = async (p: PestanaMetricas, nivel: NivelTiempo | null) => {
    try {
      aplicarVista(await metricasService.nivelPestana(p, nivel));
      olvidarPestana(p);
      setError(null);
    } catch (e) {
      avisarError('No se pudo cambiar el nivel de la pestaña', e instanceof Error ? e.message : undefined);
    }
  };
  const cambiarVisibilidad = async (clave: string, visible: boolean) => {
    try {
      aplicarVista(await metricasService.visibilidad(clave, visible));
      // Al mostrarla se vuelve a pedir la pestaña (una oculta y no fijada no se calcula). Al ocultarla no se toca la
      // caché: la pestaña la filtra al dibujar y, si está fijada, Inicio la sigue mostrando.
      if (visible) olvidarPestana(pestanaDe(clave));
      const titulo = inicio?.disponibles.find((d) => d.clave === clave)?.titulo ?? 'La métrica';
      avisarExito(visible ? `«${titulo}» se muestra de nuevo` : `«${titulo}» se ocultó`,
        visible ? undefined : 'Podés volver a mostrarla desde «Personalizar pestaña».');
    } catch (e) {
      avisarError('No se pudo guardar la preferencia', e instanceof Error ? e.message : undefined);
    }
  };
  const claveCache = useCallback((p: PestanaMetricas) => `${clavePeriodo}|${p}|${nivelDe(p) ?? ''}`,
    [clavePeriodo, nivelDe]);
  const faltantes = useMemo(
    () => necesarias.filter((p) => !cache[claveCache(p)]),
    [necesarias, cache, claveCache],
  );
  const faltaResumen = pestana === 'inicio' && !resumenes[clavePeriodo];

  // Consultas en curso por clave: evita repetir un pedido mientras el anterior todavía no volvió. Las respuestas se
  // guardan por período, así que una respuesta que llega tarde no pisa los datos de otro período.
  const enCurso = useRef(new Set<string>());

  useEffect(() => {
    // Se espera la preferencia: define el período por defecto de todas las pestañas.
    if (!inicio || !periodoCompleto) return;
    const fallo = (e: unknown) => setError(e instanceof Error ? e.message : 'No se pudieron cargar las métricas.');
    for (const p of faltantes) {
      const clave = claveCache(p);
      if (enCurso.current.has(clave)) continue;
      enCurso.current.add(clave);
      metricasService.pestana(p, periodo)
        .then((r) => setCache((previo) => ({ ...previo, [clave]: r })))
        .catch(fallo)
        .finally(() => enCurso.current.delete(clave));
    }
    const claveResumen = `resumen|${clavePeriodo}`;
    if (faltaResumen && !enCurso.current.has(claveResumen)) {
      enCurso.current.add(claveResumen);
      metricasService.resumen(periodo)
        .then((r) => setResumenes((previo) => ({ ...previo, [clavePeriodo]: r })))
        .catch(fallo)
        .finally(() => enCurso.current.delete(claveResumen));
    }
    const claveTarjetas = `tarjetas|${clavePeriodo}`;
    if (pestana === 'inicio' && !tarjetasPorPeriodo[clavePeriodo] && !enCurso.current.has(claveTarjetas)) {
      enCurso.current.add(claveTarjetas);
      metricasService.tarjetas(periodo)
        .then((r) => setTarjetasPorPeriodo((previo) => ({ ...previo, [clavePeriodo]: r })))
        .catch(fallo)
        .finally(() => enCurso.current.delete(claveTarjetas));
    }
    if (pestana === 'inicio' && !opcionesTarjetas && !enCurso.current.has('opciones')) {
      enCurso.current.add('opciones');
      metricasService.opcionesTarjetas().then(setOpcionesTarjetas).catch(fallo)
        .finally(() => enCurso.current.delete('opciones'));
    }
  }, [tarjetasPorPeriodo, opcionesTarjetas, faltantes, faltaResumen, pestana, inicio, periodoCompleto, periodo, clavePeriodo, claveCache, nivelDe, recarga]);

  const reintentar = () => {
    setError(null);
    setRecarga((n) => n + 1);
  };
  const datos = useMemo<Partial<Record<PestanaMetricas, PestanaDatos>>>(() => Object.fromEntries(
    PESTANAS.filter((p) => p.valor !== 'inicio')
      .map((p) => [p.valor, cache[claveCache(p.valor as PestanaMetricas)]])
      .filter(([, v]) => v),
  ), [cache, claveCache]);
  const resumen = resumenes[clavePeriodo] ?? null;
  const cargando = !error && (faltantes.length > 0 || faltaResumen);

  /** Guarda el nivel propio de un gráfico y reemplaza solo ese gráfico en la caché (no recarga la pestaña). */
  const cambiarNivelGrafico = async (clave: string, eleccion: EleccionNivel) => {
    const p = pestanaDe(clave);
    try {
      const nuevo = await metricasService.nivelGrafico(clave, eleccion, periodo);
      const k = claveCache(p);
      setCache((previo) => {
        // Las copias de la misma pestaña con otro nivel quedan viejas: se descartan y se piden si se vuelven a usar.
        const prefijo = `${clavePeriodo}|${p}|`;
        const limpio = Object.fromEntries(Object.entries(previo).filter(([c]) => c === k || !c.startsWith(prefijo)));
        return limpio[k] ? {
          ...limpio, [k]: { ...limpio[k], graficos: limpio[k].graficos.map((g) => (g.clave === clave ? nuevo : g)) },
        } : limpio;
      });
    } catch (e) {
      avisarError('No se pudo cambiar el nivel del gráfico', e instanceof Error ? e.message : undefined);
    }
  };

  /** Roll-up y drill-down: la navegación recalcula el gráfico o el indicador en el servidor y no guarda nada. */
  const navegarGrafico = (clave: string, q: ConsultaNavegacion) =>
    metricasService.grafico(clave, q, periodo, nivelDe(pestanaDe(clave)));
  const desglosarIndicador = (clave: string, q: ConsultaNavegacion) =>
    metricasService.desglose(clave, q, periodo);

  // ------------------------------------------------------------------ tarjetas personalizadas
  const tarjetas = tarjetasPorPeriodo[clavePeriodo] ?? null;
  const olvidarTarjetas = () => setTarjetasPorPeriodo({});
  const crearTarjeta = async (entrada: TarjetaEntrada) => {
    try {
      await metricasService.crearTarjeta(entrada, periodo);
      olvidarTarjetas();
      avisarExito(`Tarjeta «${entrada.titulo}» creada`);
      return true;
    } catch (e) {
      avisarError('No se pudo crear la tarjeta', e instanceof Error ? e.message : undefined);
      return false;
    }
  };
  const editarTarjeta = async (id: number, entrada: TarjetaEntrada) => {
    try {
      await metricasService.editarTarjeta(id, entrada, periodo);
      olvidarTarjetas();
      avisarExito('Tarjeta actualizada');
      return true;
    } catch (e) {
      avisarError('No se pudo guardar la tarjeta', e instanceof Error ? e.message : undefined);
      return false;
    }
  };
  const eliminarTarjeta = async (id: number) => {
    try {
      await metricasService.eliminarTarjeta(id);
      olvidarTarjetas();
      avisarExito('Tarjeta borrada');
    } catch (e) {
      avisarError('No se pudo borrar la tarjeta', e instanceof Error ? e.message : undefined);
    }
  };
  const ordenarTarjetas = async (ids: number[]) => {
    try {
      await metricasService.ordenarTarjetas(ids);
      setTarjetasPorPeriodo((previo) => Object.fromEntries(Object.entries(previo).map(([k, lista]) => [k,
        ids.map((id) => lista.find((t) => t.id_tarjeta === id)).filter((t): t is TarjetaPersonal => !!t)])));
    } catch (e) {
      avisarError('No se pudo ordenar', e instanceof Error ? e.message : undefined);
    }
  };

  const actualizarDatos = async () => {
    setActualizando(true);
    try {
      await metricasService.actualizarAlmacen();
      setCache({});
      setResumenes({});
      olvidarTarjetas();
      avisarExito('Datos actualizados', 'El tablero muestra la información recién cargada.');
    } catch (e) {
      avisarError('No se pudieron actualizar los datos', e instanceof Error ? e.message : undefined);
    } finally {
      setActualizando(false);
    }
  };

  const guardar = async (claves: string[], mensaje: string, config?: ConfiguracionTablero) => {
    if (!inicio) return false;
    const anterior = inicio;
    const nueva: ConfiguracionTablero = config ?? {
      periodo_dias: inicio.periodo_dias, umbral_estancado_dias: inicio.umbral_estancado_dias,
      umbral_lote_dias: inicio.umbral_lote_dias, umbral_inasistencia_pct: inicio.umbral_inasistencia_pct,
    };
    setInicio({ ...inicio, ...nueva, claves });
    try {
      setInicio(await metricasService.guardarInicio(claves, nueva));
      avisarExito(mensaje);
      return true;
    } catch (e) {
      setInicio(anterior);
      avisarError('No se pudo guardar la configuración', e instanceof Error ? e.message : undefined);
      return false;
    }
  };

  const guardarConfiguracion = async (config: ConfiguracionTablero) => {
    const ok = await guardar(inicio?.claves ?? [], 'Configuración del tablero guardada', config);
    if (ok) {
      // Los umbrales cambian los estancados y las alertas: se vuelven a pedir.
      setCache({});
      setResumenes({});
    }
    return ok;
  };

  const controles = (clave: string, enInicio: boolean): ControlesInicio => {
    const claves = inicio?.claves ?? [];
    const indice = claves.indexOf(clave);
    const fijada = claves.includes(clave);
    const titulo = buscarMetrica(datos, clave)?.titulo ?? 'La métrica';
    const mover = (delta: number) => {
      const nuevas = [...claves];
      [nuevas[indice], nuevas[indice + delta]] = [nuevas[indice + delta], nuevas[indice]];
      void guardar(nuevas, 'Orden de Inicio actualizado');
    };
    if (enInicio) {
      return {
        fijada: true,
        subir: indice > 0 ? () => mover(-1) : undefined,
        bajar: indice < claves.length - 1 ? () => mover(1) : undefined,
        quitar: () => void guardar(claves.filter((c) => c !== clave), `«${titulo}» se quitó de Inicio`),
      };
    }
    return {
      fijada,
      ocultar: () => void cambiarVisibilidad(clave, false),
      alternar: () => {
        if (fijada) return void guardar(claves.filter((c) => c !== clave), `«${titulo}» se quitó de Inicio`);
        if (inicio && claves.length >= inicio.limite) {
          return void avisarError(`Inicio admite hasta ${inicio.limite} métricas`, 'Quitá alguna antes de fijar otra.');
        }
        void guardar([...claves, clave], `«${titulo}» se fijó en Inicio`);
      },
    };
  };

  const restablecer = async () => {
    if (!inicio) return;
    const ok = await confirmar({
      titulo: '¿Restablecer Inicio?',
      descripcion: 'Vuelve a las 14 métricas iniciales y se pierde el orden que armaste. Podés volver a fijar métricas cuando quieras.',
      confirmar: 'Restablecer',
    });
    if (ok) void guardar(inicio.por_defecto, 'Inicio restablecido');
  };

  /** Un período de N días elegido en el selector queda como período por defecto (persiste entre sesiones). */
  const recordarPeriodo = (valor: string) => {
    const dias = Number(valor);
    if (!inicio || !Number.isInteger(dias) || dias === inicio.periodo_dias) return;
    metricasService.guardarInicio(inicio.claves, {
      periodo_dias: dias, umbral_estancado_dias: inicio.umbral_estancado_dias,
      umbral_lote_dias: inicio.umbral_lote_dias, umbral_inasistencia_pct: inicio.umbral_inasistencia_pct,
    }).then((nuevo) => setInicio((previo) => (previo ? { ...previo, periodo_dias: nuevo.periodo_dias } : previo)))
      .catch(() => undefined);   // no bloquea: el período elegido igual se ve; solo no queda como predeterminado
  };

  const irA = (p: Pestana) => actualizarParams({ pestana: p === 'inicio' ? null : p });
  const actual = PESTANAS.find((p) => p.valor === pestana)!;
  const datosPestana = pestana === 'inicio' ? undefined : datos[pestana];
  const carga = datosPestana?.carga ?? resumen?.carga ?? Object.values(datos)[0]?.carga;
  const validosDe = (clave: string) => {
    const metrica = buscarMetrica(datos, clave);
    return metrica && !esIndicador(metrica) ? metrica.niveles.validos : [];
  };
  const fijadas = (inicio?.claves ?? []).map((c) => buscarMetrica(datos, c)).filter((m): m is IndicadorMetrica | GraficoMetrica => !!m);

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title="Tablero de la Dirección"
        description="Métricas agregadas de todo el laboratorio. No muestra datos que identifiquen a pacientes."
        actions={(
          <div className="flex flex-wrap gap-2" data-no-imprimir>
            {pestana === 'inicio' && (
              <Button variant="ghost" onClick={() => void restablecer()} disabled={!inicio}>
                <RotateCcw aria-hidden="true" /> Restablecer Inicio
              </Button>
            )}
            <Button onClick={() => setConfigurando(true)} disabled={!inicio}>
              <Settings2 aria-hidden="true" /> Configurar tablero
            </Button>
            <Button onClick={() => window.print()}><Printer aria-hidden="true" /> Imprimir reporte</Button>
          </div>
        )}
      />

      <Card className="gap-3 py-4" data-no-imprimir>
        <CardContent className="flex flex-wrap items-end gap-4 px-5">
          <div className="w-full sm:w-56">
            <Select label="Período" value={preset}
              options={PERIODOS.some((p) => p.value === preset) ? PERIODOS : [{ value: preset, label: `Últimos ${preset} días` }, ...PERIODOS]}
              onValueChange={(v) => {
                actualizarParams(v === 'personalizado'
                  ? { periodo: v, ...rangoDePreset(String(inicio?.periodo_dias ?? 90)) } : { periodo: v, desde: null, hasta: null });
                recordarPeriodo(v);
              }} />
          </div>
          {preset === 'personalizado' && (
            <>
              <DatePicker label="Desde" value={periodo.desde ?? ''} max={periodo.hasta}
                onChange={(v) => actualizarParams({ desde: v })} />
              <DatePicker label="Hasta" value={periodo.hasta ?? ''} min={periodo.desde} max={aIsoDia(new Date())}
                onChange={(v) => actualizarParams({ hasta: v })} />
            </>
          )}
          <p className="m-0 pb-2 text-sm text-muted-foreground">
            {fecha(periodo.desde)} al {fecha(periodo.hasta)} · se compara con el período anterior de la misma duración.
          </p>
          <div className="ml-auto flex flex-wrap items-center gap-2 pb-1">
            {carga && (
              <span className="text-sm text-muted-foreground">
                Datos al {fechaHora(carga.fecha_hora)}
              </span>
            )}
            {carga?.desactualizada && <Badge variant="outline">Puede estar desactualizado</Badge>}
            <Button size="sm" onClick={() => void actualizarDatos()} isLoading={actualizando}>
              <RefreshCw aria-hidden="true" /> Actualizar datos
            </Button>
          </div>
        </CardContent>
      </Card>

      {inicio && configurando && (
        <ConfigurarTablero abierto inicio={inicio} alCerrar={() => setConfigurando(false)} alGuardar={guardarConfiguracion} />
      )}

      <Tabs value={pestana} onValueChange={(v) => irA(v as Pestana)} className="gap-4">
        <div className="overflow-x-auto pb-1" data-no-imprimir>
          <TabsList className="h-auto w-max flex-nowrap">
            {PESTANAS.map(({ valor, etiqueta, icono: Icono }) => (
              <TabsTrigger key={valor} value={valor} className="gap-1.5 px-3 py-1.5">
                <Icono aria-hidden="true" />{etiqueta}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <h2 className="m-0 text-lg font-semibold">{actual.etiqueta}</h2>
          <span className="text-sm text-muted-foreground">{actual.descripcion}</span>
          {pestana !== 'inicio' && (
            <div className="flex w-full flex-wrap items-center gap-2 sm:ml-auto sm:w-auto" data-no-imprimir>
              {datosPestana && datosPestana.niveles_validos.length > 0 && datosPestana.nivel && (
                <>
                  <span className="text-sm text-muted-foreground" id="etiqueta-nivel-pestana">Agrupar la pestaña por</span>
                  <SegmentedControl ariaLabel="Nivel de agregación de tiempo de la pestaña" value={datosPestana.nivel}
                    options={datosPestana.niveles_validos.map((n) => ({ value: n, label: ETIQUETA_NIVEL[n] }))}
                    onChange={(n) => void elegirNivel(pestana as PestanaMetricas, n)} />
                </>
              )}
              {inicio && (
                <PersonalizarPestana metricas={inicio.disponibles.filter((d) => d.pestana === pestana)}
                  ocultos={inicio.ocultos} alCambiar={(clave, visible) => void cambiarVisibilidad(clave, visible)} />
              )}
            </div>
          )}
        </div>

        {error && (
          <Alert variant="danger">
            {error}{' '}
            {pestana !== 'inicio' && nivelDe(pestana) ? (
              <Button size="sm" variant="ghost" onClick={() => void elegirNivel(pestana, null)}>
                Volver al nivel automático
              </Button>
            ) : (
              <Button size="sm" variant="ghost" onClick={reintentar}>Reintentar</Button>
            )}
          </Alert>
        )}

        <TabsContent value="inicio" className="flex flex-col gap-4 data-[state=inactive]:hidden">
          <ResumenYAlertas resumen={resumen} irA={irA} />
          <TarjetasPersonales tarjetas={tarjetas} opciones={opcionesTarjetas} cargando={tarjetas === null}
            periodo={periodo}
            alCrear={crearTarjeta} alEditar={editarTarjeta} alEliminar={eliminarTarjeta} alOrdenar={ordenarTarjetas} />
          <h3 className="m-0 text-base font-semibold">Métricas fijadas</h3>
          {!inicio || (cargando && fijadas.length === 0) ? <CargandoTarjetas /> : inicio.claves.length === 0 ? (
            <Card className="py-8"><CardContent className="px-5 text-center text-sm text-muted-foreground">
              Todavía no fijaste métricas. En cualquier pestaña, usá el alfiler de una tarjeta para traerla acá.
            </CardContent></Card>
          ) : (
            <Rejilla metricas={fijadas} controles={(clave) => controles(clave, true)} nivelesValidos={validosDe}
              alCambiarNivel={cambiarNivelGrafico} navegar={navegarGrafico} desglosar={desglosarIndicador} />
          )}
          {inicio && (
            <p className="m-0 text-xs text-muted-foreground" data-no-imprimir>
              {inicio.claves.length} de {inicio.limite} métricas fijadas.
            </p>
          )}
        </TabsContent>

        {PESTANAS.filter((p) => p.valor !== 'inicio').map(({ valor }) => (
          <TabsContent key={valor} value={valor} className="flex flex-col gap-4 data-[state=inactive]:hidden">
            {!datos[valor as PestanaMetricas] ? <CargandoTarjetas /> : (() => {
              const completa = datos[valor as PestanaMetricas]!;
              const ocultas = new Set(inicio?.ocultos ?? []);
              const d = {
                ...completa,
                indicadores: completa.indicadores.filter((i) => !ocultas.has(i.clave)),
                graficos: completa.graficos.filter((g) => !ocultas.has(g.clave)),
              };
              if (d.indicadores.length === 0 && d.graficos.length === 0) {
                return (
                  <Card className="py-8"><CardContent className="px-5 text-center text-sm text-muted-foreground">
                    Ocultaste todas las métricas de esta pestaña. Volvé a mostrarlas desde «Personalizar pestaña».
                  </CardContent></Card>
                );
              }
              return (
                <>
                  <Rejilla metricas={d.indicadores} controles={(clave) => controles(clave, false)}
                    desglosar={desglosarIndicador} />
                  <Rejilla metricas={d.graficos} controles={(clave) => controles(clave, false)} nivelesValidos={validosDe}
                    alCambiarNivel={cambiarNivelGrafico} navegar={navegarGrafico} />
                </>
              );
            })()}
          </TabsContent>
        ))}
      </Tabs>
    </div>
  );
}
