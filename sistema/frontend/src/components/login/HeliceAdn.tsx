// Doble hélice del login: gira lento sobre su eje vertical, con profundidad (lo de atrás más tenue y fino),
// surcos mayor y menor (las hebras no están a 180°), pares de bases en dos tonos (purina/pirimidina) y una línea
// de lectura que recorre la hélice y hace latir las dos variantes marcadas.
// Se dibuja con requestAnimationFrame tocando atributos por ref (sin re-render de React). Excepción a la skill
// exoma-ux-ui §2.6 («solo color, opacidad y transform»): un giro 3D proyectado obliga a mover la geometría del SVG;
// medido a ~138 fps con ~470 elementos. Con movimiento reducido (preferencia del sistema o de GenomIT) queda un
// cuadro fijo, sin trazado de entrada ni lectura. Los colores están en tokens.css (sección Login).
import { useEffect, useId, useRef } from 'react';

const ARRIBA = 28;
const ABAJO = 412;
const CX = 80;
const RADIO = 42;
const VUELTAS = 3.2;
const SURCO = 2.35; // desfase entre hebras, en radianes: deja un surco mayor y uno menor
const MUESTRAS = 132;
const PARES = 34;
const VARIANTES = [10, 25];
const MS_POR_VUELTA = 24000;
const MS_LECTURA = 9000;
const MS_ENTRADA = 1700;
const FASE_FIJA = 0.7;

/** Bases estables (generador lineal con semilla): purina (A/G) o pirimidina (C/T) en la primera hebra. */
const PURINA = (() => {
  let semilla = 7_302_119;
  return Array.from({ length: PARES }, () => {
    semilla = (semilla * 1103515245 + 12345) % 2147483648;
    return semilla / 2147483648 < 0.5;
  });
})();

const yDe = (t: number) => ARRIBA + t * (ABAJO - ARRIBA);
const anguloDe = (t: number, fase: number) => t * VUELTAS * Math.PI * 2 + fase;
const profundidad = (angulo: number) => (Math.cos(angulo) + 1) / 2; // 0 atrás, 1 adelante
const xDe = (angulo: number) => CX + RADIO * Math.sin(angulo);
const acotar = (v: number) => Math.min(1, Math.max(0, v));


export function HeliceAdn() {
  const idFundido = useId().replace(/:/g, '');
  const svg = useRef<SVGSVGElement>(null);
  const tramos = useRef<SVGLineElement[][]>([[], []]);
  const mitades = useRef<SVGLineElement[][]>([[], []]);
  const nodos = useRef<SVGCircleElement[][]>([[], []]);
  const anillos = useRef<SVGCircleElement[]>([]);
  const lectura = useRef<SVGLineElement>(null);

  useEffect(() => {
    let cuadro = 0;
    let anterior = performance.now();
    let fase = FASE_FIJA;
    let transcurrido = 0; // solo avanza con movimiento
    let estatico = false;
    let visible = true;
    const preferenciaSistema = window.matchMedia('(prefers-reduced-motion: reduce)');
    const movimientoReducido = () =>
      preferenciaSistema.matches || document.documentElement.dataset.movimiento === 'reducido';
    // En móvil el panel visual está oculto: el observador evita medir el layout en cada cuadro.
    const observador = new ResizeObserver(([entrada]) => { visible = entrada.contentRect.height > 0; });
    if (svg.current) observador.observe(svg.current);

    const dibujar = (entrada: number, yLectura: number | null) => {
      const revelado = (t: number) => acotar((entrada * 1.2 - t) / 0.2);

      for (let h = 0; h < 2; h++) {
        const desfase = h === 0 ? 0 : SURCO;
        for (let i = 0; i < MUESTRAS; i++) {
          const t0 = i / MUESTRAS;
          const t1 = (i + 1) / MUESTRAS;
          const a0 = anguloDe(t0, fase + desfase);
          const a1 = anguloDe(t1, fase + desfase);
          const d = profundidad((a0 + a1) / 2);
          const linea = tramos.current[h][i];
          if (!linea) continue;
          linea.setAttribute('x1', xDe(a0).toFixed(2));
          linea.setAttribute('y1', yDe(t0).toFixed(2));
          linea.setAttribute('x2', xDe(a1).toFixed(2));
          linea.setAttribute('y2', yDe(t1).toFixed(2));
          linea.setAttribute('stroke-width', (0.55 + 1.55 * d).toFixed(2));
          linea.setAttribute('stroke-opacity', ((0.14 + 0.8 * d) * revelado(t0)).toFixed(3));
        }
      }

      for (let k = 0; k < PARES; k++) {
        const t = (k + 0.5) / PARES;
        const y = yDe(t);
        const aA = anguloDe(t, fase);
        const aB = anguloDe(t, fase + SURCO);
        const xA = xDe(aA);
        const xB = xDe(aB);
        const xM = (xA + xB) / 2;
        const dA = profundidad(aA);
        const dB = profundidad(aB);
        const cerca = yLectura === null ? 0 : Math.exp(-(((y - yLectura) / 13) ** 2));
        const aparicion = acotar((entrada * 1.2 - t) / 0.12);

        const [mA, mB] = [mitades.current[0][k], mitades.current[1][k]];
        if (mA && mB) {
          mA.setAttribute('x1', xA.toFixed(2)); mA.setAttribute('x2', xM.toFixed(2));
          mB.setAttribute('x1', xM.toFixed(2)); mB.setAttribute('x2', xB.toFixed(2));
          for (const m of [mA, mB]) { m.setAttribute('y1', y.toFixed(2)); m.setAttribute('y2', y.toFixed(2)); }
          const base = 0.1 + 0.36 * ((dA + dB) / 2);
          mA.setAttribute('stroke-opacity', ((base + 0.5 * cerca) * aparicion).toFixed(3));
          mB.setAttribute('stroke-opacity', ((base + 0.5 * cerca) * aparicion).toFixed(3));
        }

        const [nA, nB] = [nodos.current[0][k], nodos.current[1][k]];
        for (const [n, x, d] of [[nA, xA, dA], [nB, xB, dB]] as const) {
          if (!n) continue;
          n.setAttribute('cx', x.toFixed(2));
          n.setAttribute('cy', y.toFixed(2));
          n.setAttribute('r', (0.7 + 1.5 * d).toFixed(2));
          n.setAttribute('fill-opacity', ((0.2 + 0.75 * d + 0.3 * cerca) * aparicion).toFixed(3));
        }

        const iv = VARIANTES.indexOf(k);
        const anillo = anillos.current[iv];
        if (iv >= 0 && anillo) {
          anillo.setAttribute('cx', xM.toFixed(2));
          anillo.setAttribute('cy', y.toFixed(2));
          anillo.setAttribute('r', (4.5 + 7 * cerca).toFixed(2));
          anillo.setAttribute('stroke-opacity', ((0.55 - 0.35 * cerca) * aparicion).toFixed(3));
        }
      }

      const l = lectura.current;
      if (l) {
        l.setAttribute('y1', (yLectura ?? -100).toFixed(2));
        l.setAttribute('y2', (yLectura ?? -100).toFixed(2));
      }
    };

    const paso = (ahora: number) => {
      cuadro = requestAnimationFrame(paso);
      const delta = Math.min(ahora - anterior, 64);
      anterior = ahora;
      if (!visible) return;

      if (movimientoReducido()) {
        if (!estatico) { fase = FASE_FIJA; dibujar(1, null); estatico = true; }
        return;
      }
      estatico = false;
      transcurrido += delta;
      fase += (delta / MS_POR_VUELTA) * Math.PI * 2;

      const entrada = Math.min(1, transcurrido / MS_ENTRADA);
      // La lectura arranca al terminar la entrada: baja en el 70 % del ciclo y descansa el resto.
      let yLectura: number | null = null;
      if (transcurrido > MS_ENTRADA) {
        const ciclo = ((transcurrido - MS_ENTRADA) % MS_LECTURA) / MS_LECTURA;
        if (ciclo < 0.7) yLectura = ARRIBA - 12 + (ciclo / 0.7) * (ABAJO - ARRIBA + 24);
      }
      dibujar(1 - (1 - entrada) ** 3, yLectura);
    };

    cuadro = requestAnimationFrame(paso);
    return () => { cancelAnimationFrame(cuadro); observador.disconnect(); };
  }, []);

  return (
    <svg ref={svg} className="login-helice" viewBox="0 0 160 440" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id={`${idFundido}-g`} x1="0" y1="0" x2="0" y2="1">
          <stop className="helice-fundido-stop" offset="0" stopOpacity="0" />
          <stop className="helice-fundido-stop" offset="0.1" stopOpacity="1" />
          <stop className="helice-fundido-stop" offset="0.9" stopOpacity="1" />
          <stop className="helice-fundido-stop" offset="1" stopOpacity="0" />
        </linearGradient>
        <mask id={`${idFundido}-m`} maskUnits="userSpaceOnUse" x="-40" y="0" width="240" height="440">
          <rect x="-40" y="0" width="240" height="440" fill={`url(#${idFundido}-g)`} />
        </mask>
        {/* En unidades del SVG: una línea horizontal tiene caja de alto cero y el gradiente por caja no se pinta. */}
        <linearGradient id={`${idFundido}-l`} gradientUnits="userSpaceOnUse"
          x1={CX - RADIO - 18} y1="0" x2={CX + RADIO + 18} y2="0">
          <stop className="helice-lectura-stop" offset="0" stopOpacity="0" />
          <stop className="helice-lectura-stop" offset="0.5" stopOpacity="0.7" />
          <stop className="helice-lectura-stop" offset="1" stopOpacity="0" />
        </linearGradient>
      </defs>

      <g mask={`url(#${idFundido}-m)`}>
        {Array.from({ length: PARES }, (_, k) => (
          <g key={k}>
            <line ref={(el) => { if (el) mitades.current[0][k] = el; }}
              className={PURINA[k] ? 'helice-purina' : 'helice-pirimidina'} strokeOpacity="0" />
            <line ref={(el) => { if (el) mitades.current[1][k] = el; }}
              className={PURINA[k] ? 'helice-pirimidina' : 'helice-purina'} strokeOpacity="0" />
          </g>
        ))}
        {[0, 1].map((h) => (
          <g key={h} className={h === 0 ? 'helice-hebra' : 'helice-hebra helice-hebra-2'}>
            {Array.from({ length: MUESTRAS }, (_, i) => (
              <line key={i} ref={(el) => { if (el) tramos.current[h][i] = el; }} strokeOpacity="0" />
            ))}
          </g>
        ))}
        {[0, 1].map((h) => (
          <g key={h} className="helice-nodo">
            {Array.from({ length: PARES }, (_, k) => (
              <circle key={k} ref={(el) => { if (el) nodos.current[h][k] = el; }} r="0" fillOpacity="0" />
            ))}
          </g>
        ))}
        {VARIANTES.map((k, i) => (
          <circle key={k} ref={(el) => { if (el) anillos.current[i] = el; }} className="helice-variante"
            r="0" strokeOpacity="0" />
        ))}
        <line ref={lectura} className="helice-lectura" x1={CX - RADIO - 18} x2={CX + RADIO + 18}
          y1="-100" y2="-100" stroke={`url(#${idFundido}-l)`} />
      </g>
    </svg>
  );
}
