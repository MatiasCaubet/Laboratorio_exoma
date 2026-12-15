import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Alert, Card, EmptyState, SectionHeader, Tag } from '@/components/ui';
import type { ParadaOrden } from '@/types';

interface MapaRecorridoProps {
  paradas: ParadaOrden[];
  optimizacionSimulada: boolean | null;
  /** Orden estimado por cercanía desde el laboratorio central. */
  ordenPorCercania?: boolean;
  /** El laboratorio ajustó la Orden a mano (con motivo registrado). */
  ajustada?: boolean;
  /** Laboratorio central: con el orden del servicio de recorridos o por cercanía, el recorrido sale de ahí y vuelve ahí. */
  laboratorio?: { lat: number; lon: number };
}

type PuntoMapa = ParadaOrden & { lat: number; lon: number };

export function MapaRecorrido({ paradas, optimizacionSimulada, ordenPorCercania = false, ajustada = false, laboratorio }: MapaRecorridoProps) {
  const contenedor = useRef<HTMLDivElement>(null);
  const [errorTiles, setErrorTiles] = useState(false);
  const puntos = useMemo(
    () => paradas.filter((parada): parada is PuntoMapa => parada.lat !== null && parada.lon !== null),
    [paradas],
  );
  const faltantes = paradas.length - puntos.length;
  // El laboratorio se dibuja cuando el recorrido parte de ahí: el orden del servicio de recorridos (armado de la Orden
  // del día, origen y destino en el laboratorio), el estimado por cercanía y el ajustado a partir de alguno de ellos.
  const desdeLaboratorio = optimizacionSimulada === false || ordenPorCercania || ajustada;
  const labLat = desdeLaboratorio ? laboratorio?.lat : undefined;
  const labLon = desdeLaboratorio ? laboratorio?.lon : undefined;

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
    const lab = labLat !== undefined && labLon !== undefined ? ([labLat, labLon] as L.LatLngTuple) : null;
    if (lab) {
      const iconoLab = L.divIcon({
        className: 'mapa-marcador',
        html: '<span style="display:flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:6px;background:var(--color-card-bg);color:var(--color-primary);border:2px solid var(--color-primary);box-shadow:var(--shadow-card);font:700 0.75rem var(--font-mono)">LAB</span>',
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      });
      const marcadorLab = L.marker(lab, {
        icon: iconoLab, title: 'Laboratorio central (inicio y fin)', alt: 'Laboratorio central (inicio y fin)',
      }).addTo(mapa);
      const tooltipLab = document.createElement('span');
      tooltipLab.textContent = 'Laboratorio central (inicio y fin)';
      marcadorLab.bindTooltip(tooltipLab);
    }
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
    const trazado = lab ? [lab, ...coordenadas, lab] : coordenadas;
    if (trazado.length > 1) {
      // La línea solo representa secuencia: no es geometría vial ni distancia del recorrido.
      L.polyline(trazado, { color: 'var(--color-primary)', weight: 3, dashArray: '6 6' }).addTo(mapa);
    }
    mapa.fitBounds(L.latLngBounds(trazado).pad(0.2), { animate: false });
    return () => {
      mapa.remove();
    };
  }, [puntos, labLat, labLon]);

  if (puntos.length === 0) {
    return (
      <Card>
        <SectionHeader title="Mapa de paradas" subtitle="El orden de las paradas está fijado y no puede modificarse." />
        <EmptyState titulo="No hay coordenadas para dibujar el mapa">
          Las paradas sin ubicación cargada no aparecen en el mapa; el orden completo está en la lista.
        </EmptyState>
      </Card>
    );
  }

  return (
    <Card>
      <SectionHeader title="Mapa de paradas" subtitle="El orden de las paradas está fijado y no puede modificarse." />
      <div style={{ display: 'flex', gap: 'var(--space-sm)', flexWrap: 'wrap', marginBottom: 'var(--space-md)' }}>
        {ajustada && <Tag variant="api">Orden ajustado por el laboratorio</Tag>}
        {!ajustada && ordenPorCercania && <Tag variant="api">Orden estimado por cercanía al laboratorio</Tag>}
        {!ajustada && !ordenPorCercania && optimizacionSimulada === null && <Tag variant="muted">Orden de paradas sin optimización automática</Tag>}
        {!ajustada && optimizacionSimulada === true && <Tag variant="api">Orden de paradas optimizado (simulación)</Tag>}
        {!ajustada && optimizacionSimulada === false && <Tag variant="api">Orden de paradas optimizado por el servicio de recorridos</Tag>}
      </div>
      <div
        ref={contenedor}
        role="region"
        aria-label="Mapa interactivo de las paradas en su orden"
        style={{ height: '320px', width: '100%', borderRadius: 'var(--radius-md)', zIndex: 0 }}
      />
      {errorTiles && (
        <Alert variant="warn" role="status">
          No se pudo cargar el mapa base de OpenStreetMap. Las paradas siguen disponibles en la lista.
        </Alert>
      )}
      <p className="text-muted" style={{ marginBottom: 0 }}>
        {desdeLaboratorio
          ? 'La línea sale del laboratorio, une las paradas en orden y vuelve al laboratorio; no representa el camino por calles.'
          : 'La línea une las paradas en orden; no representa el camino por calles.'}
      </p>
      {faltantes > 0 && (
        <p className="text-muted" style={{ marginBottom: 0 }}>
          {faltantes} parada(s) sin coordenadas: se muestran únicamente en la lista.
        </p>
      )}
    </Card>
  );
}
