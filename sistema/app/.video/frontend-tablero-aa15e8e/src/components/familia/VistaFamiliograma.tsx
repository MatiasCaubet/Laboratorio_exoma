// Familiograma del Paciente (O22). El SVG del módulo se muestra siempre con <img>, nunca insertado como HTML (P-34 a).
// D-11: si la Información familiar cambió después de generarlo, se avisa y no se presenta como actual.
import { fechaHora } from '@/lib/formato';
import { Alert, Button, Tag } from '@/components/ui';

interface Props {
  /** URL del endpoint o data URI del SVG. null si nunca se generó. */
  src: string | null;
  actual: boolean;
  fechaGeneracion?: string | null;
  advertencias?: string[];
  simulado?: boolean;
  /** Motivo por el que no se pudo generar el último pedido (módulo caído o vínculos no deducibles). */
  mensaje?: string | null;
  onRegenerar?: () => void;
  regenerando?: boolean;
}

export function VistaFamiliograma({
  src, actual, fechaGeneracion, advertencias = [], simulado, mensaje, onRegenerar, regenerando,
}: Props) {
  return (
    <div>
      {mensaje && <Alert variant="warn">{mensaje}</Alert>}
      {src && !actual && (
        <Alert variant="warn">
          <strong>Desactualizado:</strong> la información familiar cambió después de generar este familiograma. No se
          presenta como actual hasta obtener uno nuevo del módulo.
        </Alert>
      )}
      {src ? (
        <figure style={{ margin: 0 }}>
          <div style={{
            border: '1px solid var(--color-border)', borderRadius: '6px', background: '#fff', /* fondo blanco fijo: el SVG del módulo tiene trazos negros, legibles también en tema oscuro */ padding: '8px',
            display: 'flex', justifyContent: 'center', opacity: actual ? 1 : 0.55,
          }}>
            <img src={src} alt="Familiograma generado por el Módulo de familiograma a partir de la información familiar"
              style={{ maxWidth: '100%', height: 'auto', maxHeight: '520px' }} />
          </div>
          <figcaption style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap', marginTop: '8px',
            fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            {fechaGeneracion && <span>Generado el {fechaHora(fechaGeneracion)}</span>}
            {actual && <Tag variant="bd">Actual</Tag>}
            {simulado && <Tag variant="pend">Simulado</Tag>}
          </figcaption>
        </figure>
      ) : (
        <div style={{ height: '140px', border: '1px dashed var(--color-info-border)', borderRadius: '6px',
          background: 'var(--color-info-bg)', display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 'var(--text-sm)', color: 'var(--color-info-text)', textAlign: 'center', padding: '12px' }}>
          El familiograma se genera al guardar, a partir de la información familiar.
        </div>
      )}
      {advertencias.length > 0 && (
        <Alert variant="info">
          Advertencias del módulo: {advertencias.join(' · ')}
        </Alert>
      )}
      {onRegenerar && (
        <div style={{ marginTop: '12px' }}>
          <Button type="button" onClick={onRegenerar} isLoading={regenerando}>
            Volver a generar familiograma
          </Button>
        </div>
      )}
    </div>
  );
}
