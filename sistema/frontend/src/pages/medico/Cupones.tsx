import { useState, useEffect, useCallback } from 'react';
import { Card, SectionHeader, Table, Tag, StatePill, Button, Input } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import type { Cupon } from '@/types';

interface Paciente {
  id_paciente: number;
  dni: string;
  nombre: string;
  apellido: string;
}

export function Cupones() {
  const { user } = useAuth();
  const {
    listarCuponesMedico,
    asignarCuponAPaciente,
    error,
  } = useGestionEconomica();

  const [cupones, setCupones] = useState<Cupon[]>([]);
  const [pacientes, setPacientes] = useState<Paciente[]>([]);
  const [showAsignarModal, setShowAsignarModal] = useState(false);
  const [selectedCupon, setSelectedCupon] = useState<Cupon | null>(null);
  const [asignarForm, setAsignarForm] = useState({
    paciente_id: '',
  });
  const [buscarPaciente, setBuscarPaciente] = useState('');

  const cargarCupones = useCallback(async () => {
    const result = await listarCuponesMedico(1, 50);
    if (result) setCupones(result.items);
  }, [listarCuponesMedico]);

  const buscarPacientes = useCallback(async (query: string) => {
    if (!query.trim()) return;
    const res = await fetch(`/api/pacientes?buscar=${encodeURIComponent(query)}`, { credentials: 'include' });
    if (res.ok) {
      const data = await res.json();
      setPacientes(data.items || data);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    cargarCupones();
  }, [cargarCupones]);

  const handleAsignarClick = (cupon: Cupon) => {
    setSelectedCupon(cupon);
    setAsignarForm({ paciente_id: '' });
    setShowAsignarModal(true);
  };

  const handleAsignarSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCupon || !asignarForm.paciente_id) return;

    try {
      await asignarCuponAPaciente(selectedCupon.codigo, {
        medico_id: String(user?.id_usuario),
        paciente_id: asignarForm.paciente_id,
      });
      setShowAsignarModal(false);
      setAsignarForm({ paciente_id: '' });
      const result = await listarCuponesMedico(1, 50);
      if (result) setCupones(result.items);
    } catch (err) {
      console.error('Error asignando cupón:', err);
    }
  };

  const handleBuscarPacientes = (e: React.ChangeEvent<HTMLInputElement>) => {
    const query = e.target.value;
    setBuscarPaciente(query);
    buscarPacientes(query);
  };

  const formatearFecha = (fecha: string) => {
    const d = new Date(fecha);
    return d.toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' });
  };

  const estaVencido = (fecha: string) => new Date(fecha) < new Date();

  if (error) {
    return <div className="alert alert-danger">{error}</div>;
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Cupones</h1>
        <p className="page-subtitle">Asignación digital de unidades de cupón a pacientes. D-19: reduce disponibilidad del médico.</p>
      </div>

      <Card>
        <SectionHeader title="Cupones asignados por gerente" tag={<Tag variant="bd">1 · BD: cupones del médico</Tag>} />
        <Table
          columns={[
            { key: 'codigo', header: 'Cupón' },
            { key: 'porcentaje', header: 'Descuento', render: (item) => `${item.porcentaje_descuento}%` },
            { key: 'paciente', header: 'Paciente' },
            { key: 'estudio', header: 'Estudio' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item: Cupon) => {
                const variants: Record<string, 'success' | 'default' | 'urgent' | 'muted'> = {
                  Disponible: 'success',
                  Asignado: 'default',
                  Usado: 'muted',
                };
                return <StatePill variant={variants[item.estado] || 'default'}>{item.estado}</StatePill>;
              },
            },
            { key: 'fecha_vencimiento', header: 'Vigencia', render: (item: Cupon) => (
              <span style={{ color: estaVencido(item.fecha_vencimiento) ? 'var(--color-error)' : 'var(--color-text)' }}>
                {formatearFecha(item.fecha_vencimiento)}
                {estaVencido(item.fecha_vencimiento) && ' <Tag variant="pend">Vencido</Tag>'}
              </span>
            )},
            {
              key: 'actions',
              header: 'Acciones',
              render: (item: Cupon) =>
                item.estado === 'disponible' ? (
                  <Button size="sm" variant="primary" onClick={() => handleAsignarClick(item)}>Asignar a paciente</Button>
                ) : item.estado === 'Asignado' || item.estado === 'paciente' ? (
                  <Button size="sm" variant="secondary">Ver detalle</Button>
                ) : (
                  <Tag variant="bd">Usado</Tag>
                ),
            },
          ]}
          data={cupones}
          keyExtractor={(item) => String(item.id_cupon || item.codigo)}
          emptyMessage="No hay cupones asignados"
        />
      </Card>

      {showAsignarModal && selectedCupon && (
        <div className="modal-overlay" onClick={() => setShowAsignarModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Asignar cupón {selectedCupon.codigo} a paciente</h3>
            <form onSubmit={handleAsignarSubmit}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                <label style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--color-text)' }}>Cupón (readonly)</label>
                <input
                  type="text"
                  value={selectedCupon.codigo}
                  readOnly
                  style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
                />
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                <label style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--color-text)' }}>Buscar paciente</label>
                <div style={{ position: 'relative' }}>
                  <input
                    type="text"
                    placeholder="Buscar por DNI o nombre..."
                    value={buscarPaciente}
                    onChange={handleBuscarPacientes}
                    style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
                  />
                  {pacientes.length > 0 && (
                    <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--color-card-bg)', border: '1px solid var(--color-border)', borderRadius: '6px', maxHeight: '200px', overflow: 'auto', zIndex: 10 }}>
                      {pacientes.map(p => (
                        <div
                          key={p.id_paciente}
                          onClick={() => {
                            setAsignarForm({ ...asignarForm, paciente_id: String(p.id_paciente) });
                            setBuscarPaciente(`${p.nombre} ${p.apellido} (DNI: ${p.dni})`);
                          }}
                          style={{ padding: '8px 12px', cursor: 'pointer', borderBottom: '1px solid var(--color-border)' }}
                        >
                          {p.nombre} {p.apellido} — DNI: {p.dni}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                <Input label="Número de afiliado" placeholder="[Nº afiliado]" disabled />
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '8px' }}>
                  <Tag variant="src">Solo catálogo</Tag> El administrativo registra la decisión (D-25). No hay botón &quot;Solicitar cobertura&quot;.
                </p>
              </div>
              <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
                <Button variant="primary" type="submit">Asignar</Button>
                <Button variant="secondary" type="button" onClick={() => setShowAsignarModal(false)}>Cancelar</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}