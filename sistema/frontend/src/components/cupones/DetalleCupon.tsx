import type { ReactNode } from 'react';
import { Button, Modal, StatePill, Tag } from '@/components/ui';
import type { Cupon } from '@/types';
import { codigoEstudio } from '@/lib/formato';
import { cuponVencido, etiquetaEstadoCupon, formatearFechaCupon, varianteEstadoCupon } from './estadoCupon';

/** Vigencia con la marca «Vencido» cuando corresponde. */
export function VigenciaCupon({ cupon }: { cupon: Cupon }) {
  const vencido = cuponVencido(cupon);
  return (
    <span className={vencido ? 'text-error' : undefined}>
      {formatearFechaCupon(cupon.fecha_vencimiento)}
      {vencido && <> <Tag variant="pend">Vencido</Tag></>}
    </span>
  );
}

export function EstadoCupon({ estado }: { estado: string }) {
  return <StatePill variant={varianteEstadoCupon(estado)}>{etiquetaEstadoCupon(estado)}</StatePill>;
}

interface Props {
  cupon: Cupon | null;
  onClose: () => void;
  /** Texto del paciente cuando la pantalla lo resuelve por su cuenta. */
  paciente?: string;
}

/** Detalle de un cupón tal como lo informa el Módulo de cupones (D-19), sincronizado en la base local. */
export function DetalleCupon({ cupon, onClose, paciente }: Props) {
  if (!cupon) return null;
  const nombrePaciente = paciente ?? cupon.paciente_nombre ?? (cupon.id_paciente ? 'Asignado' : null);
  const filas: Array<{ etiqueta: string; valor: ReactNode }> = [
    { etiqueta: 'Código', valor: <span className="codigo">{cupon.codigo}</span> },
    { etiqueta: 'Descuento', valor: `${cupon.porcentaje_descuento}%` },
    { etiqueta: 'Estado', valor: <EstadoCupon estado={cupon.estado} /> },
    { etiqueta: 'Vigencia', valor: <VigenciaCupon cupon={cupon} /> },
    { etiqueta: 'Médico', valor: cupon.medico_nombre || (cupon.id_medico ? `Médico ${cupon.id_medico}` : 'Sin asignar') },
    { etiqueta: 'Paciente', valor: nombrePaciente ?? 'Sin asignar' },
    { etiqueta: 'Aplicado en', valor: cupon.id_estudio_uso ? <span className="font-mono">{codigoEstudio(cupon.id_estudio_uso)}</span> : '—' },
    { etiqueta: 'Creado', valor: formatearFechaCupon(cupon.fecha_creacion) },
    { etiqueta: 'Último cambio', valor: formatearFechaCupon(cupon.fecha_actualizacion) },
  ];
  return (
    <Modal isOpen onClose={onClose} title={`Cupón ${cupon.codigo}`}>
      <dl className="detalle-lista">
        {filas.map((f) => (
          <div key={f.etiqueta}>
            <dt>{f.etiqueta}</dt>
            <dd>{f.valor}</dd>
          </div>
        ))}
      </dl>
      <p className="text-muted text-sm">
        El descuento se aplica cuando el paciente paga el estudio.
      </p>
      <div className="form-acciones">
        <Button variant="secondary" type="button" onClick={onClose}>Cerrar</Button>
      </div>
    </Modal>
  );
}
