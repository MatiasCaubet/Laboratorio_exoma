import { useRef, type KeyboardEvent } from 'react';

interface Opcion<T extends string> {
  value: T;
  label: string;
}

interface SegmentedControlProps<T extends string> {
  value: T;
  options: Opcion<T>[];
  onChange: (value: T) => void;
  ariaLabel: string;
}

/** Grupo de opciones excluyentes (role="radiogroup") con flechas del teclado, al estilo shadcn ToggleGroup. */
export function SegmentedControl<T extends string>({ value, options, onChange, ariaLabel }: SegmentedControlProps<T>) {
  const grupo = useRef<HTMLDivElement>(null);

  const alTeclear = (evento: KeyboardEvent<HTMLDivElement>) => {
    const delta = evento.key === 'ArrowRight' || evento.key === 'ArrowDown' ? 1
      : evento.key === 'ArrowLeft' || evento.key === 'ArrowUp' ? -1 : 0;
    if (!delta) return;
    evento.preventDefault();
    const actual = options.findIndex((o) => o.value === value);
    const siguiente = (actual + delta + options.length) % options.length;
    onChange(options[siguiente].value);
    grupo.current?.querySelectorAll<HTMLButtonElement>('button')[siguiente]?.focus();
  };

  return (
    <div ref={grupo} className="segmentado" role="radiogroup" aria-label={ariaLabel} onKeyDown={alTeclear}>
      {options.map((opcion) => {
        const elegida = opcion.value === value;
        return (
          <button
            key={opcion.value}
            type="button"
            role="radio"
            aria-checked={elegida}
            tabIndex={elegida ? 0 : -1}
            onClick={() => onChange(opcion.value)}
          >
            {opcion.label}
          </button>
        );
      })}
    </div>
  );
}
