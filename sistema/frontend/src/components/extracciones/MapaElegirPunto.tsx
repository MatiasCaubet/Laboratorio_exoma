// Elegir el punto de un Centro de extracción haciendo clic en el mapa (alta y edición del Administrativo). No busca
// direcciones ni geocodifica: el punto es opcional y se puede quitar (Nielsen N3, Mandel 1).
import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Alert, Button } from '@/components/ui';

interface Punto { lat: number; lon: number }

interface MapaElegirPuntoProps {
  punto: Punto | null;
  onCambiar: (punto: Punto | null) => void;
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

export function MapaElegirPunto({ punto, onCambiar }: MapaElegirPuntoProps) {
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
      {errorTiles && <Alert variant="warn" role="status">No se pudo cargar el mapa base. El centro se puede guardar sin punto.</Alert>}
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted-foreground">
        <span>
          {punto
            ? `Punto marcado: ${punto.lat.toFixed(5)}, ${punto.lon.toFixed(5)}.`
            : 'Sin punto: el centro aparece en la lista del paciente pero no en el mapa.'}
        </span>
        {punto && <Button type="button" size="sm" variant="ghost" onClick={() => onCambiar(null)}>Quitar punto</Button>}
      </div>
    </div>
  );
}
