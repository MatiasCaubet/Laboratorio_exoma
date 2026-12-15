// Dibuja una métrica del tablero con los charts de shadcn/ui (Recharts dentro de ChartContainer), según el tipo que
// manda el backend. Los colores salen de --chart-1..6 (tokens GenomIT, temas claro, oscuro y de contraste alto).
// Cada gráfico lleva una tabla equivalente oculta para lectores de pantalla.
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ComposedChart, Line, LineChart, Pie, PieChart,
  PolarAngleAxis, PolarGrid, Radar, RadarChart, Treemap, XAxis, YAxis,
} from 'recharts';
import {
  ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig,
} from '@/components/ui/shadcn/chart';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/shadcn/table';
import type { FilaMetrica, GraficoMetrica as Grafico } from '@/types/metricas';
import { formatearEje, formatearValor, textoCelda, vacioDe } from './formato';

/** Sin animación con «reducir movimiento» (preferencia del sistema o de GenomIT, data-movimiento en <html>). */
const animar = () => document.documentElement.dataset.movimiento !== 'reducido'
  && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Qué se abrió con un clic: una categoría, una serie o un período (drill-down). */
export interface Apertura {
  categoria?: string;
  serie?: string;
  periodo?: { desde: string; hasta: string };
}
type AlAbrir = (apertura: Apertura) => void;

/** Clic sobre el eje (BarChart, LineChart…): según lo que baja el gráfico, elige la categoría o el período. */
function alClicEje(grafico: Grafico, alAbrir?: AlAbrir) {
  const drill = grafico.niveles.drill;
  if (!alAbrir || (drill !== 'categoria' && drill !== 'periodo')) return undefined;
  return (estado: { activeLabel?: string | number | null }) => {
    const etiqueta = estado?.activeLabel;
    if (etiqueta === undefined || etiqueta === null) return;
    const fila = grafico.datos.find((f) => String(f[grafico.eje]) === String(etiqueta));
    if (!fila) return;
    if (drill === 'periodo') {
      const desde = fila._desde; const hasta = fila._hasta;
      if (typeof desde === 'string' && typeof hasta === 'string') alAbrir({ periodo: { desde, hasta } });
    } else {
      alAbrir({ categoria: String(etiqueta) });
    }
  };
}

/** Clic sobre una serie (barra, línea o área de una serie con miembro): baja dentro de ese miembro. */
function alClicSerie(grafico: Grafico, serie: Grafico['series'][number], alAbrir?: AlAbrir) {
  if (!alAbrir || grafico.niveles.drill !== 'serie' || !serie.valor) return undefined;
  return () => alAbrir({ serie: serie.valor ?? undefined });
}

const color = (i: number) => `var(--chart-${(i % 6) + 1})`;
const clavePara = (texto: string) => `k${texto.normalize('NFD').replace(/[^\w]/g, '').toLowerCase()}`;

function configuracion(grafico: Grafico): ChartConfig {
  return Object.fromEntries(grafico.series.map((s, i) => [s.clave, { label: s.etiqueta, color: color(i) }]));
}

function TablaAccesible({ grafico }: { grafico: Grafico }) {
  return (
    <div className="sr-only"><table>
      <caption>{grafico.titulo}</caption>
      <thead>
        <tr>
          <th scope="col">{grafico.eje_etiqueta}</th>
          {grafico.series.map((s) => <th key={s.clave} scope="col">{s.etiqueta}</th>)}
        </tr>
      </thead>
      <tbody>
        {grafico.datos.map((fila, i) => (
          <tr key={i}>
            <th scope="row">{String(fila[grafico.eje] ?? '')}</th>
            {grafico.series.map((s) => (
              <td key={s.clave}>{textoCelda(fila[s.clave], grafico.formato, vacioDe(grafico.tipo))}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table></div>
  );
}

/** Tooltip de shadcn con el valor formateado; un null se rotula como oculto o sin datos. */
function tooltip(grafico: Grafico, nombreCategoria = false) {
  return (
    <ChartTooltip
      cursor={false}
      content={(
        <ChartTooltipContent
          nameKey={nombreCategoria ? grafico.eje : undefined}
          formatter={(valor, nombre, item) => {
            const etiqueta = grafico.series.find((s) => s.clave === nombre)?.etiqueta ?? String(item?.payload?.[grafico.eje] ?? nombre);
            const texto = Array.isArray(valor)
              ? valor.map((v) => formatearValor(Number(v), grafico.formato)).join(' – ')
              : valor === null || valor === undefined ? 'Oculto o sin datos' : formatearValor(Number(valor), grafico.formato);
            return (
              <div className="flex w-full items-center justify-between gap-3">
                <span className="flex items-center gap-1.5 text-muted-foreground">
                  <span className="size-2.5 shrink-0 rounded-[2px]" style={{ background: item?.color ?? item?.payload?.fill }} />
                  {etiqueta}
                </span>
                <span className="font-mono font-medium tabular-nums text-foreground">{texto}</span>
              </div>
            );
          }}
        />
      )}
    />
  );
}

const ejeCategoria = (texto: unknown, max = 14) => {
  const t = String(texto ?? '');
  return t.length > max ? `${t.slice(0, max - 1)}…` : t;
};

// Con una sola serie la leyenda sobra, salvo que represente un miembro de la jerarquía (p. ej. una familia):
// sin ella no se sabría cuál es.
const conLeyenda = (g: Grafico) => g.series.length > 1 || g.series.some((s) => s.valor != null);

function Barras({ grafico, apiladas, alAbrir }: { grafico: Grafico; apiladas?: boolean; alAbrir?: AlAbrir }) {
  const alClic = alClicEje(grafico, alAbrir);
  return (
    <ChartContainer config={configuracion(grafico)} className={`aspect-auto h-64 w-full ${alClic || grafico.niveles.drill === 'serie' ? '[&_.recharts-bar-rectangle]:cursor-pointer' : ''}`}>
      <BarChart data={grafico.datos} margin={{ left: 4, right: 8, top: 8 }} onClick={alClic}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey={grafico.eje} tickLine={false} axisLine={false} tickMargin={8} interval="preserveStartEnd"
          tickFormatter={(v) => ejeCategoria(v)} />
        <YAxis tickLine={false} axisLine={false} width={48} allowDecimals={grafico.formato !== 'entero'} tickFormatter={(v: number) => formatearEje(v, grafico.formato)} />
        {tooltip(grafico)}
        {conLeyenda(grafico) && <ChartLegend content={<ChartLegendContent />} />}
        {grafico.series.map((s, i) => (
          <Bar isAnimationActive={animar()} key={s.clave} dataKey={s.clave} fill={`var(--color-${s.clave})`} stackId={apiladas ? 'a' : undefined}
            onClick={alClicSerie(grafico, s, alAbrir)}
            radius={apiladas ? (i === grafico.series.length - 1 ? [4, 4, 0, 0] : 0) : 4} />
        ))}
      </BarChart>
    </ChartContainer>
  );
}

function BarrasHorizontales({ grafico, alAbrir }: { grafico: Grafico; alAbrir?: AlAbrir }) {
  const alto = Math.max(160, grafico.datos.length * 36 + 24);
  const alClic = alClicEje(grafico, alAbrir);
  return (
    <ChartContainer config={configuracion(grafico)} className={`aspect-auto w-full ${alClic ? '[&_.recharts-bar-rectangle]:cursor-pointer' : ''}`} style={{ height: alto }}>
      <BarChart data={grafico.datos} layout="vertical" margin={{ left: 4, right: 24 }} onClick={alClic}>
        <CartesianGrid horizontal={false} />
        <XAxis type="number" hide />
        <YAxis dataKey={grafico.eje} type="category" tickLine={false} axisLine={false} width={190}
          tickFormatter={(v) => ejeCategoria(v, 28)} />
        {tooltip(grafico)}
        {grafico.series.map((s) => (
          <Bar isAnimationActive={animar()} key={s.clave} dataKey={s.clave} fill={`var(--color-${s.clave})`} radius={4} />
        ))}
      </BarChart>
    </ChartContainer>
  );
}

function Lineas({ grafico, area, alAbrir }: { grafico: Grafico; area?: boolean; alAbrir?: AlAbrir }) {
  const config = configuracion(grafico);
  const alClic = alClicEje(grafico, alAbrir);
  const ejes = (
    <>
      <CartesianGrid vertical={false} />
      <XAxis dataKey={grafico.eje} tickLine={false} axisLine={false} tickMargin={8} minTickGap={24} />
      <YAxis tickLine={false} axisLine={false} width={48} allowDecimals={grafico.formato !== 'entero'} tickFormatter={(v: number) => formatearEje(v, grafico.formato)} />
      {tooltip(grafico)}
      {conLeyenda(grafico) && <ChartLegend content={<ChartLegendContent />} />}
    </>
  );
  if (area) {
    return (
      <ChartContainer config={config} className="aspect-auto h-64 w-full">
        <AreaChart data={grafico.datos} margin={{ left: 4, right: 8, top: 8 }} onClick={alClic}>
          <defs>
            {grafico.series.map((s) => (
              <linearGradient key={s.clave} id={`relleno-${grafico.clave.replace('.', '-')}-${s.clave}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={`var(--color-${s.clave})`} stopOpacity={0.6} />
                <stop offset="95%" stopColor={`var(--color-${s.clave})`} stopOpacity={0.05} />
              </linearGradient>
            ))}
          </defs>
          {ejes}
          {grafico.series.map((s) => (
            <Area isAnimationActive={animar()} key={s.clave} dataKey={s.clave} type="monotone" stroke={`var(--color-${s.clave})`} strokeWidth={2}
              onClick={alClicSerie(grafico, s, alAbrir)}
              fill={`url(#relleno-${grafico.clave.replace('.', '-')}-${s.clave})`} />
          ))}
        </AreaChart>
      </ChartContainer>
    );
  }
  return (
    <ChartContainer config={config} className="aspect-auto h-64 w-full">
      <LineChart data={grafico.datos} margin={{ left: 4, right: 8, top: 8 }} onClick={alClic}>
        {ejes}
        {grafico.series.map((s) => (
          <Line isAnimationActive={animar()} key={s.clave} dataKey={s.clave} type="monotone" stroke={`var(--color-${s.clave})`} strokeWidth={2}
            onClick={alClicSerie(grafico, s, alAbrir)}
            dot={grafico.datos.length <= 16} />
        ))}
      </LineChart>
    </ChartContainer>
  );
}

/** Real (línea llena), estimado (línea punteada) y rango probable (banda). Es una estimación, no una meta. */
function Proyeccion({ grafico }: { grafico: Grafico }) {
  const config = configuracion(grafico);
  const tiene = (clave: string) => grafico.series.some((s) => s.clave === clave);
  return (
    <ChartContainer config={config} className="aspect-auto h-64 w-full">
      <ComposedChart data={grafico.datos} margin={{ left: 4, right: 8, top: 8 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey={grafico.eje} tickLine={false} axisLine={false} tickMargin={8} minTickGap={20} />
        <YAxis tickLine={false} axisLine={false} width={52} allowDecimals={grafico.formato !== 'entero'} tickFormatter={(v: number) => formatearEje(v, grafico.formato)} />
        {tooltip(grafico)}
        <ChartLegend content={<ChartLegendContent />} />
        {tiene('rango') && (
          <Area isAnimationActive={animar()} dataKey="rango" type="monotone" stroke="none" fill="var(--color-rango)" fillOpacity={0.18} connectNulls={false} />
        )}
        <Line isAnimationActive={animar()} dataKey="real" type="monotone" stroke="var(--color-real)" strokeWidth={2} dot={false} connectNulls={false} />
        {tiene('estimado') && (
          <Line isAnimationActive={animar()} dataKey="estimado" type="monotone" stroke="var(--color-estimado)" strokeWidth={2} strokeDasharray="6 4"
            dot={{ r: 3 }} connectNulls={false} />
        )}
      </ComposedChart>
    </ChartContainer>
  );
}

/** Dona o torta (shadcn chart sobre Recharts Pie): distribuciones de hasta 5 categorías. Las porciones ocultas por
 * privacidad no se dibujan; la nota del gráfico lo avisa. */
function Circular({ grafico, torta, alAbrir }: { grafico: Grafico; torta?: boolean; alAbrir?: AlAbrir }) {
  const serie = grafico.series[0];
  const filas = grafico.datos.filter((f) => typeof f[serie.clave] === 'number' && (f[serie.clave] as number) > 0);
  const config: ChartConfig = Object.fromEntries(grafico.datos.map((f, i) => [
    clavePara(String(f[grafico.eje])), { label: String(f[grafico.eje]), color: color(i) },
  ]));
  const total = filas.reduce((suma, f) => suma + (f[serie.clave] as number), 0);
  const datos = filas.map((f) => ({ ...f, clave: clavePara(String(f[grafico.eje])), fill: `var(--color-${clavePara(String(f[grafico.eje]))})` }));
  return (
    <ChartContainer config={config} className="mx-auto aspect-square h-64">
      <PieChart>
        {tooltip(grafico, true)}
        <Pie isAnimationActive={animar()} data={datos} dataKey={serie.clave} nameKey="clave"
          onClick={grafico.niveles.drill === 'categoria' && alAbrir
            ? (porcion: { payload?: FilaMetrica }) => alAbrir({ categoria: String(porcion.payload?.[grafico.eje] ?? '') })
            : undefined}
          innerRadius={torta ? 0 : '58%'} strokeWidth={torta ? 2 : 4}>
          {datos.map((f) => <Cell key={String(f.clave)} fill={String(f.fill)} />)}
        </Pie>
        {!torta && (
          <>
            <text x="50%" y="48%" textAnchor="middle" dominantBaseline="middle" className="fill-foreground text-2xl font-semibold">
              {formatearValor(total, grafico.formato)}
            </text>
            <text x="50%" y="58%" textAnchor="middle" dominantBaseline="middle" className="fill-muted-foreground text-xs">
              {serie.etiqueta}
            </text>
          </>
        )}
        <ChartLegend content={<ChartLegendContent nameKey="clave" />} className="flex-wrap gap-2" />
      </PieChart>
    </ChartContainer>
  );
}

interface CeldaTreemap {
  x?: number; y?: number; width?: number; height?: number; name?: string; fill?: string; value?: number;
}

/** Celda del treemap: rectángulo con el color de la categoría y su nombre y valor si entran. */
function CeldaTreemapMetrica({ formato, ...celda }: CeldaTreemap & { formato: Grafico['formato'] }) {
  const { x = 0, y = 0, width = 0, height = 0, name = '', fill, value } = celda;
  const entra = width > 70 && height > 34;
  return (
    <g>
      <rect x={x} y={y} width={width} height={height} rx={6} fill={fill} stroke="var(--card)" strokeWidth={2} />
      {entra && (
        <>
          <text x={x + 8} y={y + 18} className="fill-white text-xs font-medium">{ejeCategoria(name, Math.floor(width / 7))}</text>
          <text x={x + 8} y={y + 34} className="fill-white text-xs tabular-nums opacity-90">{formatearValor(value ?? 0, formato)}</text>
        </>
      )}
    </g>
  );
}

/** Treemap (Recharts dentro de ChartContainer de shadcn): distribuciones de más de 5 categorías. */
function TreemapMetrica({ grafico, alAbrir }: { grafico: Grafico; alAbrir?: AlAbrir }) {
  const serie = grafico.series[0];
  const filas = grafico.datos.filter((f) => typeof f[serie.clave] === 'number' && (f[serie.clave] as number) > 0);
  const config: ChartConfig = Object.fromEntries(filas.map((f, i) => [
    clavePara(String(f[grafico.eje])), { label: String(f[grafico.eje]), color: color(i) },
  ]));
  const datos = filas.map((f) => ({
    name: String(f[grafico.eje]), value: f[serie.clave] as number,
    fill: `var(--color-${clavePara(String(f[grafico.eje]))})`,
  }));
  return (
    <ChartContainer config={config} className="aspect-auto h-72 w-full">
      <Treemap data={datos} dataKey="value" nameKey="name" isAnimationActive={animar()}
        onClick={grafico.niveles.drill === 'categoria' && alAbrir
          ? (nodo: { name?: string }) => nodo?.name && alAbrir({ categoria: nodo.name })
          : undefined}
        content={<CeldaTreemapMetrica formato={grafico.formato} />}>
        <ChartTooltip
          content={(
            <ChartTooltipContent
              hideLabel
              formatter={(valor, _nombre, item) => (
                <div className="flex w-full items-center justify-between gap-3">
                  <span className="text-muted-foreground">{String(item?.payload?.name ?? '')}</span>
                  <span className="font-mono font-medium tabular-nums text-foreground">
                    {formatearValor(Number(valor), grafico.formato)}
                  </span>
                </div>
              )}
            />
          )}
        />
      </Treemap>
    </ChartContainer>
  );
}

function RadarMetrica({ grafico }: { grafico: Grafico }) {
  const s = grafico.series[0];
  return (
    <ChartContainer config={configuracion(grafico)} className="mx-auto aspect-square h-64">
      <RadarChart data={grafico.datos}>
        {tooltip(grafico)}
        <PolarAngleAxis dataKey={grafico.eje} />
        <PolarGrid />
        <Radar isAnimationActive={animar()} dataKey={s.clave} fill={`var(--color-${s.clave})`} fillOpacity={0.5} stroke={`var(--color-${s.clave})`} />
      </RadarChart>
    </ChartContainer>
  );
}

function TablaMetrica({ grafico, alAbrir }: { grafico: Grafico; alAbrir?: AlAbrir }) {
  const bajable = grafico.niveles.drill === 'categoria' && Boolean(alAbrir);
  if (grafico.datos.length === 0) {
    return <p className="m-0 py-6 text-center text-sm text-muted-foreground">No hay datos para mostrar.</p>;
  }
  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>{grafico.eje_etiqueta}</TableHead>
            {grafico.series.map((s) => <TableHead key={s.clave} className="text-right">{s.etiqueta}</TableHead>)}
          </TableRow>
        </TableHeader>
        <TableBody>
          {grafico.datos.map((fila: FilaMetrica, i) => (
            <TableRow key={i} className={bajable ? 'cursor-pointer' : undefined}
              onClick={bajable ? () => alAbrir?.({ categoria: String(fila[grafico.eje] ?? '') }) : undefined}>
              <TableCell className="font-medium whitespace-normal">
                {bajable ? (
                  <button type="button" className="text-left underline-offset-2 hover:underline"
                    onClick={(e) => { e.stopPropagation(); alAbrir?.({ categoria: String(fila[grafico.eje] ?? '') }); }}>
                    {String(fila[grafico.eje] ?? '')}
                  </button>
                ) : String(fila[grafico.eje] ?? '')}
              </TableCell>
              {grafico.series.map((s) => (
                <TableCell key={s.clave} className="text-right tabular-nums">
                  {typeof fila[s.clave] === 'string' ? fila[s.clave] as string
                    : textoCelda(fila[s.clave], grafico.formato, vacioDe(grafico.tipo))}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

export function GraficoMetrica({ grafico, alAbrir }: { grafico: Grafico; alAbrir?: AlAbrir }) {
  if (grafico.tipo === 'tabla') return <TablaMetrica grafico={grafico} alAbrir={alAbrir} />;
  const vacio = grafico.datos.length === 0
    || grafico.datos.every((f) => grafico.series.every((s) => !f[s.clave]));
  if (vacio) {
    const todoOculto = grafico.hay_suprimidos
      && grafico.datos.some((f) => grafico.series.some((s) => f[s.clave] === null));
    return (
      <p className="m-0 py-10 text-center text-sm text-muted-foreground">
        {todoOculto
          ? 'Todos los valores de este período tienen menos de 5 casos y se ocultan para proteger la privacidad.'
          : 'Todavía no hay datos en este período.'}
      </p>
    );
  }
  const cuerpo = (() => {
    switch (grafico.tipo) {
      case 'barras_apiladas': return <Barras grafico={grafico} apiladas alAbrir={alAbrir} />;
      case 'barras_horizontales': return <BarrasHorizontales grafico={grafico} alAbrir={alAbrir} />;
      case 'linea': return <Lineas grafico={grafico} alAbrir={alAbrir} />;
      case 'area': return <Lineas grafico={grafico} area alAbrir={alAbrir} />;
      case 'proyeccion': return <Proyeccion grafico={grafico} />;
      case 'dona': return <Circular grafico={grafico} alAbrir={alAbrir} />;
      case 'torta': return <Circular grafico={grafico} torta alAbrir={alAbrir} />;
      case 'treemap': return <TreemapMetrica grafico={grafico} alAbrir={alAbrir} />;
      case 'radar': return <RadarMetrica grafico={grafico} />;
      default: return <Barras grafico={grafico} alAbrir={alAbrir} />;
    }
  })();
  return (
    <>
      <div aria-hidden="true">{cuerpo}</div>
      <TablaAccesible grafico={grafico} />
    </>
  );
}
