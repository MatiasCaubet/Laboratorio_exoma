import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Card, SectionHeader, Tag, StatePill, Button, Skeleton } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import type { EstudioOut } from '@/types';

export function DetalleEstudio() {
  const { id } = useParams<{ id: string }>();
  const idEstudio = id ? parseInt(id, 10) : 0;
  const { obtenerEstudio, loading, error } = useEstudios();
  const [estudio, setEstudio] = useState<EstudioOut | null>(null);

  useEffect(() => {
    if (idEstudio) {
      obtenerEstudio(idEstudio).then((data) => {
        if (data) setEstudio(data);
      });
    }
  }, [obtenerEstudio, idEstudio]);

  if (!estudio && !loading) {
    return (
      <div>
        <div className="page-header">
          <h1 className="page-title">Estudio no encontrado</h1>
          <p className="page-subtitle">El estudio solicitado no existe o no tiene permisos para verlo.</p>
        </div>
        <Link to="/medico/estudios">
          <Button variant="secondary" type="button">Volver al listado</Button>
        </Link>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Detalle de estudio</h1>
        <p className="page-subtitle">Información completa del estudio <strong>[EST-{String(idEstudio).padStart(4, '0')}]</strong>.</p>
      </div>

      {error && <div style={{ color: 'var(--color-danger-text)', padding: '0 20px 12px' }}>{error}</div>}

      {loading ? (
        <Skeleton etiqueta="Cargando" />
      ) : estudio ? (
        <>
          <Card>
            <SectionHeader title="Información general" tag={<Tag variant="bd">1 · BD: estudio</Tag>} />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Estado</label>
                <StatePill variant={estudio.estado === 'Informado' ? 'success' : 'default'}>{estudio.estado}</StatePill>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Modalidad económica</label>
                <span>{estudio.modalidad_economica || '—'}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Paciente</label>
                <span>ID: {estudio.id_paciente}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Médico solicitante</label>
                <span>ID: {estudio.id_usuario}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Creado</label>
                <span>{new Date(estudio.fecha_creacion).toLocaleString()}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Actualizado</label>
                <span>{new Date(estudio.fecha_actualizacion).toLocaleString()}</span>
              </div>
            </div>
          </Card>

          <Card>
            <SectionHeader title="Patologías incluidas" tag={<Tag variant="bd">2 · BD: patologías del estudio</Tag>} />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {estudio.patologias.length > 0 ? (
                estudio.patologias.map((p, idx) => (
                  <Chip key={idx} style={{ background: 'var(--color-success-bg)', border: '1px solid var(--color-primary)' }}>
                    {p}
                    <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '0.625rem' }}>Obligatorio</Tag>
                  </Chip>
                ))
              ) : (
                <span style={{ color: 'var(--color-text-muted)' }}>Sin patologías asociadas</span>
              )}
            </div>
          </Card>

          <Card>
            <SectionHeader title="Genes" tag={<Tag variant="bd">3 · BD: genes (obligatorios + adicionales)</Tag>} />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '12px' }}>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Total genes</label>
                <strong>{estudio.cantidad_genes}</strong>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', marginBottom: '4px' }}>Genes adicionales</label>
                {estudio.genes_adicionales.length > 0 ? (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                    {estudio.genes_adicionales.map((g) => (
                      <Chip key={g} variant="api">Gen {g}</Chip>
                    ))}
                  </div>
                ) : (
                  <span style={{ color: 'var(--color-text-muted)' }}>Ninguno</span>
                )}
              </div>
            </div>
          </Card>

          <Card>
            <SectionHeader title="Hallazgos secundarios" tag={<Tag variant="api">4 · API Bioinformática: hallazgos secundarios</Tag>} />
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-md)' }}>
              <input
                type="checkbox"
                checked={estudio.solicita_hallazgos_secundarios}
                disabled
              />
              {estudio.solicita_hallazgos_secundarios ? 'Solicitado (conjunto completo)' : 'No solicitado'}
            </label>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
              <Tag variant="pend">P-04</Tag> Costo pendiente.
              <Tag variant="pend">P-22</Tag> Versión del catálogo pendiente.
            </p>
          </Card>

          <div style={{ display: 'flex', gap: '12px', marginTop: '16px' }}>
            <Link to="/medico/estudios">
              <Button variant="secondary" type="button">Volver al listado</Button>
            </Link>
          </div>
        </>
      ) : (
        <div>
          <div className="page-header">
            <h1 className="page-title">Estudio no encontrado</h1>
            <p className="page-subtitle">El estudio solicitado no existe o no tiene permisos para verlo.</p>
          </div>
          <Link to="/medico/estudios">
            <Button variant="secondary" type="button">Volver al listado</Button>
          </Link>
        </div>
      )}
    </div>
  );
}

// Chip component inline (reutilizado de AltaEstudio)
interface ChipProps {
  children: React.ReactNode;
  variant?: 'bd' | 'api' | 'src' | 'out' | 'pend';
  style?: React.CSSProperties;
  removable?: boolean;
  onRemove?: () => void;
}

function Chip({ children, variant = 'bd', style, removable, onRemove }: ChipProps) {
  const variantStyles: Record<string, React.CSSProperties> = {
    bd: { background: 'var(--color-success-bg)', border: '1px solid var(--color-primary)', color: 'var(--color-primary)' },
    api: { background: 'var(--color-info-bg)', border: '1px solid var(--color-info-border)', color: 'var(--color-text)' },
    src: { background: 'var(--color-warn-bg)', border: '1px solid var(--color-warn-border)', color: 'var(--color-danger-text)' },
    out: { background: 'var(--color-success-bg)', border: '1px solid var(--color-success-border)', color: 'var(--color-success-text)' },
    pend: { background: 'var(--color-danger-bg)', border: '1px solid var(--color-danger-border)', color: 'var(--color-danger-text)' },
  };

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '6px',
        padding: '4px 10px',
        borderRadius: '9999px',
        fontSize: 'var(--text-xs)',
        fontWeight: 500,
        ...variantStyles[variant],
        ...style,
      }}
    >
      {children}
      {removable && onRemove && (
        <button
          type="button"
          onClick={onRemove}
          style={{
            background: 'transparent',
            border: 'none',
            cursor: 'pointer',
            padding: 0,
            marginLeft: '4px',
            lineHeight: 1,
            color: 'inherit',
            fontSize: 'var(--text-md)',
          }}
        >
          ×
        </button>
      )}
    </span>
  );
}