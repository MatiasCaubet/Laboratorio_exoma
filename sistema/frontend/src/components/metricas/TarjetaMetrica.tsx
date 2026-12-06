// Tarjetas del tablero (shadcn Card + Badge + Button + Tooltip): una para indicadores y otra para gráficos.
// Cada una dice qué pregunta responde, marca estimaciones, valores protegidos y lo que no se puede medir, permite
// fijarla en Inicio y, en los gráficos, bajar el dato agregado en CSV (Nielsen N1, N2, N10; Mandel 1).
import { useState, type ReactNode } from 'react';
import {
  ArrowDown, ArrowUp, ChevronDown, ChevronUp, Download, EyeOff, Info, Minus, Pin, PinOff, Sparkles, X,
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
import type { GraficoMetrica as Grafico, IndicadorMetrica, NivelTiempo } from '@/types/metricas';
import { GraficoMetrica } from './GraficoMetrica';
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

export function TarjetaIndicador({ indicador, controles, className }: {
  indicador: IndicadorMetrica; controles?: ControlesInicio; className?: string;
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
    </Card>
  );
}

const ETIQUETA_NIVEL: Record<NivelTiempo, string> = {
  dia: 'Día', semana: 'Semana', mes: 'Mes', trimestre: 'Trimestre', anio: 'Año',
};

export interface EleccionNivel {
  tiempo?: NivelTiempo | null;
  dimension?: string | null;
  circular?: 'dona' | 'torta' | null;
}

/** Selectores del nivel de agregación propio del gráfico (shadcn Select): tiempo y categoría, si los admite. */
function SelectoresNivel({ grafico, validos, alCambiar }: {
  grafico: Grafico; validos: NivelTiempo[]; alCambiar: (eleccion: EleccionNivel) => Promise<void>;
}) {
  const [cambiando, setCambiando] = useState(false);
  const { niveles } = grafico;
  if (!niveles.tiempo && niveles.dimensiones.length === 0 && !niveles.circular) return null;
  const elegir = async (eleccion: EleccionNivel) => {
    setCambiando(true);
    await alCambiar(eleccion);
    setCambiando(false);
  };
  const tiempoPropio = niveles.tiempo_propio ? niveles.tiempo_actual : null;
  const actuales: EleccionNivel = { tiempo: tiempoPropio, dimension: niveles.dimension_actual, circular: niveles.circular };
  return (
    <div className="mb-2 flex flex-wrap items-end gap-3" data-no-imprimir aria-busy={cambiando}>
      {niveles.tiempo && (
        <div className="w-52">
          <Select label="Agrupar por" value={tiempoPropio ?? ''} disabled={cambiando}
            options={[{ value: '', label: 'Igual que la pestaña' },
              ...validos.map((n) => ({ value: n, label: ETIQUETA_NIVEL[n] }))]}
            onValueChange={(v) => void elegir({ ...actuales, tiempo: (v || null) as NivelTiempo | null })} />
        </div>
      )}
      {niveles.dimensiones.length > 0 && (
        <div className="w-44">
          <Select label="Ver por" value={niveles.dimension_actual ?? niveles.dimensiones[0].valor} disabled={cambiando}
            options={niveles.dimensiones.map((d) => ({ value: d.valor, label: d.etiqueta }))}
            onValueChange={(v) => void elegir({ ...actuales, dimension: v })} />
        </div>
      )}
      {niveles.circular && (
        <div className="flex flex-col gap-1.5">
          <span className="text-sm font-medium" id={`forma-${grafico.clave}`}>Forma</span>
          <SegmentedControl ariaLabel={`Forma del gráfico «${grafico.titulo}»`} value={niveles.circular}
            options={[{ value: 'dona', label: 'Dona' }, { value: 'torta', label: 'Torta' }]}
            onChange={(v) => void elegir({ ...actuales, circular: v })} />
        </div>
      )}
    </div>
  );
}

export function TarjetaGrafico({ grafico, controles, className, nivelesValidos, alCambiarNivel }: {
  grafico: Grafico; controles?: ControlesInicio; className?: string;
  /** Niveles de tiempo válidos para el período; con `alCambiarNivel`, la tarjeta ofrece sus selectores. */
  nivelesValidos?: NivelTiempo[];
  alCambiarNivel?: (eleccion: EleccionNivel) => Promise<void>;
}) {
  const exportable = !grafico.no_medible && grafico.datos.length > 0;
  return (
    <Card className={cn('gap-4 py-5', className)}>
      <CardHeader className="px-5">
        <CardTitle className="text-base">{grafico.titulo}</CardTitle>
        <CardDescription>{grafico.pregunta}</CardDescription>
        <Acciones titulo={grafico.titulo} controles={controles} csv={exportable ? () => descargarCsv(grafico) : undefined} />
      </CardHeader>
      <CardContent className="px-5">
        {alCambiarNivel && !grafico.no_medible && (
          <SelectoresNivel grafico={grafico} validos={nivelesValidos ?? []} alCambiar={alCambiarNivel} />
        )}
        <Marcas estimacion={grafico.estimacion} suprimido={grafico.hay_suprimidos} noMedible={grafico.no_medible} />
        {grafico.no_medible ? (
          <p className="m-0 mt-3 rounded-md border border-dashed px-4 py-6 text-sm text-muted-foreground">{grafico.nota}</p>
        ) : (
          <div className="mt-2"><GraficoMetrica grafico={grafico} /></div>
        )}
      </CardContent>
      {!grafico.no_medible && grafico.nota && (
        <CardFooter className="px-5 text-xs text-muted-foreground">{grafico.nota}</CardFooter>
      )}
    </Card>
  );
}
