import { useState, useEffect, useCallback, FormEvent } from 'react';
import { Card, SectionHeader, Tag, Button, Input, Table, Alert } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import type { Estudio } from '@/types';

interface EstudioPendiente {
  id: string;
  paciente: string;
  patologias: string;
  genes: number;
  hallazgos: string;
  estado: string;
}

interface AutorizacionRow {
  id: number;
  id_estudio: number;
  obra_social: string;
  numero_afiliado: string;
  decision: 'Autorizada' | 'Rechazada';
  fecha: string;
  registrado: string;
}

export function Presupuestos() {
  const {
    emitirPresupuesto,
    obtenerPresupuesto,
    listarObrasSociales,
    registrarAutorizacion,
    listarAutorizaciones,
    loading,
    error,
    clearError,
  } = useGestionEconomica();

  const [estudiosPendientes, setEstudiosPendientes] = useState<EstudioPendiente[]>([]);
  const [autorizaciones, setAutorizaciones] = useState<AutorizacionRow[]>([]);
  const [obrasSociales, setObrasSociales] = useState<Array<{ id: string; nombre: string }>>([]);
  const [showEmitirModal, setShowEmitirModal] = useState(false);
  const [selectedEstudio, setSelectedEstudio] = useState<EstudioPendiente | null>(null);
  const [emitirForm, setEmitirForm] = useState({ genes_adicionales: 0, hallazgos_secundarios: false });
  const [autorizacionForm, setAutorizacionForm] = useState({ estudio_id: '', obra_social_id: '', numero_afiliado: '', resultado: 'Autorizada' as 'Autorizada' | 'Rechazada' });
  const [showAutorizacionModal, setShowAutorizacionModal] = useState(false);

  const cargarDatos = useCallback(async () => {
    try {
      const res = await fetch('/api/estudios?estado=Creado', { credentials: 'include' });
      if (res.ok) {
        const data = await res.json();
        setEstudiosPendientes(data.items || data);
      }

      const auths = await listarAutorizaciones();
      if (auths) {
        const formatted = auths.map(a => ({
          id: a.id_autorizacion,
          id_estudio: a.id_estudio,
          obra_social: a.id_obra_social ? `OS ${a.id_obra_social}` : 'N/A',
          numero_afiliado: 'N/A',
          decision: a.resultado,
          fecha: a.fecha_creacion,
          registrado: 'Admin',
        }));
        setAutorizaciones(formatted);
      }

      const os = await listarObrasSociales();
      if (os) {
        setObrasSociales(os.items.map(o => ({ id: o.id, nombre: o.nombre })));
      }
    } catch (err) {
      console.error('Error cargando datos:', err);
    }
  }, [listarAutorizaciones, listarObrasSociales]);

  /* eslint-disable */
  useEffect(() => {
    cargarDatos();
  }, [cargarDatos]);
/* eslint-enable */

  const handleEmitirClick = (estudio: EstudioPendiente) => {
    setSelectedEstudio(estudio);
    setEmitirForm({ genes_adicionales: 0, hallazgos_secundarios: false });
    setShowEmitirModal(true);
  };

  const handleEmitirSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedEstudio) return;
    const result = await emitirPresupuesto({
      id_estudio: parseInt(selectedEstudio.id),
      cantidad_genes_adicionales: emitirForm.genes_adicionales,
      hallazgos_secundarios: emitirForm.hallazgos_secundarios,
    });
    if (result) {
      setShowEmitirModal(false);
      cargarDatos();
    }
  };

  const handleRegistrarAutorizacionClick = (estudioId: number) => {
    setAutorizacionForm({ estudio_id: estudioId.toString(), obra_social_id: '', numero_afiliado: '', resultado: 'Autorizada' });
    setShowAutorizacionModal(true);
  };

  const handleAutorizacionSubmit = async () => {
    const result = await registrarAutorizacion({
      id_estudio: parseInt(autorizacionForm.estudio_id),
      id_obra_social: parseInt(autorizacionForm.obra_social_id),
      resultado: autorizacionForm.resultado,
    });
    if (result) {
      setShowAutorizacionModal(false);
      cargarDatos();
    }
  };

  const calcularTotal = () => {
    return 500 + emitirForm.genes_adicionales * 30;
  };

  if (error) {
    return <Alert variant="danger">{error}</Alert>;
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Presupuestos y obras sociales</h1>
        <p className="page-subtitle">Emisión de presupuestos (USD 500 base + USD 30/gen adicional) y registro de decisión de obra social.</p>
      </div>

      <Card>
        <SectionHeader
          title="Pendientes de presupuesto"
          tag={<Tag variant="bd">1 · BD: estudios en estado Creado</Tag>}
        />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'patologias', header: 'Patologías' },
            { key: 'genes', header: 'Genes' },
            { key: 'hallazgos', header: 'Hallazgos secundarios' },
            { key: 'estado', header: 'Estado' },
            {
              key: 'actions',
              header: 'Acción',
              render: (item: EstudioPendiente) => (
                <Button size="sm" variant="primary" onClick={() => handleEmitirClick(item)} disabled={loading}>
                  Emitir presupuesto
                </Button>
              ),
            },
          ]}
          data={estudiosPendientes}
          keyExtractor={(item) => item.id}
          emptyMessage="No hay estudios pendientes de presupuesto"
        />
      </Card>

      {showEmitirModal && selectedEstudio ? (
        <div className="modal-overlay" onClick={() => setShowEmitirModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Emitir presupuesto - {selectedEstudio.paciente}</h3>
            <form onSubmit={handleEmitirSubmit}>
              <div className="grid-2" style={{ marginBottom: '12px' }}>
                <Input label="Estudio" value={selectedEstudio.id} readOnly />
                <Input label="Paciente" value={selectedEstudio.paciente} readOnly />
              </div>
              <div className="grid-2" style={{ marginBottom: '12px' }}>
                <Input label="Patologías" value={selectedEstudio.patologias} readOnly />
                <Input label="Total genes" value={selectedEstudio.genes?.toString() || ''} readOnly />
              </div>
              <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD 500</span></div>
              <div className="row"><span>Genes adicionales: <Input type="number" min={0} value={emitirForm.genes_adicionales} onChange={e => setEmitirForm({ ...emitirForm, genes_adicionales: parseInt(e.target.value) || 0 })} style={{ width: '80px' }} /> × USD 30</span><span>USD {emitirForm.genes_adicionales * 30}</span></div>
              <div className="row">
                <span>Hallazgos secundarios <Tag variant="pend">P-04</Tag></span>
                <span>
                  <label className="checkbox-label">
                    <input type="checkbox" checked={emitirForm.hallazgos_secundarios} onChange={e => setEmitirForm({ ...emitirForm, hallazgos_secundarios: e.target.checked })} />
                  </label>
                </span>
              </div>
              <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD {500 + emitirForm.genes_adicionales * 30}</span></div>
              <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
                <Button variant="primary" type="submit" disabled={loading}>Confirmar y emitir</Button>
                <Button variant="secondary" type="button" onClick={() => setShowEmitirModal(false)}>Cancelar</Button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      <Card>
        <SectionHeader title="Registro de decisión de obra social" tag={<Tag variant="bd">4 · BD: autorizaciones</Tag>} />
        <Table
          columns={[
            { key: 'id', header: 'Estudio' },
            { key: 'paciente', header: 'Paciente' },
            { key: 'obraSocial', header: 'Obra social' },
            { key: 'afiliado', header: 'Nº afiliado' },
            {
              key: 'decision',
              header: 'Decisión',
              render: (item: AutorizacionRow) =>
                item.decision === 'Autorizada' ? (
                  <Tag variant="bd" style={{ background: '#DCEBEA', color: '#0A4245' }}>Autorizada</Tag>
                ) : (
                  <Tag variant="out">Rechazada</Tag>
                ),
            },
            { key: 'fecha', header: 'Fecha' },
            { key: 'registrado', header: 'Registrado por' },
          ]}
          data={autorizaciones}
          keyExtractor={(item) => item.id.toString()}
          emptyMessage="No hay autorizaciones registradas"
        />
        <div className="grid-2" style={{ marginTop: '16px', marginBottom: '12px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <label style={{ fontSize: '13px', fontWeight: 500, color: '#2B3440' }}>Estudio</label>
            <select
              value={autorizacionForm.estudio_id}
              onChange={e => setAutorizacionForm({ ...autorizacionForm, estudio_id: e.target.value })}
              style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
            >
              <option value="">Seleccionar estudio</option>
              {estudiosPendientes.map(e => (
                <option key={e.id} value={e.id}>{e.id} - {e.paciente}</option>
              ))}
            </select>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <label style={{ fontSize: '13px', fontWeight: 500, color: '#2B3440' }}>Obra social</label>
            <select
              value={autorizacionForm.obra_social_id}
              onChange={e => setAutorizacionForm({ ...autorizacionForm, obra_social_id: e.target.value })}
              style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
            >
              <option value="">Seleccionar obra social</option>
              {obrasSociales.map(o => (
                <option key={o.id} value={o.id}>{o.nombre}</option>
              ))}
            </select>
          </div>
        </div>
        <Input label="Número de afiliado" placeholder="[Nº afiliado]" style={{ maxWidth: '300px', marginBottom: '12px' }} value={autorizacionForm.numero_afiliado} onChange={e => setAutorizacionForm({ ...autorizacionForm, numero_afiliado: e.target.value })} />
        <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
          <Button variant="primary" type="button" onClick={() => { setAutorizacionForm({ ...autorizacionForm, resultado: 'Autorizada' }); handleAutorizacionSubmit(); }}>Registrar Autorizada</Button>
          <Button variant="secondary" type="button" onClick={() => { setAutorizacionForm({ ...autorizacionForm, resultado: 'Rechazada' }); handleAutorizacionSubmit(); }}>Registrar Rechazada</Button>
        </div>
        <p style={{ fontSize: '13px', color: '#4A5563' }}>
          <Tag variant="api">5 · API ← Módulo de obras sociales</Tag> Catálogo con % de cobertura.
          <Tag variant="pend">P-06</Tag> Cobertura parcial sin política.
          <Tag variant="pend">P-07</Tag> Límites/reglas cupones.
          <Tag variant="pend">P-32</Tag> Alta estudio en módulo OS pendiente.
        </p>
      </Card>
    </div>
  );
}