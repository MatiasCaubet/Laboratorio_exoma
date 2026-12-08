// Mapa de Centros de extracción del Turno del Paciente (V07 paso 1, ESC-15 ep. 1). Solo muestra los Centros con
// coordenadas cargadas y no calcula distancias ni rutas. Tocar un marcador elige ese Centro; la lista desplegable de
// la pantalla sigue siendo la alternativa completa y accesible por teclado (Nielsen N6/N7, Mandel 1).
import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Alert } from '@/components/ui';
import { nombreCentro } from '@/services/extracciones';
import type { CentroExtraccion } from '@/types';

type CentroConUbicacion = CentroExtraccion & { lat: number; lon: number };

interface MapaCentrosProps {
  centros: CentroExtraccion[];
  seleccionado: number;
  onElegir: (idCentro: number) => void;
}

const icono = (activo: boolean) => L.divIcon({
  className: 'mapa-marcador',
  html: `<span style="display:block;width:${activo ? 22 : 16}px;height:${activo ? 22 : 16}px;border-radius:50%;`
    + `background:${activo ? 'var(--color-primary)' : 'var(--color-card-bg)'};`
    + `border:3px solid var(--color-primary);box-shadow:var(--shadow-card)"></span>`,
  iconSize: activo ? [22, 22] : [16, 16],
  iconAnchor: activo ? [11, 11] : [8, 8],
});

export function MapaCentros({ centros, seleccionado, onElegir }: MapaCentrosProps) {
  const contenedor = useRef<HTMLDivElement>(null);
  const marcadores = useRef(new Map<number, L.Marker>());
  const elegir = useRef(onElegir);
  const [errorTiles, setErrorTiles] = useState(false);
  const conUbicacion = useMemo(
    () => centros.filter((c): c is CentroConUbicacion => c.lat !== null && c.lon !== null),
    [centros],
  );
  const sinUbicacion = centros.length - conUbicacion.length;

  useEffect(() => {
    elegir.current = onElegir;
  }, [onElegir]);

  useEffect(() => {
    if (!contenedor.current || conUbicacion.length === 0) return;
    setErrorTiles(false);
    const mapa = L.map(contenedor.current, { zoomControl: true, attributionControl: true });
    const tiles = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
    });
    tiles.on('tileerror', () => setErrorTiles(true));
    tiles.addTo(mapa);
    const registro = marcadores.current;
    for (const centro of conUbicacion) {
      const nombre = `${nombreCentro(centro)} (${centro.provincia})`;
      const marcador = L.marker([centro.lat, centro.lon], { icon: icono(false), title: nombre, alt: nombre, keyboard: true })
        .addTo(mapa);
      const tooltip = document.createElement('span');
      tooltip.textContent = nombre;
      marcador.bindTooltip(tooltip);
      marcador.on('click', () => elegir.current(centro.id_centro));
      registro.set(centro.id_centro, marcador);
    }
    mapa.fitBounds(L.latLngBounds(conUbicacion.map((c) => [c.lat, c.lon] as L.LatLngTuple)).pad(0.2),
      { animate: false, maxZoom: 13 });
    return () => {
      registro.clear();
      mapa.remove();
    };
  }, [conUbicacion]);

  useEffect(() => {
    marcadores.current.forEach((marcador, id) => {
      const activo = id === seleccionado;
      marcador.setIcon(icono(activo));
      marcador.setZIndexOffset(activo ? 1000 : 0);
    });
  }, [seleccionado, conUbicacion]);

  if (conUbicacion.length === 0) return null;

  return (
    <div className="flex flex-col gap-2">
      <div
        ref={contenedor}
        role="region"
        aria-label="Mapa de centros de extracción. Tocá un centro para elegirlo."
        className="h-72 w-full rounded-md border border-border"
        style={{ zIndex: 0 }}
      />
      {errorTiles && (
        <Alert variant="warn" role="status">
          No se pudo cargar el mapa base. Podés elegir el centro en la lista.
        </Alert>
      )}
      <p className="m-0 text-sm text-muted-foreground">
        Tocá un centro en el mapa o elegilo en la lista.
        {sinUbicacion > 0 && ` ${sinUbicacion === 1 ? 'Un centro todavía no tiene' : `${sinUbicacion} centros todavía no tienen`} ubicación en el mapa: está${sinUbicacion === 1 ? '' : 'n'} en la lista.`}
      </p>
    </div>
  );
}
