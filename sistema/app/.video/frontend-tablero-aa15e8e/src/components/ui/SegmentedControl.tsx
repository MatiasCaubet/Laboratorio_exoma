import { ToggleGroup, ToggleGroupItem } from './shadcn/toggle-group';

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

/** Grupo de opciones excluyentes (shadcn ToggleGroup), operable con las flechas del teclado. */
export function SegmentedControl<T extends string>({ value, options, onChange, ariaLabel }: SegmentedControlProps<T>) {
  return (
    <ToggleGroup type="single" variant="outline" value={value} aria-label={ariaLabel}
      onValueChange={(v) => { if (v) onChange(v as T); }} className="flex-wrap">
      {options.map((o) => (
        <ToggleGroupItem key={o.value} value={o.value} className="h-10 px-4 cursor-pointer data-[state=on]:bg-accent data-[state=on]:text-accent-foreground">
          {o.label}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  );
}
