// Símbolo de GenomIT (el abanico de trazos a la izquierda de «genomIT»), vectorizado del logo oficial
// (assets/logo-genomit-blanco.png) para pintarlo con el color del tema: el PNG es blanco y no sirve en el tema claro.
// Cada trazo es [x1, y1, x2, y2, grosor] en las coordenadas del PNG (360 × 174).
const TRAZOS: readonly (readonly [number, number, number, number, number])[] = [
  [71.0, 0.5, 68.2, 26.7, 5.7],
  [29.5, 20.5, 40.2, 44.8, 5.6],
  [51.2, 24.5, 67.2, 52.0, 8.2],
  [24.5, 51.3, 51.9, 67.2, 8.3],
  [3.6, 58.7, 25.0, 74.2, 5.6],
  [15.5, 88.0, 45.5, 88.0, 8.0],
  [0.4, 104.8, 26.7, 107.6, 5.6],
  [52.0, 108.6, 24.5, 124.5, 8.3],
  [67.1, 123.7, 51.3, 151.4, 8.3],
  [44.6, 135.6, 20.6, 146.4, 5.7],
  [74.3, 150.6, 58.7, 172.2, 5.6],
];

export function MarcaGenomit({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="-1 -1 78 176" fill="none" stroke="currentColor" aria-hidden="true">
      {TRAZOS.map(([x1, y1, x2, y2, grosor]) => (
        <line key={`${x1}-${y1}`} x1={x1} y1={y1} x2={x2} y2={y2} strokeWidth={grosor} />
      ))}
    </svg>
  );
}
