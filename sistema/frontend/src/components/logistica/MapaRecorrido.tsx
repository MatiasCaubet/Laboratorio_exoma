import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Alert, Card, EmptyState, SectionHeader, Tag } from '@/components/ui';
import type { ParadaOrden } from '@/types';

interface MapaRecorridoProps {
  paradas: ParadaOrden[];
  optimizacionSimulada: boolean | null;
}

type PuntoMapa = ParadaOrden & { lat: number; lon: number };

export function MapaRecorrido({ paradas, optimizacionSimulada }: MapaRecorridoProps) {
  const contenedor = useRef<HTMLDivElement>(null);
  const [errorTiles, setErrorTiles] = useState(false);
  const puntos = useMemo(
    () => paradas.filter((parada): parada is PuntoMapa => parada.lat !== null && parada.lon !== null),
    [paradas],
  );
  const faltantes = paradas.length - puntos.length;

  useEffect(() => {
    if (!contenedor.current || puntos.length === 0) return;
    setErrorTiles(false);
    const mapa = L.map(contenedor.current, { zoomControl: true, attributionControl: true });
    const tiles = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
    });
    tiles.on('tileerror', () => setErrorTiles(true));
    tiles.addTo(mapa);

    const coordenadas = puntos.map((parada) => [parada.lat, parada.lon] as L.LatLngTuple);
    for (const parada of puntos) {
      const icono = L.divIcon({
        className: 'mapa-marcador',
        html: `<span style="display:flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:50%;background:var(--color-primary);color:var(--color-text-light);border:2px solid var(--color-card-bg);box-shadow:var(--shadow-card);font:600 0.8125rem var(--font-mono)">${parada.posicion}</span>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14],
      });
      const marcador = L.marker([parada.lat, parada.lon], {
        icon: icono,
        title: `Parada ${parada.posicion}: ${parada.centro}`,
        alt: `Parada ${parada.posicion}: ${parada.centro}`,
      }).addTo(mapa);
      const tooltip = document.createElement('span');
      tooltip.textContent = `${parada.posicion}. ${parada.centro}`;
      marcador.bindTooltip(tooltip);
    }
    if (coordenadas.length > 1) {
      // La línea solo representa secuencia: no es geometría vial ni distancia del recorrido.
      L.polyline(coordenadas, { color: 'var(--color-primary)', weight: 3, dashArray: '6 6' }).addTo(mapa);
    }
    mapa.fitBounds(L.latLngBounds(coordenadas).pad(0.2), { animate: false });
    return () => {
      mapa.remove();
    };
  }, [puntos]);

  if (puntos.length === 0) {
    return (
      <Card>
        <SectionHeader title="Mapa de paradas" subtitle="Solo lectura · Orden persistido" />
        <EmptyState titulo="No hay coordenadas para dibujar el mapa">
          Las paradas y su orden se muestran en la lista. P-27: mantenimiento de coordenadas pendiente.
        </EmptyState>
      </Card>
    );
  }

  return (
    <Card>
      <SectionHeader title="Mapa de paradas" subtitle="Solo lectura · Orden persistido" />
      <div style={{ display: 'flex', gap: 'var(--space-sm)', flexWrap: 'wrap', marginBottom: 'var(--space-md)' }}>
        <Tag variant="pend">P-11 · Mapa deseable</Tag>
        <Tag variant="pend">P-27 · Coordenadas por mantener</Tag>
        {optimizacionSimulada === null && <Tag variant="muted">P-26 · Orden cargada manualmente</Tag>}
        {optimizacionSimulada === true && <Tag variant="api">Optimización previa simulada</Tag>}
        {optimizacionSimulada === false && <Tag variant="api">Orden devuelta por el servicio</Tag>}
      </div>
      <div
        ref={contenedor}
        role="region"
        aria-label="Mapa interactivo de paradas en el orden persistido"
        style={{ height: '320px', width: '100%', borderRadius: 'var(--radius-md)', zIndex: 0 }}
      />
      {errorTiles && (
        <Alert variant="warn" role="status">
          No se pudo cargar el mapa base de OpenStreetMap. Las paradas siguen disponibles en la lista.
        </Alert>
      )}
      <p className="text-muted" style={{ marginBottom: 0 }}>
        La línea conecta paradas en orden; no representa calles, distancia, duración ni posición actual.
      </p>
      {faltantes > 0 && (
        <p className="text-muted" style={{ marginBottom: 0 }}>
          {faltantes} parada(s) sin coordenadas: se muestran únicamente en la lista.
        </p>
      )}
    </Card>
  );
}
