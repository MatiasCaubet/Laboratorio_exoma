import { Card, SectionHeader, Tag, StatePill, Button, Input, Label } from '@/components/ui';

export function Envios() {
  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Envío del lote [SS-0031] a la Facility de secuenciación</h1>
        <p className="page-subtitle">10 muestras · [dd/mm/aaaa] <Tag variant="bd">1 · BD: sample set + estudios</Tag></p>
      </div>

      <Card>
        <SectionHeader title="Paso 1 · Autorización del Ministerio de Salud (automática)" tag={<Tag variant="out">2 · SALIDA → API Ministerio de Salud</Tag>} />
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px', marginBottom: '12px' }}>
          <Card>
            <Label>CSV del lote</Label>
            <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '8px' }}>
              Generado y enviado por El sistema con la información del lote.
            </p>
            <p style={{ fontSize: '13px' }}>
              <a href="#" style={{ color: '#0F5F63' }}>lote_[SS-0031].csv</a> ·{' '}
              <StatePill variant="muted">Enviado [dd/mm hh:mm]</StatePill>
            </p>
          </Card>
          <Card>
            <Label>PDF de autorización</Label>
            <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '8px' }}>
              Respuesta de la API del Ministerio, asociada al lote y a sus estudios.
            </p>
            <p style={{ fontSize: '13px' }}>
              <a href="#" style={{ color: '#0F5F63' }}>autorizacion_[SS-0031].pdf</a> ·{' '}
              <Tag variant="api">3 · API ← Ministerio</Tag>
            </p>
          </Card>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          Vista de solo lectura: la integración es automática.
          <Tag variant="pend">P-23</Tag> Eventual intervención administrativa: a definir.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Paso 2 · Sample set sellado" tag={<Tag variant="bd">4 · BD: estado del lote</Tag>} />
        <p style={{ fontSize: '14px', marginBottom: '8px' }}>
          <StatePill variant="success">Sample set sellado</StatePill> [dd/mm/aaaa] · Un lote sellado no se reabre.
        </p>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="pend">P-18</Tag> Quién realiza el cierre físico y qué señal registra el sellado: a definir.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Paso 3 · Programar retiro FedEx" tag={<Tag variant="out">5 · SALIDA → FedEx</Tag>} />
        <div className="grid-3" style={{ marginBottom: '12px' }}>
          <Input label="Día de retiro" type="date" />
          <Input label="Hora (9 a 18)" type="time" />
        </div>
        <Input label="URL de retiro" placeholder="[URL de retiro FedEx]" style={{ marginBottom: '12px' }} />
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <Button variant="primary" type="button">Programar retiro</Button>
          <Tag variant="bd">6 · BD: retiro programado</Tag>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
          FedEx impacta la URL. El retiro no se omite para Pompe urgente.
        </p>
      </Card>

      <Card>
        <SectionHeader title="Seguimiento en la Facility de secuenciación (estudios)" tag={<Tag variant="bd">7 · BD: estados de estudios</Tag>} />
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '16px' }}>
          <div style={{ flex: '1 1 150px', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-border)', background: '#F7F9F8', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <span style={{ fontSize: '13px', color: '#4A5563' }}>En viaje a la Facility de secuenciación</span>
            <span style={{ fontSize: '28px', fontWeight: '700' }}>[10]</span>
            <Tag variant="bd">al registrarse el retiro</Tag>
          </div>
          <div style={{ flex: '1 1 150px', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-border)', background: '#F7F9F8', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <span style={{ fontSize: '13px', color: '#4A5563' }}>Siendo procesado en la Facility de secuenciación</span>
            <span style={{ fontSize: '28px', fontWeight: '700' }}>[20]</span>
            <Tag variant="pend">P-03 · señal de recepción e inicio</Tag>
          </div>
          <div style={{ flex: '1 1 150px', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-border)', background: '#F7F9F8', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <span style={{ fontSize: '13px', color: '#4A5563' }}>Datos crudos recibidos desde la Facility de secuenciación</span>
            <span style={{ fontSize: '28px', fontWeight: '700' }}>[4]</span>
            <Tag variant="src">8 · FUENTE: Facility de secuenciación</Tag>
          </div>
          <div style={{ flex: '1 1 150px', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-border)', background: '#F7F9F8', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <span style={{ fontSize: '13px', color: '#4A5563' }}>En análisis de un bioinformático</span>
            <span style={{ fontSize: '28px', fontWeight: '700' }}>[6]</span>
            <Tag variant="bd">al tomarlo un bioinformático</Tag>
          </div>
        </div>
        <div style={{ padding: '14px', border: '1px dashed #BBA0DE', borderRadius: '6px', background: '#FAF7FD' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center' }}>
            <div style={{ flex: '1 1 280px', fontSize: '13px', color: '#2B3440' }}>
              <strong>Recepción de datos crudos por estudio.</strong> La Facility de secuenciación devuelve los datos (simulables en ACTG) y El sistema los asocia a cada estudio. Recibir datos no equivale a tomar el estudio: se avisa a todos los bioinformáticos.
              <Tag variant="pend">Canal y formato a definir</Tag>
            </div>
            <Tag variant="out">9 · SALIDA: aviso a bioinformáticos</Tag>
          </div>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
          <Tag variant="pend">P-03</Tag> Señal de recepción e inicio del procesamiento.
          <Tag variant="pend">P-12</Tag> Lista de avisos internos.
        </p>
      </Card>
    </div>
  );
}