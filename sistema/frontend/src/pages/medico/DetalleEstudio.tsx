import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Card, SectionHeader, Tag, StatePill, Button } from '@/components/ui';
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

      {error && <div style={{ color: '#8F3E07', padding: '0 20px 12px' }}>{error}</div>}

      {loading ? (
        <p style={{ padding: '20px' }} aria-live="polite">Cargando…</p>
      ) : estudio ? (
        <>
          <Card>
            <SectionHeader title="Información general" tag={<Tag variant="bd">1 · BD: estudio</Tag>} />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Estado</label>
                <StatePill variant={estudio.estado === 'Informado' ? 'success' : 'default'}>{estudio.estado}</StatePill>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Modalidad económica</label>
                <span>{estudio.modalidad_economica || '—'}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Paciente</label>
                <span>ID: {estudio.id_paciente}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Médico solicitante</label>
                <span>ID: {estudio.id_usuario}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Creado</label>
                <span>{new Date(estudio.fecha_creacion).toLocaleString()}</span>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Actualizado</label>
                <span>{new Date(estudio.fecha_actualizacion).toLocaleString()}</span>
              </div>
            </div>
          </Card>

          <Card>
            <SectionHeader title="Patologías incluidas" tag={<Tag variant="bd">2 · BD: patologías del estudio</Tag>} />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {estudio.patologias.length > 0 ? (
                estudio.patologias.map((p, idx) => (
                  <Chip key={idx} style={{ background: '#F2F8F7', border: '1px solid #0F5F63' }}>
                    {p}
                    <Tag variant="bd" style={{ marginLeft: '6px', fontSize: '10px' }}>Obligatorio</Tag>
                  </Chip>
                ))
              ) : (
                <span style={{ color: '#4A5563' }}>Sin patologías asociadas</span>
              )}
            </div>
          </Card>

          <Card>
            <SectionHeader title="Genes" tag={<Tag variant="bd">3 · BD: genes (obligatorios + adicionales)</Tag>} />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '12px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Total genes</label>
                <strong>{estudio.cantidad_genes}</strong>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#4A5563', marginBottom: '4px' }}>Genes adicionales</label>
                {estudio.genes_adicionales.length > 0 ? (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                    {estudio.genes_adicionales.map((g) => (
                      <Chip key={g} variant="api">Gen {g}</Chip>
                    ))}
                  </div>
                ) : (
                  <span style={{ color: '#4A5563' }}>Ninguno</span>
                )}
              </div>
            </div>
          </Card>

          <Card>
            <SectionHeader title="Hallazgos secundarios" tag={<Tag variant="api">4 · API Bioinformática: hallazgos secundarios</Tag>} />
            <label style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '14px' }}>
              <input
                type="checkbox"
                checked={estudio.solicita_hallazgos_secundarios}
                disabled
              />
              {estudio.solicita_hallazgos_secundarios ? 'Solicitado (conjunto completo)' : 'No solicitado'}
            </label>
            <p style={{ fontSize: '13px', color: '#4A5563', marginTop: '8px' }}>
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
    bd: { background: '#F2F8F7', border: '1px solid #0F5F63', color: '#0F5F63' },
    api: { background: '#EAF0FB', border: '1px solid #8FAAE0', color: '#1B2A4A' },
    src: { background: '#FEF3E2', border: '1px solid #F0B67F', color: '#8F3E07' },
    out: { background: '#E8F5E9', border: '1px solid #81C784', color: '#2E7D32' },
    pend: { background: '#FCE4EC', border: '1px solid #F48FB1', color: '#C2185B' },
  };

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '6px',
        padding: '4px 10px',
        borderRadius: '9999px',
        fontSize: '12px',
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
            fontSize: '14px',
          }}
        >
          ×
        </button>
      )}
    </span>
  );
}