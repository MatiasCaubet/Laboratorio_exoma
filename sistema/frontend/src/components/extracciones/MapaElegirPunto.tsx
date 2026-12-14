// Elegir el punto de un Centro de extracción haciendo clic en el mapa o escribiendo latitud y longitud (alta y edición
// del Administrativo; los campos sirven también sin mouse o si el mapa base no carga). No busca direcciones ni
// geocodifica. Desde D-51 el punto es obligatorio: con él se ordena la Orden del día del transportista
// (Nielsen N3, N5, N9; Mandel 1).
import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Alert, Input } from '@/components/ui';

interface Punto { lat: number; lon: number }

interface MapaElegirPuntoProps {
  punto: Punto | null;
  onCambiar: (punto: Punto | null) => void;
  error?: string;
  disabled?: boolean;
}

const ARGENTINA: L.LatLngTuple = [-38.4, -63.6];

const marcador = () => L.divIcon({
  className: 'mapa-marcador',
  html: '<span style="display:block;width:22px;height:22px;border-radius:50%;background:var(--color-primary);'
    + 'border:3px solid var(--color-card-bg);box-shadow:var(--shadow-card)"></span>',
  iconSize: [22, 22],
  iconAnchor: [11, 11],
});

const redondear = (valor: number) => Math.round(valor * 1e6) / 1e6;

const aTexto = (valor: number | undefined) => (valor === undefined ? '' : String(valor));

/** Devuelve el punto si los dos textos son números en rango; si no, null. */
function puntoDeTextos(lat: string, lon: string): Punto | null {
  const la = Number(lat.replace(',', '.'));
  const lo = Number(lon.replace(',', '.'));
  if (!lat.trim() || !lon.trim() || !Number.isFinite(la) || !Number.isFinite(lo)) return null;
  if (la < -90 || la > 90 || lo < -180 || lo > 180) return null;
  return { lat: redondear(la), lon: redondear(lo) };
}

export function MapaElegirPunto({ punto, onCambiar, error, disabled = false }: MapaElegirPuntoProps) {
  const [textoLat, setTextoLat] = useState(aTexto(punto?.lat));
  const [textoLon, setTextoLon] = useState(aTexto(punto?.lon));
  // El clic en el mapa actualiza los campos; lo escrito a mano actualiza el mapa cuando forma un punto válido, sin
  // reescribir lo que la persona está tecleando (el punto que vino de los campos no vuelve a ellos).
  const desdeCampos = useRef<Punto | null>(null);
  useEffect(() => {
    if (!punto || punto === desdeCampos.current) return;
    setTextoLat(aTexto(punto.lat));
    setTextoLon(aTexto(punto.lon));
  }, [punto]);
  const escribir = (lat: string, lon: string) => {
    setTextoLat(lat);
    setTextoLon(lon);
    desdeCampos.current = puntoDeTextos(lat, lon);
    onCambiar(desdeCampos.current);
  };
  const contenedor = useRef<HTMLDivElement>(null);
  const mapa = useRef<L.Map | null>(null);
  const pin = useRef<L.Marker | null>(null);
  const cambiar = useRef(onCambiar);
  const inicial = useRef(punto);
  const [errorTiles, setErrorTiles] = useState(false);

  useEffect(() => {
    cambiar.current = onCambiar;
  }, [onCambiar]);

  useEffect(() => {
    if (!contenedor.current) return;
    const desde = inicial.current;
    const m = L.map(contenedor.current).setView(desde ? [desde.lat, desde.lon] : ARGENTINA, desde ? 14 : 4);
    const tiles = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
    });
    tiles.on('tileerror', () => setErrorTiles(true));
    tiles.addTo(m);
    m.on('click', (e: L.LeafletMouseEvent) => {
      cambiar.current({ lat: redondear(e.latlng.lat), lon: redondear(e.latlng.lng) });
    });
    mapa.current = m;
    // El mapa se monta dentro de un diálogo: recalcula su tamaño cuando el diálogo ya terminó de abrirse.
    const ajuste = window.setTimeout(() => m.invalidateSize(), 200);
    return () => {
      window.clearTimeout(ajuste);
      pin.current = null;
      mapa.current = null;
      m.remove();
    };
  }, []);

  useEffect(() => {
    const m = mapa.current;
    if (!m) return;
    if (!punto) {
      pin.current?.remove();
      pin.current = null;
      return;
    }
    if (pin.current) pin.current.setLatLng([punto.lat, punto.lon]);
    else pin.current = L.marker([punto.lat, punto.lon], { icon: marcador(), alt: 'Punto del centro', keyboard: false }).addTo(m);
  }, [punto]);

  return (
    <div className="flex flex-col gap-2">
      <div
        ref={contenedor}
        role="region"
        aria-label="Mapa: hacé clic para marcar dónde está el centro."
        className="h-64 w-full rounded-md border border-border"
        style={{ zIndex: 0 }}
      />
      {errorTiles && (
        <Alert variant="warn" role="status">
          No se pudo cargar el mapa base. Podés escribir la latitud y la longitud del centro.
        </Alert>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <Input label="Latitud" required inputMode="decimal" value={textoLat} placeholder="Por ejemplo: -34.92145"
          onChange={(e) => escribir(e.target.value, textoLon)} error={error} disabled={disabled} />
        <Input label="Longitud" required inputMode="decimal" value={textoLon} placeholder="Por ejemplo: -57.95453"
          onChange={(e) => escribir(textoLat, e.target.value)} aria-invalid={error ? true : undefined}
          disabled={disabled} />
      </div>
      <span className="text-sm text-muted-foreground">
        {punto
          ? `Punto marcado: ${punto.lat.toFixed(5)}, ${punto.lon.toFixed(5)}. Con él se ordena el recorrido del transportista.`
          : 'Marcá el centro en el mapa o escribí sus coordenadas: sin ellas no entra en el recorrido del transportista.'}
      </span>
    </div>
  );
}
