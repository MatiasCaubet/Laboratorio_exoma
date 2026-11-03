import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import T from "./tiempos.json";
import { C, G, MONO, SANS } from "./estilo";
import {
  CAPAS,
  EJEMPLOS,
  LEYENDAS,
  PUNTOS_LEJANOS,
  TRIGRAMAS,
  TRIGRAMAS_COMPARTIDOS,
  VECINOS,
} from "./datos";

type Ejemplo = (typeof T.ejemplos)[number];
type Paso = Ejemplo["pasos"][number];
type Estado = "espera" | "busca" | "resuelve" | "falla" | "omitida";

const LIM = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const SUAVE = Easing.inOut(Easing.cubic);

const tramo = (f: number, a: number, b: number, de = 0, a2 = 1) =>
  interpolate(f, [a, b], [de, a2], { ...LIM, easing: SUAVE });

const entraSale = (f: number, a: number, b: number, d = 10) =>
  Math.min(tramo(f, a, a + d), 1 - tramo(f, b - d, b));

const alfa = (hex: string, a: number) =>
  hex + Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, "0");

const ejemploEn = (f: number) => T.ejemplos.findIndex((e) => f >= e.inicio && f < e.fin);

const letrasTipeadas = (e: Ejemplo, f: number) =>
  f < e.tipeo ? 0 : Math.min(e.q.length, Math.floor((f - e.tipeo) / e.framesPorLetra) + 1);

const estadoCapa = (i: number, e: Ejemplo, f: number): Estado => {
  const paso = e.pasos.find((p) => p.capa === i);
  if (paso) {
    if (f < paso.llega) return "espera";
    if (f < paso.veredicto) return "busca";
    return paso.resuelve ? "resuelve" : "falla";
  }
  const final = e.pasos[e.pasos.length - 1];
  return final.capa < i && f >= final.veredicto + 14 ? "omitida" : "espera";
};

// ---------- Posición del paquete ----------
type Punto = { x: number; y: number };
const anclaEntrada: Punto = { x: G.capaX + 236, y: G.entradaY + G.entradaAlto / 2 };
const anclaCapa = (i: number): Punto => ({ x: G.capaX + 28, y: G.capaY[i] + 64 + 62 });
const anclaSalida: Punto = { x: G.derX + 24, y: 470 };

const posicionPaquete = (e: Ejemplo, f: number): Punto => {
  const tramos: { t0: number; t1: number; de: Punto; a: Punto }[] = [];
  e.pasos.forEach((p: Paso, k: number) => {
    const ant = e.pasos[k - 1];
    tramos.push({
      t0: k === 0 ? e.lanzamiento : ant.veredicto + 12,
      t1: p.llega,
      de: k === 0 ? anclaEntrada : anclaCapa(ant.capa),
      a: anclaCapa(p.capa),
    });
  });
  const ult = e.pasos[e.pasos.length - 1];
  tramos.push({ t0: e.salida, t1: e.salida + 22, de: anclaCapa(ult.capa), a: anclaSalida });
  for (const t of tramos) {
    if (f < t.t0) return t.de;
    if (f <= t.t1) {
      const k = tramo(f, t.t0, t.t1);
      return { x: t.de.x + (t.a.x - t.de.x) * k, y: t.de.y + (t.a.y - t.de.y) * k };
    }
  }
  return anclaSalida;
};

// ---------- Piezas ----------
const Texto: React.FC<{ s: string; color: string }> = ({ s, color }) => (
  <>
    {s.split("**").map((p, i) =>
      i % 2 ? (
        <span key={i} style={{ color, fontWeight: 700 }}>
          {p}
        </span>
      ) : (
        <span key={i}>{p}</span>
      ),
    )}
  </>
);

const Fondo: React.FC = () => (
  <AbsoluteFill
    style={{
      background: `radial-gradient(1200px 700px at 50% 45%, #13213A 0%, ${C.fondo} 70%)`,
    }}
  >
    <AbsoluteFill
      style={{
        backgroundImage: `radial-gradient(${alfa("#8FA6C8", 0.07)} 1.2px, transparent 1.2px)`,
        backgroundSize: "36px 36px",
      }}
    />
  </AbsoluteFill>
);

const Encabezado: React.FC<{ f: number }> = ({ f }) => {
  const i = ejemploEn(f);
  const sub =
    i >= 0 ? EJEMPLOS[i].subtitulo : f >= T.cierre.inicio ? "RESUMEN" : "UNA CONSULTA · TRES CAPAS ↓";
  const color = i >= 0 ? C.capas[i] : C.capas[0];
  return (
    <div style={{ position: "absolute", left: 70, top: 44 }}>
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 30, color: C.texto, letterSpacing: 2 }}>
        API DE SÍNTOMAS SNOMED CT
      </div>
      <div
        key={sub}
        style={{ fontFamily: SANS, fontWeight: 700, fontSize: 19, color, letterSpacing: 2.5, marginTop: 8 }}
      >
        {sub}
      </div>
    </div>
  );
};

const Progreso: React.FC<{ f: number }> = ({ f }) => {
  const i = ejemploEn(f);
  return (
    <div style={{ position: "absolute", right: 70, top: 56, display: "flex", gap: 14 }}>
      {[0, 1, 2].map((k) => {
        const hecho = f >= T.ejemplos[k].fin;
        const activo = i === k;
        return (
          <div
            key={k}
            style={{
              width: activo ? 54 : 16,
              height: 16,
              borderRadius: 8,
              background: activo || hecho ? C.capas[k] : C.borde,
              opacity: hecho && !activo ? 0.55 : 1,
            }}
          />
        );
      })}
    </div>
  );
};

const Entrada: React.FC<{ f: number }> = ({ f }) => {
  const i = ejemploEn(f);
  const e = i >= 0 ? T.ejemplos[i] : null;
  const n = e ? letrasTipeadas(e, f) : 0;
  const escrito = e ? e.q.slice(0, n) : "";
  const cursor = e && n < e.q.length + 1 && Math.floor(f / 12) % 2 === 0 && f < e.lanzamiento;
  const op = e ? entraSale(f, e.inicio, e.fin, 12) : 0;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: G.capaX,
          top: G.entradaY,
          width: G.capaAncho,
          height: G.entradaAlto,
          borderRadius: 16,
          background: C.panel,
          border: `2px solid ${C.borde}`,
          display: "flex",
          alignItems: "center",
        }}
      >
        <div
          style={{
            marginLeft: 18,
            padding: "8px 14px",
            borderRadius: 10,
            background: C.panelClaro,
            fontFamily: SANS,
            fontWeight: 700,
            fontSize: 17,
            letterSpacing: 1.5,
            color: C.tenue,
            width: 170,
            textAlign: "center",
          }}
        >
          EL MÉDICO ESCRIBE
        </div>
        <div
          style={{
            marginLeft: 26,
            fontFamily: MONO,
            fontSize: 28,
            color: C.texto,
            opacity: op,
            whiteSpace: "pre",
          }}
        >
          {escrito}
          <span style={{ color: C.capas[0], opacity: cursor ? 1 : 0 }}>▍</span>
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          left: G.capaX + 4,
          top: G.entradaY + G.entradaAlto + 10,
          fontFamily: MONO,
          fontSize: 17,
          color: C.muyTenue,
          opacity: op,
          whiteSpace: "pre",
        }}
      >
        GET /terminologia/sintomas?q=
        <span style={{ color: C.tenue }}>{encodeURIComponent(escrito)}</span>
        &limite=3
      </div>
    </>
  );
};

const Cascada: React.FC<{ f: number }> = ({ f }) => {
  const k = tramo(f, T.regla.inicio, T.regla.inicio + 40);
  const y0 = G.capaY[0] + 10;
  const y1 = G.capaY[2] + G.capaAlto - 10;
  const etiqueta = (s: string[], y: number, color: string) => (
    <div
      style={{
        position: "absolute",
        right: 1920 - 470,
        top: y,
        textAlign: "right",
        fontFamily: SANS,
        fontSize: 22,
        lineHeight: 1.3,
        color,
        opacity: k,
      }}
    >
      {s.map((l) => (
        <div key={l}>{l}</div>
      ))}
    </div>
  );
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: 500,
          top: y0,
          width: 6,
          height: (y1 - y0) * k,
          borderRadius: 3,
          background: `linear-gradient(${C.capas[0]}, ${C.capas[1]}, ${C.capas[2]})`,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 491,
          top: y1 - 6,
          width: 0,
          height: 0,
          borderLeft: "12px solid transparent",
          borderRight: "12px solid transparent",
          borderTop: `18px solid ${C.capas[2]}`,
          opacity: tramo(f, T.regla.inicio + 36, T.regla.inicio + 44),
        }}
      />
      {etiqueta(["más barata", "y segura"], y0, C.texto)}
      {etiqueta(["cascada:", "la primera capa", "que resuelve,", "corta"], 495, C.tenue)}
      {etiqueta(["más cara", "y difusa"], y1 - 60, C.texto)}
    </>
  );
};

const ETIQUETA_ESTADO: Record<Estado, { t: string; c: string } | null> = {
  espera: null,
  busca: { t: "evaluando…", c: C.texto },
  resuelve: { t: "✓ RESUELVE", c: C.ok },
  falla: { t: "✗ NO RESUELVE · BAJA", c: C.falla },
  omitida: { t: "no se ejecuta", c: C.tenue },
};

const Capa: React.FC<{ i: number; f: number }> = ({ i, f }) => {
  const { fps } = useVideoConfig();
  const ex = ejemploEn(f);
  const e = ex >= 0 ? T.ejemplos[ex] : null;
  const op = e ? entraSale(f, e.inicio, e.fin, 12) : 0;
  const estado: Estado = e ? estadoCapa(i, e, f) : "espera";
  const aparece = spring({ frame: f - T.intro.capas[i], fps, config: { damping: 18, mass: 0.7 } });
  const color = C.capas[i];
  const brillo =
    estado === "busca" ? 0.55 + 0.25 * Math.sin(f / 4) : estado === "resuelve" ? 0.9 : 0;
  const atenua = estado === "omitida" ? 1 - 0.62 * op : 1;
  const tag = ETIQUETA_ESTADO[estado];
  return (
    <div
      style={{
        position: "absolute",
        left: G.capaX,
        top: G.capaY[i] + (1 - aparece) * 60,
        width: G.capaAncho,
        height: G.capaAlto,
        opacity: Math.min(1, aparece) * atenua,
        borderRadius: 20,
        background: `linear-gradient(135deg, ${alfa(color, 0.13)}, ${C.panel} 55%)`,
        border: `2px solid ${alfa(color, 0.35 + 0.65 * brillo * op)}`,
        boxShadow: `0 0 ${50 * brillo * op}px ${alfa(color, 0.45 * brillo * op)}`,
      }}
    >
      <div style={{ position: "absolute", left: 24, top: 18, display: "flex", alignItems: "center" }}>
        <div
          style={{
            width: 40,
            height: 40,
            borderRadius: 20,
            background: color,
            color: C.fondo,
            fontFamily: SANS,
            fontWeight: 800,
            fontSize: 24,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          {i + 1}
        </div>
        <div style={{ marginLeft: 16, fontFamily: SANS, fontWeight: 800, fontSize: 29, color: C.texto }}>
          {CAPAS[i].nombre}
        </div>
        <div style={{ marginLeft: 18, fontFamily: SANS, fontSize: 19, color: C.tenue }}>{CAPAS[i].que}</div>
      </div>
      {tag && (
        <div
          style={{
            position: "absolute",
            right: 22,
            top: -16,
            padding: "4px 12px",
            borderRadius: 8,
            background: C.fondo,
            border: `1.5px solid ${alfa(tag.c, 0.7)}`,
            fontFamily: SANS,
            fontWeight: 700,
            fontSize: 16,
            letterSpacing: 1.2,
            color: tag.c,
            opacity: op,
          }}
        >
          {tag.t}
        </div>
      )}
      <div style={{ position: "absolute", left: 340, top: 70, width: 456, height: 110, opacity: op }}>
        {e && <Detalle capa={i} ex={ex} e={e} f={f} estado={estado} />}
      </div>
    </div>
  );
};

const Linea: React.FC<{ children: React.ReactNode; color?: string; size?: number }> = ({
  children,
  color = C.texto,
  size = 21,
}) => <div style={{ fontFamily: SANS, fontSize: size, color, lineHeight: 1.35 }}>{children}</div>;

const Medidor: React.FC<{ valor: number; etiqueta: string; color: string }> = ({ valor, etiqueta, color }) => {
  const W = 350;
  const marca = (v: number, t: string) => (
    <div style={{ position: "absolute", left: v * W - 1, top: -6, width: 2, height: 30, background: C.tenue }}>
      <div
        style={{
          position: "absolute",
          top: 30,
          left: -30,
          width: 60,
          textAlign: "center",
          fontFamily: MONO,
          fontSize: 16,
          color: C.tenue,
        }}
      >
        {t}
      </div>
    </div>
  );
  return (
    <div style={{ position: "relative", width: W, height: 18, marginTop: 6 }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 9, background: C.panelClaro }} />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          bottom: 0,
          width: valor * W,
          borderRadius: 9,
          background: color,
        }}
      />
      {marca(0.35, "0,35")}
      {marca(0.8, "0,80")}
      <div
        style={{
          position: "absolute",
          left: W + 18,
          top: -6,
          fontFamily: MONO,
          fontWeight: 700,
          fontSize: 21,
          color,
          whiteSpace: "nowrap",
        }}
      >
        {etiqueta}
      </div>
    </div>
  );
};

const Detalle: React.FC<{ capa: number; ex: number; e: Ejemplo; f: number; estado: Estado }> = ({
  capa,
  ex,
  e,
  f,
  estado,
}) => {
  const paso = e.pasos.find((p) => p.capa === capa);
  if (estado === "omitida")
    return (
      <div style={{ paddingTop: 30 }}>
        <Linea color={C.tenue}>Una capa anterior ya resolvió.</Linea>
      </div>
    );
  if (!paso || estado === "espera") return null;
  const t = f - paso.llega;

  if (capa === 0) {
    const barra = tramo(f, paso.llega, paso.veredicto - 4);
    return (
      <div style={{ paddingTop: 14 }}>
        {estado === "busca" ? (
          <>
            <Linea color={C.tenue}>buscando en el índice de la base…</Linea>
            <div style={{ marginTop: 14, width: 456, height: 8, borderRadius: 4, background: C.panelClaro }}>
              <div style={{ width: `${barra * 100}%`, height: 8, borderRadius: 4, background: C.capas[0] }} />
            </div>
          </>
        ) : estado === "resuelve" ? (
          <>
            <Linea size={24}>
              <span style={{ color: C.ok, fontWeight: 700 }}>✓ coincidencia exacta</span>
            </Linea>
            <Linea color={C.tenue}>
              «{e.q}» = «{EJEMPLOS[ex].tarjeta.termino}»
            </Linea>
          </>
        ) : (
          <>
            <Linea size={24}>
              <span style={{ color: C.falla, fontWeight: 700 }}>✗ sin coincidencia</span>
            </Linea>
            <Linea color={C.tenue}>ni exacta ni por prefijo</Linea>
          </>
        )}
      </div>
    );
  }

  if (capa === 1 && ex === 1) {
    const valor = 0.8333 * tramo(f, paso.llega + 52, paso.veredicto - 6);
    const supera = valor >= 0.8;
    return (
      <div>
        <div style={{ display: "flex", gap: 4 }}>
          {TRIGRAMAS.map((g, k) => {
            const o = tramo(t, 4 + k * 3, 10 + k * 3);
            const comp = k < TRIGRAMAS_COMPARTIDOS;
            return (
              <div
                key={g}
                style={{
                  opacity: o,
                  transform: `translateY(${(1 - o) * 10}px)`,
                  width: 37,
                  height: 30,
                  borderRadius: 6,
                  background: comp ? C.capas[1] : C.texto,
                  color: C.fondo,
                  fontFamily: MONO,
                  fontWeight: 700,
                  fontSize: 14,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                {g}
              </div>
            );
          })}
        </div>
        <div style={{ marginTop: 6, fontFamily: SANS, fontSize: 16, color: C.tenue, opacity: tramo(t, 36, 46) }}>
          <span style={{ color: C.capas[1], fontWeight: 700 }}>■</span> compartido ·{" "}
          <span style={{ color: C.texto, fontWeight: 700 }}>■</span> distinto · + 6 de «dolor», compartidos
        </div>
        <div style={{ marginTop: 14, opacity: tramo(t, 46, 54) }}>
          <Medidor valor={valor} etiqueta={valor.toFixed(2).replace(".", ",")} color={supera ? C.ok : C.capas[1]} />
        </div>
      </div>
    );
  }

  if (capa === 1 && ex === 2) {
    return (
      <div>
        <Linea color={C.tenue}>¿algún síntoma se parece en letras?</Linea>
        <div style={{ marginTop: 22 }}>
          <Medidor valor={0} etiqueta={estado === "falla" ? "< 0,35" : ""} color={C.falla} />
        </div>
      </div>
    );
  }

  if (capa === 2 && ex === 2) {
    const COL = 48;
    const visibles = Math.floor(COL * tramo(t, 8, 48));
    return (
      <div>
        <div style={{ position: "relative", height: 26 }}>
          <div style={{ position: "absolute", opacity: 1 - tramo(t, 56, 64) }}>
            <Linea size={19} color={C.tenue}>
              el texto se convierte en <b style={{ color: C.texto }}>384 números</b> (modelo E5)
            </Linea>
          </div>
          <div style={{ position: "absolute", opacity: tramo(t, 60, 68) }}>
            <Linea size={19} color={C.tenue}>
              y se compara por <b style={{ color: C.texto }}>coseno</b> con 2217 textos
            </Linea>
          </div>
        </div>
        <div
          style={{
            marginTop: 10,
            display: "grid",
            gridTemplateColumns: `repeat(${COL}, 7px)`,
            gridAutoRows: "6px",
            gap: 2,
          }}
        >
          {Array.from({ length: 384 }, (_, k) => {
            const col = k % COL;
            const r = Math.sin(k * 12.9898) * 43758.5453;
            const v = r - Math.floor(r);
            return (
              <div
                key={k}
                style={{
                  width: 7,
                  height: 6,
                  borderRadius: 1.5,
                  background: alfa(v > 0.5 ? C.capas[2] : C.capas[0], 0.25 + 0.75 * Math.abs(v - 0.5) * 2),
                  opacity: col < visibles ? 1 : 0,
                }}
              />
            );
          })}
        </div>
      </div>
    );
  }
  return null;
};

const Paquete: React.FC<{ f: number }> = ({ f }) => {
  const ex = ejemploEn(f);
  if (ex < 0) return null;
  const e = T.ejemplos[ex];
  if (f < e.lanzamiento) return null;
  const p = posicionPaquete(e, f);
  const actual = [...e.pasos].reverse().find((s) => f >= s.llega);
  const color = actual ? C.capas[actual.capa] : C.texto;
  const op = Math.min(tramo(f, e.lanzamiento, e.lanzamiento + 6), 1 - tramo(f, e.salida + 12, e.salida + 22));
  const escala = 1 - 0.3 * tramo(f, e.salida + 8, e.salida + 22);
  return (
    <div
      style={{
        position: "absolute",
        left: p.x,
        top: p.y - 24,
        height: 48,
        padding: "0 16px",
        borderRadius: 12,
        background: C.texto,
        border: `3px solid ${color}`,
        boxShadow: `0 6px 24px ${alfa(color, 0.45)}`,
        display: "flex",
        alignItems: "center",
        fontFamily: MONO,
        fontWeight: 700,
        fontSize: 20,
        color: C.fondo,
        whiteSpace: "pre",
        opacity: op,
        transform: `scale(${escala})`,
        transformOrigin: "left center",
      }}
    >
      {e.q}
    </div>
  );
};

const Espacio: React.FC<{ f: number; e: Ejemplo }> = ({ f, e }) => {
  const paso = e.pasos[2];
  const t0 = paso.llega + 58;
  const op = Math.min(tramo(f, t0, t0 + 12), 1 - tramo(f, e.salida, e.salida + 12));
  if (op <= 0) return null;
  const Q = { x: 205, y: 230 };
  const linea = tramo(f, t0 + 20, paso.veredicto - 6);
  return (
    <div style={{ position: "absolute", left: G.derX, top: 300, width: G.derAncho, height: 460, opacity: op }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: 20,
          background: C.panel,
          border: `2px solid ${alfa(C.capas[2], 0.4)}`,
        }}
      />
      <svg width={G.derAncho} height={460} style={{ position: "absolute", inset: 0 }}>
        {PUNTOS_LEJANOS.map(([x, y], k) => (
          <circle key={k} cx={x + 10} cy={y + 20} r={5} fill={C.muyTenue} />
        ))}
        {VECINOS.map((v, k) => (
          <line
            key={k}
            x1={Q.x}
            y1={Q.y}
            x2={Q.x + (v.x - Q.x) * linea}
            y2={Q.y + (v.y - Q.y) * linea}
            stroke={v.destacado ? C.ok : C.tenue}
            strokeWidth={v.destacado ? 3 : 1.5}
            strokeDasharray={v.destacado ? undefined : "5 5"}
          />
        ))}
        {VECINOS.map((v, k) => (
          <circle key={k} cx={v.x} cy={v.y} r={v.destacado ? 9 : 7} fill={v.destacado ? C.ok : C.capas[2]} />
        ))}
        <circle cx={Q.x} cy={Q.y} r={11} fill={C.texto} stroke={C.capas[2]} strokeWidth={4} />
      </svg>
      {VECINOS.map((v, k) => (
        <div
          key={k}
          style={{
            position: "absolute",
            ...(v.der ? { right: G.derAncho - v.lx } : { left: v.lx }),
            top: v.ly,
            fontFamily: SANS,
            fontSize: 15,
            fontWeight: v.destacado ? 700 : 500,
            color: v.destacado ? C.ok : C.tenue,
            whiteSpace: "nowrap",
            opacity: tramo(linea, 0.6, 1),
          }}
        >
          {v.texto} · {v.sim}
        </div>
      ))}
      <div
        style={{
          position: "absolute",
          right: G.derAncho - Q.x + 8,
          top: Q.y + 14,
          textAlign: "right",
          fontFamily: MONO,
          fontSize: 15,
          color: C.texto,
        }}
      >
        tu consulta
      </div>
      <div
        style={{
          position: "absolute",
          left: 18,
          bottom: 14,
          right: 18,
          fontFamily: SANS,
          fontSize: 16,
          color: C.tenue,
        }}
      >
        Ilustración en 2D · el real: 384 dimensiones
      </div>
    </div>
  );
};

const Fila: React.FC<{ k: string; v: string; mono?: boolean }> = ({ k, v, mono }) => (
  <div style={{ display: "flex", justifyContent: "space-between", marginTop: 10, fontSize: 20 }}>
    <span style={{ fontFamily: SANS, color: C.tenue }}>{k}</span>
    <span style={{ fontFamily: mono ? MONO : SANS, color: C.texto, fontWeight: 600 }}>{v}</span>
  </div>
);

const TarjetaResultado: React.FC<{ ex: number; aparece: number; compacta?: boolean }> = ({
  ex,
  aparece,
  compacta,
}) => {
  const d = EJEMPLOS[ex].tarjeta;
  const capa = T.ejemplos[ex].pasos[T.ejemplos[ex].pasos.length - 1].capa;
  const color = C.capas[capa];
  return (
    <div
      style={{
        borderRadius: 20,
        background: `linear-gradient(160deg, ${alfa(color, 0.2)}, ${C.panel} 60%)`,
        border: `2px solid ${color}`,
        boxShadow: `0 0 40px ${alfa(color, 0.25)}`,
        padding: "22px 26px",
        opacity: Math.min(1, aparece),
        transform: `translateY(${(1 - aparece) * 30}px) scale(${0.94 + 0.06 * aparece})`,
      }}
    >
      <div
        style={{
          display: "inline-block",
          padding: "5px 12px",
          borderRadius: 8,
          background: color,
          color: C.fondo,
          fontFamily: SANS,
          fontWeight: 800,
          fontSize: 15,
          letterSpacing: 1.5,
        }}
      >
        SALE POR LA CAPA {capa + 1}
      </div>
      <div style={{ marginTop: 14, fontFamily: SANS, fontWeight: 800, fontSize: 46, color: C.texto, lineHeight: 1.05 }}>
        {d.termino}
      </div>
      <div style={{ marginTop: 6, fontFamily: MONO, fontSize: 20, color: C.tenue }}>SCTID {d.sctid}</div>
      <div style={{ marginTop: 10 }}>
        <Fila k="estrategia" v={d.estrategia} mono />
        <Fila k="similitud" v={d.similitud} mono />
        <Fila k="origen" v={d.origen} mono />
      </div>
      {d.coincide && (
        <div style={{ marginTop: 12, fontFamily: SANS, fontSize: 18, color: C.texto }}>
          coincide con {d.coincide}
        </div>
      )}
      {!compacta && (
        <div style={{ marginTop: 16, paddingTop: 12, borderTop: `1px solid ${C.borde}` }}>
          <div style={{ fontFamily: SANS, fontSize: 15, color: C.muyTenue, letterSpacing: 1 }}>TAMBIÉN SUGIERE</div>
          {d.tambien.map((x) => (
            <div key={x} style={{ marginTop: 4, fontFamily: SANS, fontSize: 17, color: C.tenue }}>
              {x}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const Derecha: React.FC<{ f: number }> = ({ f }) => {
  const { fps } = useVideoConfig();
  const ex = ejemploEn(f);
  const general = tramo(f, T.intro.capas[0], T.intro.capas[2] + 10);
  const e = ex >= 0 ? T.ejemplos[ex] : null;
  const op = e ? entraSale(f, e.inicio, e.fin, 12) : 1;
  const aparece = e ? spring({ frame: f - (e.salida + 16), fps, config: { damping: 16, mass: 0.8 } }) : 0;
  const mostrarEspera = !e || f < e.salida + 16;
  const espacio = ex === 2 && f >= e!.pasos[2].llega + 58;
  return (
    <div style={{ opacity: general }}>
      <div
        style={{
          position: "absolute",
          left: G.derX,
          top: G.capaY[0],
          fontFamily: SANS,
          fontWeight: 700,
          fontSize: 17,
          letterSpacing: 2,
          color: C.tenue,
        }}
      >
        SUGERENCIA SNOMED CT
      </div>
      {mostrarEspera && !espacio && (
        <div
          style={{
            position: "absolute",
            left: G.derX,
            top: 300,
            width: G.derAncho,
            height: 340,
            borderRadius: 20,
            border: `2px dashed ${C.borde}`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: SANS,
            fontSize: 20,
            color: C.muyTenue,
          }}
        >
          esperando la consulta…
        </div>
      )}
      {e && ex === 2 && <Espacio f={f} e={e} />}
      {e && f >= e.salida + 16 && (
        <div style={{ position: "absolute", left: G.derX, top: 300, width: G.derAncho, opacity: op }}>
          <TarjetaResultado ex={ex} aparece={aparece} />
          <div
            style={{
              marginTop: 18,
              fontFamily: SANS,
              fontSize: 18,
              color: C.tenue,
              opacity: tramo(f, e.salida + 34, e.salida + 46),
            }}
          >
            Son sugerencias: el médico elige.
          </div>
        </div>
      )}
    </div>
  );
};

const Leyenda: React.FC<{ f: number }> = ({ f }) => {
  const actual = LEYENDAS.find(([a, b]) => f >= a && f < b);
  if (!actual) return null;
  const [a, b, s] = actual;
  const ex = ejemploEn(f);
  const op = entraSale(f, a, b, 8);
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        top: 925,
        textAlign: "center",
        fontFamily: SANS,
        fontSize: 34,
        fontWeight: 500,
        color: C.texto,
        opacity: op,
        transform: `translateY(${(1 - op) * 10}px)`,
      }}
    >
      <Texto s={s} color={ex >= 0 ? C.capas[ex] : C.capas[0]} />
    </div>
  );
};

const Intro: React.FC<{ f: number }> = ({ f }) => {
  const { fps } = useVideoConfig();
  const op = 1 - tramo(f, T.intro.tituloSale, T.intro.tituloSale + 22);
  if (op <= 0) return null;
  const s = (d: number) => spring({ frame: f - d, fps, config: { damping: 200 } });
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", opacity: op }}>
      <div style={{ textAlign: "center", transform: `translateY(${-20 * tramo(f, T.intro.tituloSale, 140)}px)` }}>
        <div
          style={{
            fontFamily: SANS,
            fontWeight: 700,
            fontSize: 22,
            letterSpacing: 4,
            color: C.capas[0],
            opacity: s(4),
          }}
        >
          TERMINOLOGÍA CLÍNICA · EDICIÓN ARGENTINA
        </div>
        <div
          style={{
            marginTop: 18,
            fontFamily: SANS,
            fontWeight: 800,
            fontSize: 92,
            color: C.texto,
            opacity: s(10),
            transform: `translateY(${(1 - s(10)) * 30}px)`,
          }}
        >
          API de síntomas SNOMED CT
        </div>
        <div
          style={{
            marginTop: 26,
            display: "flex",
            gap: 26,
            justifyContent: "center",
            fontFamily: SANS,
            fontWeight: 600,
            fontSize: 30,
            color: C.tenue,
          }}
        >
          {["Directa", "Léxica", "Semántica"].map((n, k) => (
            <div
              key={n}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 12,
                opacity: s(34 + k * 12),
                transform: `translateY(${(1 - s(34 + k * 12)) * 20}px)`,
              }}
            >
              <div style={{ width: 16, height: 16, borderRadius: 8, background: C.capas[k] }} />
              Capa {k + 1} · {n}
            </div>
          ))}
        </div>
        <div style={{ marginTop: 40, fontFamily: SANS, fontSize: 28, color: C.texto, opacity: s(76) }}>
          Una consulta, tres capas de búsqueda.
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Cierre: React.FC<{ f: number }> = ({ f }) => {
  const { fps } = useVideoConfig();
  const fondo = tramo(f, T.cierre.inicio + 4, T.cierre.inicio + 22);
  if (fondo <= 0) return null;
  const salida = 1 - tramo(f, T.cierre.fin - 16, T.cierre.fin);
  return (
    <AbsoluteFill style={{ opacity: fondo * salida }}>
      <Fondo />
      <div
        style={{
          position: "absolute",
          top: 120,
          left: 0,
          right: 0,
          textAlign: "center",
          fontFamily: SANS,
          fontWeight: 800,
          fontSize: 56,
          color: C.texto,
        }}
      >
        Una consulta, tres capas
      </div>
      <div style={{ position: "absolute", top: 250, left: 130, right: 130, display: "flex", gap: 50 }}>
        {[0, 1, 2].map((k) => {
          const a = spring({ frame: f - T.cierre.tarjetas[k], fps, config: { damping: 16, mass: 0.8 } });
          return (
            <div key={k} style={{ flex: 1 }}>
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 24,
                  color: C.texto,
                  textAlign: "center",
                  marginBottom: 6,
                  opacity: Math.min(1, a),
                }}
              >
                «{T.ejemplos[k].q}»
              </div>
              <div style={{ textAlign: "center", fontSize: 28, color: C.capas[k], opacity: Math.min(1, a) }}>↓</div>
              <TarjetaResultado ex={k} aparece={a} compacta />
            </div>
          );
        })}
      </div>
      <div
        style={{
          position: "absolute",
          top: 730,
          left: 0,
          right: 0,
          textAlign: "center",
          fontFamily: SANS,
          fontSize: 34,
          color: C.texto,
          opacity: tramo(f, T.cierre.frase, T.cierre.frase + 14),
        }}
      >
        Son sugerencias, no diagnósticos: <b>el médico elige</b>.
      </div>
      <div
        style={{
          position: "absolute",
          top: 810,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          opacity: tramo(f, T.cierre.frase + 12, T.cierre.frase + 26),
        }}
      >
        <div
          style={{
            padding: "16px 28px",
            borderRadius: 14,
            background: C.panel,
            border: `2px solid ${C.borde}`,
            fontFamily: MONO,
            fontSize: 22,
            color: C.tenue,
          }}
        >
          <span style={{ color: C.capas[0], fontWeight: 700 }}>GET</span> …/functions/v1/terminologia/sintomas?q=…
          <span style={{ color: C.muyTenue }}> · </span>X-API-Key: &lt;clave del grupo&gt;
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const VideoCapas: React.FC = () => {
  const f = useCurrentFrame();
  const principal = tramo(f, T.intro.tituloSale + 18, T.intro.capas[0]);
  // La escena de las capas se va antes de que entre el resumen, sin superponerse.
  const escena = 1 - tramo(f, T.cierre.inicio - 12, T.cierre.inicio + 6);
  return (
    <AbsoluteFill style={{ background: C.fondo }}>
      <Audio src={staticFile("audio.wav")} />
      <Fondo />
      <AbsoluteFill style={{ opacity: escena }}>
        <AbsoluteFill style={{ opacity: principal }}>
          <Encabezado f={f} />
          <Progreso f={f} />
          <Entrada f={f} />
          <Cascada f={f} />
        </AbsoluteFill>
        {[0, 1, 2].map((i) => (
          <Capa key={i} i={i} f={f} />
        ))}
        <Derecha f={f} />
        <Paquete f={f} />
        <Leyenda f={f} />
      </AbsoluteFill>
      <Intro f={f} />
      <Cierre f={f} />
    </AbsoluteFill>
  );
};
