import { Link } from 'react-router-dom';
import { Tag, StatePill } from '@/components/ui';

const mockParadas = [
  { orden: 1, centro: 'Centro de extracción A', muestras: 3, estado: 'Recogida', hora: '09:15' },
  { orden: 2, centro: 'Centro de extracción B', muestras: 2, estado: 'Recogida', hora: '10:30' },
  { orden: 3, centro: 'Centro de extracción C', muestras: 4, estado: 'Siguiente', hora: '—', pompe: true },
  { orden: 4, centro: 'Centro de extracción D', muestras: 1, estado: 'Pendiente', hora: '—' },
  { orden: 5, centro: 'Laboratorio central · La Plata', muestras: 'Entrega de todas las muestras', estado: 'Final', hora: '—' },
];

export function Recorrido() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <header style={{ padding: '16px', background: '#12313A', color: '#FFFFFF', display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontWeight: 600, fontSize: '15px' }}>Recorrido de hoy</span>
          <Tag variant="pend">MAQUETA</Tag>
        </div>
        <span style={{ fontSize: '12px', color: '#C9DEDC' }}>Transportista · [Provincia] · [dd/mm/aaaa]</span>
      </header>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '8px' }}>
        <Tag variant="bd">1 · BD: orden fija del día</Tag>
        <Tag variant="api">2 · API bot: muestras listas</Tag>
      </div>

      <div style={{ position: 'relative', height: '150px', borderRadius: '8px', background: '#E9EFEC', border: '1px solid var(--color-border)', overflow: 'hidden' }}>
        <div style={{ position: 'absolute', left: '10%', top: '70%', width: '30%', height: '4px', background: '#0F5F63', transform: 'rotate(-30deg)', transformOrigin: 'left' }} />
        <div style={{ position: 'absolute', left: '36%', top: '52%', width: '34%', height: '4px', background: '#0F5F63', transform: 'rotate(20deg)', transformOrigin: 'left' }} />
        <div style={{ position: 'absolute', left: '66%', top: '64%', width: '22%', height: '4px', background: '#9AA6A3', transform: 'rotate(-50deg)', transformOrigin: 'left' }} />
        <span style={{ position: 'absolute', left: '8px', bottom: '8px', fontSize: '11px', background: '#FFFFFF', padding: '3px 6px', borderRadius: '4px' }}>[Mapa del recorrido]</span>
        <Tag variant="api" style={{ position: 'absolute', right: '8px', top: '8px' }}>3 · API rutas <span style={{ color: '#6B4F00' }}>P-11</span></Tag>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', color: '#4A5563' }}>
        <span>5 paradas · 2 completadas</span>
        <span>Destino final: Laboratorio central</span>
      </div>

      {mockParadas.map((parada) => (
        <Link
          key={parada.orden}
          to={`/transportista/recorrido/${parada.orden}`}
          className="stop"
          style={{
            border: parada.estado === 'Siguiente' ? '2px solid #0F5F63' : '1px solid var(--color-border)',
          }}
        >
          <span
            className={`num ${parada.estado === 'Recogida' ? 'done' : parada.estado === 'Final' ? 'final' : parada.estado === 'Siguiente' ? 'current' : ''}`}
          >
            {parada.estado === 'Recogida' ? '✓' : parada.estado === 'Final' ? '5' : parada.orden}
          </span>
          <span style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '2px' }}>
            <span style={{ fontWeight: 600, fontSize: '14px' }}>{parada.centro}</span>
            <span style={{ fontSize: '12px', color: '#4A5563' }}>
              {parada.muestras} {parada.estado === 'Recogida' ? `· recogidas [${parada.hora}]` : '· muestras listas para retirar'}
              {parada.pompe && <Tag variant="urgent" style={{ marginLeft: '8px', fontSize: '10px' }}>Pompe urgente</Tag>}
            </span>
          </span>
          <StatePill variant={parada.estado === 'Siguiente' ? 'default' : parada.estado === 'Recogida' ? 'success' : 'muted'} style={{ whiteSpace: 'nowrap' }}>
            {parada.estado}
          </StatePill>
        </Link>
      ))}

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura del orden fijo diario asignado al transportista y a su provincia.</span>
        <span><Tag variant="api">2</Tag> Muestras marcadas Listo para retirar a partir del aviso del centro por el bot.</span>
        <span><Tag variant="api">3</Tag> Ruta más corta: deseable, sujeta a confirmación (P-11).</span>
      </div>
    </div>
  );
}