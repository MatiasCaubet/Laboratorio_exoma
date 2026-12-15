// Roll-up y drill-down de una métrica (CT del 2026-12-10): miga de pan con la ruta elegida y botones ▲ «Agrupar más»
// y ▼ «Ver más detalle». Con varias jerarquías (geografía, patología, edad…) ofrece elegir cuál usar.
import { ChevronRight, ChevronsDown, ChevronsUp } from 'lucide-react';
import { Select } from '@/components/ui';
import { Button } from '@/components/ui/shadcn/button';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/shadcn/tooltip';
import type { CategoriaNiveles, OpcionJerarquia } from '@/types/metricas';

export interface AccionesJerarquia {
  alSubir: () => void;
  alBajar: () => void;
  /** Vuelve a un nivel de la ruta (miga de pan), descartando lo elegido por debajo. */
  alIrA: (indice: number) => void;
  alElegirJerarquia: (jerarquia: string) => void;
}

function Boton({ etiqueta, deshabilitado, onClick, children }: {
  etiqueta: string; deshabilitado: boolean; onClick: () => void; children: React.ReactNode;
}) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span>
          <Button type="button" variant="outline" size="icon" className="size-8" aria-label={etiqueta}
            disabled={deshabilitado} onClick={onClick}>
            {children}
          </Button>
        </span>
      </TooltipTrigger>
      <TooltipContent>{etiqueta}</TooltipContent>
    </Tooltip>
  );
}

export function ControlJerarquia({ categoria, jerarquias, ocupado, acciones }: {
  categoria: CategoriaNiveles;
  jerarquias: OpcionJerarquia[];
  ocupado?: boolean;
  acciones: AccionesJerarquia;
}) {
  const actual = categoria.niveles.find((n) => n.clave === categoria.nivel);
  // Miga de pan: «Todos» › miembro elegido en cada nivel superior › nivel actual (sin clic).
  const migas = [
    { texto: `Todos (${categoria.etiqueta})`, indice: 0 },
    ...categoria.ruta.map((r, i) => ({ texto: `${r.etiqueta}: ${r.valor}`, indice: i + 1 })),
  ];
  return (
    <div className="mb-2 flex flex-wrap items-end gap-3" data-no-imprimir aria-busy={ocupado}>
      {jerarquias.length > 1 && (
        <div className="w-48">
          <Select label="Ver por" value={categoria.jerarquia} disabled={ocupado}
            options={jerarquias.map((j) => ({ value: j.valor, label: j.etiqueta }))}
            onValueChange={(v) => acciones.alElegirJerarquia(v)} />
        </div>
      )}
      <div className="flex items-center gap-1.5">
        <Boton etiqueta="Agrupar más (subir un nivel)" deshabilitado={!categoria.puede_subir || ocupado === true}
          onClick={acciones.alSubir}><ChevronsUp /></Boton>
        <Boton etiqueta="Ver más detalle (bajar un nivel)" deshabilitado={!categoria.puede_bajar || ocupado === true}
          onClick={acciones.alBajar}><ChevronsDown /></Boton>
      </div>
      <nav aria-label="Ruta de agrupación" className="flex min-w-0 flex-wrap items-center gap-1 pb-1 text-sm">
        {migas.map((m, i) => (
          <span key={m.indice} className="flex items-center gap-1">
            {i > 0 && <ChevronRight className="size-3.5 text-muted-foreground" aria-hidden="true" />}
            <button type="button" className="rounded px-1 text-muted-foreground underline-offset-2 hover:text-foreground hover:underline disabled:no-underline"
              disabled={ocupado} onClick={() => acciones.alIrA(m.indice)}>{m.texto}</button>
          </span>
        ))}
        <ChevronRight className="size-3.5 text-muted-foreground" aria-hidden="true" />
        <span className="font-medium" aria-current="true">Por {actual?.etiqueta.toLowerCase() ?? ''}</span>
      </nav>
    </div>
  );
}
