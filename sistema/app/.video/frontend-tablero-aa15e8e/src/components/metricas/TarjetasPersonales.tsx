// Tarjetas personalizadas de Inicio (D-41, 2026-12-06): el Director/a elige una medida, un filtro opcional, el período
// y la forma de verla. Diálogo de shadcn con validación junto a cada campo; la tarjeta se puede editar, reordenar y
// borrar (con confirmación). Con filtro por patología solo se usa el período del tablero (privacidad).
import { useState, type ReactNode } from 'react';
import { ChevronDown, ChevronUp, Pencil, Plus, Trash2 } from 'lucide-react';
import { Button, Input, Modal, SegmentedControl, Select, useConfirmar } from '@/components/ui';
import { Button as BotonShadcn } from '@/components/ui/shadcn/button';
import { Card, CardContent } from '@/components/ui/shadcn/card';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/shadcn/tooltip';
import type { OpcionesTarjeta, TarjetaEntrada, TarjetaPersonal } from '@/types/metricas';
import { metricasService, type Periodo } from '@/services/metricas';
import { TarjetaGrafico, TarjetaIndicador } from './TarjetaMetrica';

const SIN_FILTRO = '';
const DEL_TABLERO = 'tablero';
const LARGO_TITULO = 80;

function FormularioTarjeta({ opciones, inicial, alCancelar, alGuardar }: {
  opciones: OpcionesTarjeta;
  inicial: TarjetaEntrada | null;
  alCancelar: () => void;
  alGuardar: (datos: TarjetaEntrada) => Promise<boolean>;
}) {
  const [titulo, setTitulo] = useState(inicial?.titulo ?? '');
  const [medida, setMedida] = useState(inicial?.medida ?? opciones.medidas[0]?.valor ?? '');
  const [dimension, setDimension] = useState(inicial?.filtro_dimension ?? SIN_FILTRO);
  const [valor, setValor] = useState(inicial?.filtro_valor ?? '');
  const [periodo, setPeriodo] = useState(inicial?.periodo_dias ? String(inicial.periodo_dias) : DEL_TABLERO);
  const [visual, setVisual] = useState<TarjetaEntrada['visual']>(inicial?.visual ?? 'numero');
  const [intento, setIntento] = useState(false);
  const [guardando, setGuardando] = useState(false);

  const definicion = opciones.medidas.find((m) => m.valor === medida);
  const dimensiones = opciones.dimensiones.filter((d) => definicion?.filtros.includes(d.valor));
  const dimensionElegida = opciones.dimensiones.find((d) => d.valor === dimension);
  const clinica = Boolean(dimensionElegida?.clinica);

  const errores = {
    titulo: !titulo.trim() ? 'Escribí un título.' : titulo.trim().length > LARGO_TITULO
      ? `El título no puede tener más de ${LARGO_TITULO} caracteres.` : null,
    valor: dimension && !valor ? 'Elegí un valor para el filtro.' : null,
  };

  const cambiarMedida = (v: string) => {
    setMedida(v);
    const filtros = opciones.medidas.find((m) => m.valor === v)?.filtros ?? [];
    if (!filtros.includes(dimension)) { setDimension(SIN_FILTRO); setValor(''); }
  };
  const cambiarDimension = (v: string) => {
    setDimension(v);
    setValor('');
    if (opciones.dimensiones.find((d) => d.valor === v)?.clinica) setPeriodo(DEL_TABLERO);
  };

  const guardar = async () => {
    setIntento(true);
    if (errores.titulo || errores.valor) return;
    setGuardando(true);
    const ok = await alGuardar({
      titulo: titulo.trim(), medida, filtro_dimension: dimension || null, filtro_valor: dimension ? valor : null,
      periodo_dias: periodo === DEL_TABLERO ? null : Number(periodo), visual,
    });
    setGuardando(false);
    if (ok) alCancelar();
  };

  return (
    <form className="flex flex-col gap-4" noValidate onSubmit={(e) => { e.preventDefault(); void guardar(); }}>
      <Input label="Título" required maxLength={LARGO_TITULO} value={titulo} onChange={(e) => setTitulo(e.target.value)}
        placeholder="Ej.: Estudios de Fabry" error={intento ? errores.titulo ?? undefined : undefined} />
      <Select label="Qué medir" value={medida} onValueChange={cambiarMedida}
        options={opciones.medidas.map((m) => ({ value: m.valor, label: m.etiqueta }))} />
      <div className="grid gap-4 sm:grid-cols-2">
        <Select label="Filtrar por" value={dimension} onValueChange={cambiarDimension}
          options={[{ value: SIN_FILTRO, label: 'Sin filtro' },
            ...dimensiones.map((d) => ({ value: d.valor, label: d.etiqueta }))]}
          helperText={dimensiones.length === 0 ? 'Esta medida no admite filtros.' : undefined}
          disabled={dimensiones.length === 0} />
        {dimension && (
          <Select label={dimensionElegida?.etiqueta ?? 'Valor'} value={valor} onValueChange={setValor}
            placeholder="Elegí un valor" error={intento ? errores.valor ?? undefined : undefined}
            options={(dimensionElegida?.valores ?? []).map((v) => ({ value: v, label: v }))} />
        )}
      </div>
      <Select label="Período" value={periodo} onValueChange={setPeriodo} disabled={clinica}
        helperText={clinica ? 'Con filtro por patología se usa el período del tablero, para proteger la privacidad.' : undefined}
        options={[{ value: DEL_TABLERO, label: 'El del tablero' },
          ...opciones.periodos.map((d) => ({ value: String(d), label: `Últimos ${d} días` }))]} />
      <div className="flex flex-col gap-1.5">
        <span className="text-sm font-medium">Cómo verla</span>
        <SegmentedControl<TarjetaEntrada['visual']> ariaLabel="Forma de la tarjeta" value={visual}
          options={[{ value: 'numero', label: 'Número' }, { value: 'linea', label: 'Línea de tiempo' }]}
          onChange={(v) => setVisual(v)} />
      </div>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" onClick={alCancelar}>Cancelar</Button>
        <Button type="submit" variant="primary" isLoading={guardando}>Guardar tarjeta</Button>
      </div>
    </form>
  );
}

function Accion({ etiqueta, onClick, children }: { etiqueta: string; onClick: () => void; children: ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <BotonShadcn type="button" variant="ghost" size="icon" className="size-8 text-muted-foreground hover:text-foreground"
          aria-label={etiqueta} onClick={onClick}>
          {children}
        </BotonShadcn>
      </TooltipTrigger>
      <TooltipContent>{etiqueta}</TooltipContent>
    </Tooltip>
  );
}

export function TarjetasPersonales({ tarjetas, opciones, cargando, periodo, alCrear, alEditar, alEliminar, alOrdenar }: {
  tarjetas: TarjetaPersonal[] | null;
  opciones: OpcionesTarjeta | null;
  cargando: boolean;
  periodo: Periodo;
  alCrear: (datos: TarjetaEntrada) => Promise<boolean>;
  alEditar: (id: number, datos: TarjetaEntrada) => Promise<boolean>;
  alEliminar: (id: number) => Promise<void>;
  alOrdenar: (ids: number[]) => Promise<void>;
}) {
  const confirmar = useConfirmar();
  const [editando, setEditando] = useState<TarjetaPersonal | 'nueva' | null>(null);
  const lista = tarjetas ?? [];
  const limite = opciones?.limite ?? 8;

  const mover = (indice: number, delta: number) => {
    const ids = lista.map((t) => t.id_tarjeta);
    [ids[indice], ids[indice + delta]] = [ids[indice + delta], ids[indice]];
    void alOrdenar(ids);
  };
  const eliminar = async (t: TarjetaPersonal) => {
    const ok = await confirmar({
      titulo: `¿Borrar la tarjeta «${t.titulo}»?`,
      descripcion: 'Se borra solo la tarjeta; los datos no cambian. Podés volver a crearla cuando quieras.',
      confirmar: 'Borrar tarjeta', peligro: true,
    });
    if (ok) await alEliminar(t.id_tarjeta);
  };

  return (
    <section aria-labelledby="titulo-mis-tarjetas" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 id="titulo-mis-tarjetas" className="m-0 text-base font-semibold">Mis tarjetas</h3>
          <p className="m-0 text-sm text-muted-foreground">Datos puntuales que elegiste seguir ({lista.length} de {limite}).</p>
        </div>
        <Button onClick={() => setEditando('nueva')} disabled={!opciones || lista.length >= limite}>
          <Plus aria-hidden="true" /> Nueva tarjeta
        </Button>
      </div>
      {!cargando && lista.length === 0 && (
        <Card className="py-6"><CardContent className="px-5 text-center text-sm text-muted-foreground">
          Todavía no creaste tarjetas. Por ejemplo: estudios de una patología, recaudación por Mercado Pago o inasistencias
          de un centro.
        </CardContent></Card>
      )}
      <div className="grid grid-flow-row-dense gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {lista.map((t, i) => {
          const acciones = (
            <div className="flex items-center gap-0.5" data-no-imprimir>
              {i > 0 && <Accion etiqueta={`Subir «${t.titulo}»`} onClick={() => mover(i, -1)}><ChevronUp /></Accion>}
              {i < lista.length - 1 && <Accion etiqueta={`Bajar «${t.titulo}»`} onClick={() => mover(i, 1)}><ChevronDown /></Accion>}
              <Accion etiqueta={`Editar «${t.titulo}»`} onClick={() => setEditando(t)}><Pencil /></Accion>
              <Accion etiqueta={`Borrar «${t.titulo}»`} onClick={() => void eliminar(t)}><Trash2 /></Accion>
            </div>
          );
          return (
            <div key={t.id_tarjeta} className={t.grafico ? 'flex flex-col gap-1 sm:col-span-2' : 'flex flex-col gap-1'}>
              <div className="flex items-center justify-between gap-2 px-1">
                <span className="truncate text-xs text-muted-foreground" title={t.descripcion}>{t.descripcion}</span>
                {acciones}
              </div>
              {t.indicador && (
                <TarjetaIndicador indicador={t.indicador} className="flex-1"
                  desglosar={(q) => metricasService.desgloseTarjeta(t.id_tarjeta, q, periodo)} />
              )}
              {t.grafico && (
                <TarjetaGrafico grafico={t.grafico} className="flex-1"
                  navegar={async (q) => {
                    const r = await metricasService.tarjeta(t.id_tarjeta, q, periodo);
                    if (!r.grafico) throw new Error('La tarjeta no es un gráfico.');
                    return r.grafico;
                  }} />
              )}
            </div>
          );
        })}
      </div>
      {editando && opciones && (
        <Modal isOpen onClose={() => setEditando(null)} size="sm"
          title={editando === 'nueva' ? 'Nueva tarjeta' : 'Editar tarjeta'}
          description="Elegí qué medir, si querés filtrarlo y cómo verlo. Siempre se muestran totales, nunca pacientes.">
          <FormularioTarjeta opciones={opciones} inicial={editando === 'nueva' ? null : editando}
            alCancelar={() => setEditando(null)}
            alGuardar={(datos) => (editando === 'nueva' ? alCrear(datos) : alEditar(editando.id_tarjeta, datos))} />
        </Modal>
      )}
    </section>
  );
}
