import { Link } from 'react-router-dom';
import { Tag, Button } from '@/components/ui';

export function Parada() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <header style={{ padding: '16px', background: '#12313A', color: '#FFFFFF', display: 'flex', alignItems: 'center', gap: '12px' }}>
        <Link
          to="/transportista/recorrido"
          aria-label="Volver al recorrido"
          style={{ width: '44px', height: '44px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#FFFFFF' }}
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M15 18l-6-6 6-6" />
          </svg>
        </Link>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '2px' }}>
          <span style={{ fontWeight: 600, fontSize: '15px' }}>Parada 3 · [Centro C]</span>
          <span style={{ fontSize: '12px', color: '#C9DEDC' }}>[Dirección] · [Localidad]</span>
        </div>
        <Tag variant="pend">MAQUETA</Tag>
      </header>

      <div style={{ display: 'flex', justifyContent: 'spaceBetween', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
        <span style={{ fontSize: '12px', fontWeight: 600, letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Muestras a recoger</span>
        <Tag variant="bd">1 · BD: muestras del centro</Tag>
      </div>

      <label className="smp" style={{ display: 'flex', gap: '10px', alignItems: 'center', padding: '10px 12px', background: '#fff', border: '1px solid var(--color-border)', borderRadius: '8px', fontSize: '13px', minHeight: '44px' }}>
        <input type="checkbox" defaultChecked />
        <span style={{ flex: 1 }}>[MUE-0021] · [EST-0002]</span>
        <span style={{ fontFamily: 'monospace', fontSize: '12px' }}>[3,0] ml</span>
      </label>

      <label className="smp" style={{ display: 'flex', gap: '10px', alignItems: 'center', padding: '10px 12px', background: '#fff', border: '1px solid var(--color-border)', borderRadius: '8px', fontSize: '13px', minHeight: '44px' }}>
        <input type="checkbox" defaultChecked />
        <span style={{ flex: 1 }}>[MUE-0022] · [EST-0013]</span>
        <span style={{ fontFamily: 'monospace', fontSize: '12px' }}>[2,4] ml</span>
      </label>

      <label className="smp" style={{ display: 'flex', gap: '10px', alignItems: 'center', padding: '10px 12px', background: '#FCEEE2', border: '1px solid #E3A877', borderRadius: '8px', fontSize: '13px', minHeight: '44px' }}>
        <input type="checkbox" defaultChecked />
        <span style={{ flex: 1 }}>[MUE-0023] · [EST-0008] · Pompe urgente</span>
        <span style={{ fontFamily: 'monospace', fontSize: '12px' }}>[2,5] ml</span>
      </label>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '4px' }}>
        <Button variant="primary" type="button" style={{ width: '100%' }}>Marcar recogida (3 muestras)</Button>
        <Tag variant="bd" style={{ alignSelf: 'flex-start' }}>2 · BD: muestra → En transporte al laboratorio central</Tag>
      </div>

      <div style={{ height: '1px', background: 'var(--color-divider)', margin: '4px 0' }} />

      <div style={{ fontSize: '12px', fontWeight: 600, letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Al llegar al laboratorio central</div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <Button variant="secondary" type="button" style={{ width: '100%' }}>Marcar llegada al laboratorio central</Button>
        <Tag variant="bd" style={{ alignSelf: 'flex-start' }}>3 · BD: muestra → Recibida en laboratorio central</Tag>
        <Tag variant="out" style={{ alignSelf: 'flex-start' }}>4 · SALIDA: armado automático de sample sets</Tag>
      </div>

      <div style={{ padding: '12px', borderRadius: '8px', background: '#FFFFFF', border: '1px solid var(--color-border)', fontSize: '12px', lineHeight: 1.5, color: '#2B3440', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        <span style={{ fontWeight: 600, fontSize: '11px', letterSpacing: '.06em', textTransform: 'uppercase', color: '#4A5563' }}>Flujo de datos</span>
        <span><Tag variant="bd">1</Tag> Lectura de las muestras Listo para retirar en este centro.</span>
        <span><Tag variant="bd">2</Tag> Escritura con fecha y hora de la recogida.</span>
        <span><Tag variant="bd">3</Tag> Escritura de la llegada al laboratorio central.</span>
        <span><Tag variant="out">4</Tag> El registro de llegada dispara el armado o completado automático de sample sets, que pueden mezclar transportistas y conservan el origen de cada muestra.</span>
        <span><Tag variant="pend">Deseable</Tag> Seguimiento en mapa y QR alternativo al código.</span>
      </div>
    </div>
  );
}