// Tarjetas del tablero (shadcn Card + Badge + Button + Tooltip): una para indicadores y otra para gráficos.
// Cada una dice qué pregunta responde, marca estimaciones, valores protegidos y lo que no se puede medir, permite
// fijarla en Inicio y, en los gráficos, bajar el dato agregado en CSV (Nielsen N1, N2, N10; Mandel 1).
import { useState, type ReactNode } from 'react';
import {
  ArrowDown, ArrowUp, ChevronDown, ChevronUp, ChevronsDown, Download, EyeOff, Info, Minus, Pin, PinOff, Sparkles, X,
} from 'lucide-react';
import { PolarAngleAxis, RadialBar, RadialBarChart } from 'recharts';
import { Badge } from '@/components/ui/shadcn/badge';
import { Button } from '@/components/ui/shadcn/button';
import {
  Card, CardAction, CardContent, CardDescription, CardFooter, CardHeader, CardTitle,
} from '@/components/ui/shadcn/card';
import { ChartContainer, type ChartConfig } from '@/components/ui/shadcn/chart';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/shadcn/tooltip';
import { cn } from '@/lib/utils';
import { SegmentedControl, Select } from '@/components/ui';
import type {
  ConsultaNavegacion, DesgloseMetrica, GraficoMetrica as Grafico, IndicadorMetrica, NivelTiempo,
} from '@/types/metricas';
import { avisarError } from '@/lib/toast';
import { ControlJerarquia } from './ControlJerarquia';
import { bajar, irA, subir, vistaDe, type VistaCategoria } from './navegacionJerarquia';
import { GraficoMetrica, type Apertura } from './GraficoMetrica';
import { descargarCsv, formatearValor } from './formato';

export interface ControlesInicio {
  fijada: boolean;
  /** Fijar o quitar de Inicio. Sin la función, la tarjeta no ofrece la acción. */
  alternar?: () => void;
  subir?: () => void;
  bajar?: () => void;
  quitar?: () => void;
  /** Oculta la métrica en su pestaña (se puede volver a mostrar desde «Personalizar pestaña»). */
  ocultar?: () => void;
}

function BotonIcono({ etiqueta, onClick, children, presionado }: {
  etiqueta: string; onClick: () => void; children: ReactNode; presionado?: boolean;
}) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button type="button" variant="ghost" size="icon" className="size-8 text-muted-foreground hover:text-foreground"
          aria-label={etiqueta} aria-pressed={presionado} onClick={onClick}>
          {children}
        </Button>
      </TooltipTrigger>
      <TooltipContent>{etiqueta}</TooltipContent>
    </Tooltip>
  );
}

function Acciones({ titulo, controles, csv }: { titulo: string; controles?: ControlesInicio; csv?: () => void }) {
  if (!controles && !csv) return null;
  return (
    <CardAction className="flex items-center gap-0.5" data-no-imprimir>
      {controles?.subir && <BotonIcono etiqueta={`Subir «${titulo}»`} onClick={controles.subir}><ChevronUp /></BotonIcono>}
      {controles?.bajar && <BotonIcono etiqueta={`Bajar «${titulo}»`} onClick={controles.bajar}><ChevronDown /></BotonIcono>}
      {csv && <BotonIcono etiqueta="Descargar CSV" onClick={csv}><Download /></BotonIcono>}
      {controles?.quitar && <BotonIcono etiqueta={`Quitar «${titulo}» de Inicio`} onClick={controles.quitar}><X /></BotonIcono>}
      {controles?.ocultar && <BotonIcono etiqueta={`Ocultar «${titulo}» en esta pestaña`} onClick={controles.ocultar}><EyeOff /></BotonIcono>}
      {controles?.alternar && (
        <BotonIcono etiqueta={controles.fijada ? 'Quitar de Inicio' : 'Fijar en Inicio'} onClick={controles.alternar}
          presionado={controles.fijada}>
          {controles.fijada ? <PinOff /> : <Pin />}
        </BotonIcono>
      )}
    </CardAction>
  );
}

function Marcas({ estimacion, suprimido, noMedible }: { estimacion?: boolean; suprimido?: boolean; noMedible?: boolean }) {
  if (!estimacion && !suprimido && !noMedible) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {estimacion && <Badge variant="secondary" className="gap-1"><Sparkles aria-hidden="true" />Estimación</Badge>}
      {suprimido && <Badge variant="outline" className="gap-1"><EyeOff aria-hidden="true" />Datos protegidos</Badge>}
      {noMedible && <Badge variant="outline" className="gap-1"><Info aria-hidden="true" />No medible por ahora</Badge>}
    </div>
  );
}

function Variacion({ valor }: { valor: number | null }) {
  if (valor === null) return null;
  const Icono = valor > 0 ? ArrowUp : valor < 0 ? ArrowDown : Minus;
  const texto = `${valor > 0 ? '+' : ''}${valor.toLocaleString('es-AR', { maximumFractionDigits: 1 })} %`;
  return (
    <Badge variant="outline" className="gap-1 tabular-nums">
      <Icono aria-hidden="true" />{texto}
      <span className="sr-only">respecto del período anterior</span>
    </Badge>
  );
}

const CONFIG_RADIAL: ChartConfig = { valor: { label: 'Porcentaje', color: 'var(--chart-1)' } };

/** Medidor radial (shadcn chart) para los indicadores en porcentaje. */
function Medidor({ valor }: { valor: number }) {
  return (
    <ChartContainer config={CONFIG_RADIAL} className="aspect-square h-20 shrink-0" aria-hidden="true">
      <RadialBarChart data={[{ valor: Math.min(100, Math.max(0, valor)), fill: 'var(--color-valor)' }]}
        startAngle={90} endAngle={-270} innerRadius="72%" outerRadius="100%">
        <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
        <RadialBar isAnimationActive={false} dataKey="valor" background cornerRadius={8} />
      </RadialBarChart>
    </ChartContainer>
  );
}

/** Desglose de un indicador (roll-up y drill-down): su valor repartido por el nivel elegido de una jerarquía. Un clic
 * en una fila baja dentro de ese miembro; ▲ y la miga de pan vuelven a un nivel más agregado. */
function DesgloseIndicador({ indicador, desglosar }: {
  indicador: IndicadorMetrica; desglosar: (q: ConsultaNavegacion) => Promise<DesgloseMetrica>;
}) {
  // El detalle pertenece al indicador mostrado: si la pestaña trae otro (otro período), se cierra y se descarta.
  const [estado, setEstado] = useState<{ base: IndicadorMetrica; abierto: boolean; desglose: DesgloseMetrica | null }>(
    { base: indicador, abierto: false, desglose: null });
  const vigente = estado.base === indicador;
  const abierto = vigente && estado.abierto;
  const desglose = vigente ? estado.desglose : null;
  const [ocupado, setOcupado] = useState(false);
  const [fallo, setFallo] = useState(false);

  const pedir = async (vista?: VistaCategoria) => {
    setOcupado(true);
    setFallo(false);
    try {
      const nuevo = await desglosar(vista
        ? { jerarquia: vista.jerarquia, nivel_cat: vista.nivel, filtros: vista.filtros } : {});
      setEstado({ base: indicador, abierto: true, desglose: nuevo });
    } catch {
      setFallo(true);
    } finally {
      setOcupado(false);
    }
  };
  const alternar = () => {
    const siguiente = !abierto;
    setEstado({ base: indicador, abierto: siguiente, desglose });
    if (siguiente && !desglose) void pedir();
  };
  const cat = desglose?.categoria;
  const maximo = Math.max(1, ...(desglose?.filas ?? []).map((f) => f.valor ?? 0));
  return (
    <div className="px-5" data-no-imprimir>
      <Button type="button" variant="ghost" size="sm" className="-ml-2 h-7 gap-1 px-2 text-xs text-muted-foreground"
        aria-expanded={abierto} onClick={alternar}>
        {abierto ? <ChevronUp aria-hidden="true" /> : <ChevronsDown aria-hidden="true" />}
        {abierto ? 'Ocultar el detalle' : 'Ver el detalle'}
      </Button>
      {abierto && (
        <div className="mt-2 flex flex-col gap-2" aria-live="polite">
          {cat && (
            <ControlJerarquia categoria={cat} jerarquias={indicador.jerarquias} ocupado={ocupado}
              acciones={{
                alSubir: () => void pedir(subir(cat)), alBajar: () => void pedir(bajar(cat)),
                alIrA: (i) => void pedir(irA(cat, i)),
                alElegirJerarquia: (j) => void pedir({ jerarquia: j, nivel: '', filtros: [] }),
              }} />
          )}
          {fallo && <p className="m-0 text-xs text-destructive">No se pudo cargar el detalle. Probá de nuevo.</p>}
          {desglose && (
            <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
              {desglose.filas.map((f) => {
                const bajable = Boolean(cat?.puede_bajar) && f.categoria !== 'Total';
                const ancho = f.valor === null ? 0 : Math.max(2, (100 * f.valor) / maximo);
                return (
                  <li key={f.categoria}>
                    <button type="button" disabled={!bajable || ocupado}
                      className="flex w-full flex-col gap-0.5 rounded px-1 py-0.5 text-left enabled:hover:bg-muted disabled:cursor-default"
                      onClick={() => cat && void pedir(bajar(cat, f.categoria))}
                      aria-label={bajable ? `${f.categoria}: ver más detalle` : undefined}>
                      <span className="flex items-baseline justify-between gap-2 text-xs">
                        <span className="min-w-0 truncate">{f.categoria}</span>
                        <span className="font-medium tabular-nums">
                          {formatearValor(f.valor, desglose.formato, 'Oculto')}
                        </span>
                      </span>
                      <span className="h-1.5 rounded-full bg-muted" aria-hidden="true">
                        <span className="block h-full rounded-full" style={{ width: `${ancho}%`, background: 'var(--chart-1)' }} />
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
          {desglose?.suprimido && (
            <p className="m-0 flex items-center gap-1 text-xs text-muted-foreground">
              <EyeOff className="size-3" aria-hidden="true" /> Los valores de menos de 5 casos se ocultan.
            </p>
          )}
          {desglose?.nota && <p className="m-0 text-xs text-muted-foreground">{desglose.nota}</p>}
        </div>
      )}
    </div>
  );
}

export function TarjetaIndicador({ indicador, controles, className, desglosar }: {
  indicador: IndicadorMetrica; controles?: ControlesInicio; className?: string;
  /** Con esta función y jerarquías disponibles, la tarjeta ofrece el detalle (roll-up y drill-down). */
  desglosar?: (q: ConsultaNavegacion) => Promise<DesgloseMetrica>;
}) {
  const vacio = indicador.no_medible ? 'No medible' : indicador.suprimido ? '< 5' : 'Sin datos';
  return (
    <Card className={cn('gap-3 py-5', className)}>
      <CardHeader className="px-5">
        <CardDescription>{indicador.titulo}</CardDescription>
        <Acciones titulo={indicador.titulo} controles={controles} />
      </CardHeader>
      <CardContent className="flex items-center justify-between gap-3 px-5">
        <div className="flex min-w-0 flex-col gap-2">
          <CardTitle className="text-3xl font-semibold tabular-nums">
            {formatearValor(indicador.valor, indicador.formato, vacio)}
          </CardTitle>
          <div className="flex flex-wrap items-center gap-1.5">
            <Variacion valor={indicador.variacion} />
            <Marcas suprimido={indicador.suprimido} noMedible={indicador.no_medible}
              estimacion={indicador.clave.startsWith('proyecciones.')} />
          </div>
        </div>
        {indicador.formato === 'porcentaje' && indicador.valor !== null && <Medidor valor={indicador.valor} />}
      </CardContent>
      <CardFooter className="flex-col items-start gap-1 px-5 text-xs text-muted-foreground">
        <span>{indicador.pregunta}</span>
        {indicador.nota && <span>{indicador.nota}</span>}
      </CardFooter>
      {desglosar && !indicador.no_medible && indicador.jerarquias.length > 0 && (
        <DesgloseIndicador indicador={indicador} desglosar={desglosar} />
      )}
    </Card>
  );
}

const ETIQUETA_NIVEL: Record<NivelTiempo, string> = {
  dia: 'Día', semana: 'Semana', mes: 'Mes', trimestre: 'Trimestre', semestre: 'Semestre', anio: 'Año',
  periodo: 'Todo el período',
};

export interface EleccionNivel {
  tiempo?: NivelTiempo | null;
  jerarquia?: string | null;
  nivel_cat?: string | null;
  circular?: 'dona' | 'torta' | null;
}

const fechaCorta = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString('es-AR');

export function TarjetaGrafico({ grafico, controles, className, nivelesValidos, alCambiarNivel, navegar }: {
  grafico: Grafico; controles?: ControlesInicio; className?: string;
  /** Niveles de tiempo válidos para el período; con `alCambiarNivel`, la tarjeta ofrece sus selectores. */
  nivelesValidos?: NivelTiempo[];
  /** Guarda la elección de nivel (persiste entre sesiones) y reemplaza el gráfico. */
  alCambiarNivel?: (eleccion: EleccionNivel) => Promise<void>;
  /** Recalcula el gráfico para navegarlo (subir, bajar, clic, período acotado) sin guardar nada. */
  navegar?: (q: ConsultaNavegacion) => Promise<Grafico>;
}) {
  // Lo navegado se asocia al gráfico base: si la pestaña se recarga (otro período, nivel guardado), se descarta.
  const [nav, setNav] = useState<{ base: Grafico; local: Grafico | null; acotado: { desde: string; hasta: string } | null }>(
    { base: grafico, local: null, acotado: null });
  const vigente = nav.base === grafico;
  const local = vigente ? nav.local : null;
  const acotado = vigente ? nav.acotado : null;
  const setLocal = (l: Grafico | null) => setNav((n) => ({ base: grafico, local: l, acotado: n.base === grafico ? n.acotado : null }));
  const setAcotado = (a: { desde: string; hasta: string } | null) =>
    setNav((n) => ({ base: grafico, local: n.base === grafico ? n.local : null, acotado: a }));
  const [ocupado, setOcupado] = useState(false);

  const g = local ?? grafico;
  const { niveles } = g;
  const cat = niveles.categoria;
  const validos = niveles.validos.length > 0 ? niveles.validos : (nivelesValidos ?? []);
  const exportable = !g.no_medible && g.datos.length > 0;
  const navegable = Boolean(alCambiarNivel || navegar) && !g.no_medible;
  const tiempoPropio = niveles.tiempo_propio ? niveles.tiempo_actual : null;

  /** Navega a una vista de categorías (y, opcional, a un período y un nivel de tiempo). Sin elegir ningún miembro ni
   * acotar el período, la elección se guarda (es una preferencia); si no, es una exploración pasajera. */
  const ir = async (vista: VistaCategoria | null, periodo = acotado, tiempo?: NivelTiempo | null) => {
    setOcupado(true);
    try {
      const sinFiltros = (vista?.filtros.length ?? 0) === 0 && !periodo;
      if (sinFiltros && alCambiarNivel) {
        await alCambiarNivel({
          tiempo: tiempo !== undefined ? tiempo : tiempoPropio, jerarquia: vista?.jerarquia, nivel_cat: vista?.nivel,
          circular: niveles.circular,
        });
        setLocal(null);
        setAcotado(null);
      } else if (navegar) {
        setLocal(await navegar({
          jerarquia: vista?.jerarquia, nivel_cat: vista?.nivel, filtros: vista?.filtros,
          tiempo: tiempo ?? niveles.tiempo_actual, desde: periodo?.desde, hasta: periodo?.hasta,
        }));
        setAcotado(periodo);
      }
    } catch (e) {
      avisarError('No se pudo cambiar la vista del gráfico', e instanceof Error ? e.message : undefined);
    } finally {
      setOcupado(false);
    }
  };

  const abrir = (a: Apertura) => {
    if (a.periodo) {
      const i = validos.findIndex((n) => n === niveles.tiempo_actual);
      const masFino = i > 0 ? validos[i - 1] : niveles.tiempo_actual;
      void ir(cat ? vistaDe(cat) : null, a.periodo, masFino);
    } else if (cat) {
      void ir(bajar(cat, a.categoria ?? a.serie));
    }
  };

  return (
    <Card className={cn('gap-4 py-5', className)}>
      <CardHeader className="px-5">
        <CardTitle className="text-base">{g.titulo}</CardTitle>
        <CardDescription>{g.pregunta}</CardDescription>
        <Acciones titulo={g.titulo} controles={controles} csv={exportable ? () => descargarCsv(g) : undefined} />
      </CardHeader>
      <CardContent className="px-5">
        {navegable && (niveles.tiempo || niveles.circular) && (
          <div className="mb-2 flex flex-wrap items-end gap-3" data-no-imprimir aria-busy={ocupado}>
            {niveles.tiempo && validos.length > 0 && (
              <div className="w-52">
                <Select label="Agrupar por" value={tiempoPropio ?? ''} disabled={ocupado}
                  options={[...(alCambiarNivel ? [{ value: '', label: 'Igual que la pestaña' }] : []),
                    ...validos.map((n) => ({ value: n, label: ETIQUETA_NIVEL[n] }))]}
                  onValueChange={(v) => void ir(cat ? vistaDe(cat) : null, null, (v || null) as NivelTiempo | null)} />
              </div>
            )}
            {niveles.circular && alCambiarNivel && (
              <div className="flex flex-col gap-1.5">
                <span className="text-sm font-medium">Forma</span>
                <SegmentedControl ariaLabel={`Forma del gráfico «${g.titulo}»`} value={niveles.circular}
                  options={[{ value: 'dona', label: 'Dona' }, { value: 'torta', label: 'Torta' }]}
                  onChange={(v) => void alCambiarNivel({ tiempo: tiempoPropio, jerarquia: cat?.jerarquia, nivel_cat: cat?.nivel, circular: v })} />
              </div>
            )}
          </div>
        )}
        {navegable && cat && (
          <ControlJerarquia categoria={cat} jerarquias={niveles.jerarquias} ocupado={ocupado}
            acciones={{
              alSubir: () => void ir(subir(cat)), alBajar: () => void ir(bajar(cat)),
              alIrA: (i) => void ir(irA(cat, i)),
              alElegirJerarquia: (j) => void ir({ jerarquia: j, nivel: '', filtros: [] }),
            }} />
        )}
        {acotado && (
          <div className="mb-2 flex items-center gap-2 text-sm" data-no-imprimir>
            <Badge variant="secondary">Período: {fechaCorta(acotado.desde)} – {fechaCorta(acotado.hasta)}</Badge>
            <Button type="button" variant="ghost" size="sm" className="h-7 px-2" disabled={ocupado}
              onClick={() => void ir(cat ? vistaDe(cat) : null, null, null)}>
              Volver al período completo
            </Button>
          </div>
        )}
        <Marcas estimacion={g.estimacion} suprimido={g.hay_suprimidos} noMedible={g.no_medible} />
        {g.no_medible ? (
          <p className="m-0 mt-3 rounded-md border border-dashed px-4 py-6 text-sm text-muted-foreground">{g.nota}</p>
        ) : (
          <div className="mt-2"><GraficoMetrica grafico={g} alAbrir={navegable ? abrir : undefined} /></div>
        )}
        {navegable && niveles.drill && (
          <p className="m-0 mt-1 text-xs text-muted-foreground" data-no-imprimir>
            Hacé clic en {niveles.drill === 'periodo' ? 'un período' : niveles.drill === 'serie' ? 'una serie' : 'una categoría'} para ver su detalle.
          </p>
        )}
      </CardContent>
      {!g.no_medible && g.nota && (
        <CardFooter className="px-5 text-xs text-muted-foreground">{g.nota}</CardFooter>
      )}
    </Card>
  );
}
