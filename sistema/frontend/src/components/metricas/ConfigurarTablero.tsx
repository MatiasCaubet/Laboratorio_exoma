// Configuración propia del tablero (D-41): período por defecto y umbrales de las alertas. Son criterio de cada
// Director/a, no plazos ni reglas del laboratorio. Diálogo de shadcn con validación junto a cada campo (Nielsen N5, N9).
import { useState } from 'react';
import { Button, Input, Modal, Select } from '@/components/ui';
import { soloDigitos, validarEntero } from '@/lib/validaciones';
import type { InicioTablero } from '@/types/metricas';

export interface ConfiguracionTablero {
  periodo_dias: number;
  umbral_estancado_dias: number;
  umbral_lote_dias: number;
  umbral_inasistencia_pct: number;
}

const PERIODOS = [
  { value: '30', label: 'Últimos 30 días' },
  { value: '90', label: 'Últimos 90 días' },
  { value: '180', label: 'Últimos 6 meses' },
  { value: '365', label: 'Últimos 12 meses' },
];

export function ConfigurarTablero({ abierto, inicio, alCerrar, alGuardar }: {
  abierto: boolean;
  inicio: InicioTablero;
  alCerrar: () => void;
  alGuardar: (config: ConfiguracionTablero) => Promise<boolean>;
}) {
  const [periodo, setPeriodo] = useState(String(inicio.periodo_dias));
  const [estancado, setEstancado] = useState(String(inicio.umbral_estancado_dias));
  const [lote, setLote] = useState(String(inicio.umbral_lote_dias));
  const [inasistencia, setInasistencia] = useState(String(inicio.umbral_inasistencia_pct));
  const [guardando, setGuardando] = useState(false);
  const [intento, setIntento] = useState(false);

  const errores = {
    estancado: validarEntero(estancado, 'el umbral de estancados', 1, 365),
    lote: validarEntero(lote, 'el umbral de lotes', 1, 365),
    inasistencia: validarEntero(inasistencia, 'el umbral de inasistencia', 1, 100),
  };
  const opciones = PERIODOS.some((p) => p.value === periodo)
    ? PERIODOS : [...PERIODOS, { value: periodo, label: `Últimos ${periodo} días` }];

  const guardar = async () => {
    setIntento(true);
    if (Object.values(errores).some(Boolean)) return;
    setGuardando(true);
    const ok = await alGuardar({
      periodo_dias: Number(periodo), umbral_estancado_dias: Number(estancado), umbral_lote_dias: Number(lote),
      umbral_inasistencia_pct: Number(inasistencia),
    });
    setGuardando(false);
    if (ok) alCerrar();
  };

  return (
    <Modal isOpen={abierto} onClose={alCerrar} title="Configurar tablero" size="sm"
      description="Tu período por defecto y cuándo mostrar una alerta. Son criterios tuyos, no plazos del laboratorio.">
      <form className="flex flex-col gap-4" noValidate onSubmit={(e) => { e.preventDefault(); void guardar(); }}>
        <Select label="Período por defecto" value={periodo} options={opciones} onValueChange={setPeriodo}
          helperText="Se usa al abrir el tablero sin elegir otro período." />
        <Input label="Estudios estancados: más de (días)" inputMode="numeric" maxLength={3} value={estancado}
          onChange={(e) => setEstancado(soloDigitos(e.target.value, 3))} error={intento ? errores.estancado ?? undefined : undefined} />
        <Input label="Lote abierto demorado: más de (días)" inputMode="numeric" maxLength={3} value={lote}
          onChange={(e) => setLote(soloDigitos(e.target.value, 3))} error={intento ? errores.lote ?? undefined : undefined} />
        <Input label="Inasistencia alta en un centro: más de (%)" inputMode="numeric" maxLength={3} value={inasistencia}
          onChange={(e) => setInasistencia(soloDigitos(e.target.value, 3))}
          error={intento ? errores.inasistencia ?? undefined : undefined} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={alCerrar}>Cancelar</Button>
          <Button type="submit" variant="primary" isLoading={guardando}>Guardar</Button>
        </div>
      </form>
    </Modal>
  );
}
