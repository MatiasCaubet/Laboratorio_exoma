import { useState, useEffect, useCallback } from 'react';
import { Card, SectionHeader, Button, Input, Table, Select } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import { ApiError } from '@/services/api';
import type { Cupon } from '@/types';
import { DetalleCupon, EstadoCupon, VigenciaCupon } from '@/components/cupones/DetalleCupon';

interface Medico {
  value: string;
  label: string;
}

interface UsuarioMedico {
  id_usuario: number;
  nombre_completo?: string;
  login?: string;
}

export function Cupones() {
  const { user } = useAuth();
  const {
    crearCuponesGerencia,
    listarCuponesGerente,
    asignarCuponAMedico,
    error: hookError,
    errorDetalleProveedor: hookErrorDetalleProveedor,
  } = useGestionEconomica();

  const [cupones, setCupones] = useState<Cupon[]>([]);
  const [medicos, setMedicos] = useState<Medico[]>([]);
  const [errorCupones, setErrorCupones] = useState<string | null>(null);
  const [errorMedicos, setErrorMedicos] = useState<string | null>(null);
  const [showReasignarModal, setShowReasignarModal] = useState(false);
  const [selectedCupon, setSelectedCupon] = useState<Cupon | null>(null);
  const [detalle, setDetalle] = useState<Cupon | null>(null);
  const [creandoLote, setCreandoLote] = useState(false);

  const [crearForm, setCrearForm] = useState({
    cantidad: 1,
    porcentaje_descuento: 10,
    medico_id: '',
    cantidad_por_medico: 1,
  });

  const [reasignarForm, setReasignarForm] = useState({
    medico_id: '',
  });

  const cargarCupones = useCallback(async () => {
    setErrorCupones(null);
    try {
      const result = await listarCuponesGerente(1, 50);
      if (result) setCupones(result.items);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Error cargando cupones';
      setErrorCupones(msg);
    }
  }, [listarCuponesGerente]);

  const cargarMedicos = useCallback(async () => {
    setErrorMedicos(null);
    try {
      const res = await fetch('/api/usuarios/medicos', { credentials: 'include' });
      if (res.ok) {
        const data = await res.json();
        const medicosData = Array.isArray(data) ? data : data.items || [];
        setMedicos(
          (medicosData as UsuarioMedico[]).map((m) => ({
            value: String(m.id_usuario),
            label: m.nombre_completo || m.login || `Usuario ${m.id_usuario}`,
          }))
        );
      } else {
        setErrorMedicos(`No se pudieron cargar los médicos (${res.status})`);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Error cargando médicos';
      setErrorMedicos(msg);
    }
  }, []);

  useEffect(() => {
    const cargarTodo = async () => {
      await cargarCupones();
      await cargarMedicos();
    };
    cargarTodo();
  }, [cargarCupones, cargarMedicos]);

  const handleCrearSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!crearForm.medico_id || !crearForm.cantidad_por_medico) return;

    setCreandoLote(true);
    try {
      const result = await crearCuponesGerencia({
        gerente_id: String(user?.id_usuario),
        cantidad: crearForm.cantidad,
        porcentaje_descuento: crearForm.porcentaje_descuento,
      });

      // Capturar error antes de que cargarCupones() lo limpie (handleRequest hace setError(null) al inicio)
      const errorDesdeCrear = hookErrorDetalleProveedor || hookError;
      if (errorDesdeCrear) {
        setErrorCupones(errorDesdeCrear);
        setCreandoLote(false);
        return;
      }

      if (result && result.cupones.length > 0) {
        if (crearForm.medico_id && crearForm.cantidad_por_medico > 0) {
          const cuponesAsignar = result.cupones.slice(0, crearForm.cantidad_por_medico);
          for (const cupon of cuponesAsignar) {
            await asignarCuponAMedico(cupon.codigo, {
              gerente_id: String(user?.id_usuario),
              medico_id: crearForm.medico_id,
            });
            const errorDesdeAsignar = hookErrorDetalleProveedor || hookError;
            if (errorDesdeAsignar) {
              setErrorCupones(errorDesdeAsignar);
              setCreandoLote(false);
              return;
            }
          }
        }
      }
      setCrearForm({ cantidad: 1, porcentaje_descuento: 10, medico_id: '', cantidad_por_medico: 1 });
      await cargarCupones();
    } catch (err) {
      const msg = err instanceof ApiError ? (err.detalleProveedor || err.detail || err.message) : (err instanceof Error ? err.message : 'Error creando cupones');
      setErrorCupones(msg);
    } finally {
      setCreandoLote(false);
    }
  };

  const handleReasignarClick = (cupon: Cupon) => {
    setSelectedCupon(cupon);
    setReasignarForm({ medico_id: '' });
    setShowReasignarModal(true);
  };

  const handleReasignarSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCupon || !reasignarForm.medico_id) return;

    try {
      await asignarCuponAMedico(selectedCupon.codigo, {
        gerente_id: String(user?.id_usuario),
        medico_id: reasignarForm.medico_id,
      });
      const errorDesdeReasignar = hookErrorDetalleProveedor || hookError;
      if (errorDesdeReasignar) {
        setErrorCupones(errorDesdeReasignar);
        return;
      }
      setShowReasignarModal(false);
      setReasignarForm({ medico_id: '' });
      await cargarCupones();
    } catch (err) {
      const msg = err instanceof ApiError ? (err.detalleProveedor || err.detail || err.message) : (err instanceof Error ? err.message : 'Error reasignando cupón');
      setErrorCupones(msg);
    }
  };

  const alerta = (mensaje: string) => (
    <div style={{
      padding: '8px 12px',
      marginBottom: '12px',
      borderRadius: '6px',
      background: '#fdecea',
      border: '1px solid #e57373',
      color: '#c62828',
      fontSize: 'var(--text-sm)',
      display: 'flex',
      alignItems: 'center',
      gap: '8px',
    }}>
      <span style={{ fontWeight: 600 }}>Atención:</span> {mensaje}
    </div>
  );

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Cupones</h1>
        <p className="page-subtitle">Creá cupones de descuento y asignalos a los médicos, que los entregan a sus pacientes.</p>
      </div>

      {hookError && alerta(hookError)}
      {errorCupones && alerta(errorCupones)}
      {errorMedicos && alerta(errorMedicos)}

      <Card>
        <SectionHeader title="Crear cupones" />
        <form onSubmit={handleCrearSubmit}>
          <div className="grid-3" style={{ marginBottom: '12px' }}>
            <Input label="Cantidad de unidades" type="number" value={crearForm.cantidad} onChange={e => setCrearForm({ ...crearForm, cantidad: parseInt(e.target.value) || 1 })} min={1} />
            <Input label="Descuento porcentual" type="number" value={crearForm.porcentaje_descuento} onChange={e => setCrearForm({ ...crearForm, porcentaje_descuento: parseInt(e.target.value) || 10 })} min={1} max={100} />
          </div>
          <div className="grid-3" style={{ marginBottom: '12px' }}>
            <Select
              label="Asignar a medico"
              value={crearForm.medico_id}
              onChange={e => setCrearForm({ ...crearForm, medico_id: e.target.value })}
              options={medicos.map(m => ({ value: m.value, label: m.label }))}
              placeholder="Seleccionar medico"
              disabled={!!errorMedicos}
            />
            {errorMedicos && <span style={{ fontSize: 'var(--text-sm)', color: '#c62828' }}>No se cargaron médicos</span>}
            <Input label="Cantidad por medico" type="number" value={crearForm.cantidad_por_medico} onChange={e => setCrearForm({ ...crearForm, cantidad_por_medico: parseInt(e.target.value) || 0 })} min={1} />
          </div>
          <p className="text-muted text-sm" style={{ marginBottom: '12px' }}>
            Cada cupón vence a los 30 días y se puede usar una sola vez, al pagar un estudio.
          </p>
          <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
            <Button variant="primary" type="submit" disabled={creandoLote}>
              {creandoLote ? 'Creando...' : 'Crear cupones'}
            </Button>
          </div>
        </form>
      </Card>

      <Card>
        <SectionHeader title="Cupones creados" />
        {errorCupones && <p style={{ fontSize: 'var(--text-sm)', color: '#c62828', marginBottom: '8px' }}>{errorCupones}</p>}
        <Table
          columns={[
            { key: 'codigo', header: 'Cupón' },
            { key: 'porcentaje', header: 'Descuento', render: (item) => `${item.porcentaje_descuento}%` },
            { key: 'medico', header: 'Médico asignado', render: (item: Cupon) => item.medico_nombre || (item.id_medico ? `Médico ${item.id_medico}` : '—') },
            { key: 'paciente', header: 'Paciente', render: (item: Cupon) => (item.id_paciente ? 'Asignado' : '—') },
            {
              key: 'estado',
              header: 'Estado',
              render: (item: Cupon) => <EstadoCupon estado={item.estado} />,
            },
            {
              key: 'vigencia',
              header: 'Vigencia',
              render: (item: Cupon) => <VigenciaCupon cupon={item} />,
            },
            {
              key: 'actions',
              header: 'Acciones',
              render: (item: Cupon) =>
                item.estado === 'disponible' ? (
                  <Button size="sm" variant="secondary" onClick={() => handleReasignarClick(item)}>Asignar a médico</Button>
                ) : (
                  <Button size="sm" variant="secondary" onClick={() => setDetalle(item)}>Ver detalle</Button>
                ),
            },
          ]}
          data={cupones}
          keyExtractor={(item) => String(item.id_cupon)}
          emptyMessage="No hay cupones creados"
        />
      </Card>

      <DetalleCupon cupon={detalle} onClose={() => setDetalle(null)} />

      {showReasignarModal && selectedCupon && (
        <div className="modal-overlay" onClick={() => setShowReasignarModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Asignar cupón {selectedCupon.codigo} a médico</h3>
            <form onSubmit={handleReasignarSubmit}>
              <div className="grid-2" style={{ marginBottom: '12px' }}>
                <Select
                  label="Nuevo medico"
                  value={reasignarForm.medico_id}
                  onChange={e => setReasignarForm({ ...reasignarForm, medico_id: e.target.value })}
                  options={medicos.map(m => ({ value: m.value, label: m.label }))}
                  placeholder="Seleccionar medico"
                  disabled={!!errorMedicos}
                />
                {errorMedicos && <span style={{ fontSize: 'var(--text-sm)', color: '#c62828' }}>No se cargaron médicos</span>}
              </div>
              <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
                <Button variant="primary" type="submit">Asignar</Button>
                <Button variant="secondary" type="button" onClick={() => setShowReasignarModal(false)}>Cancelar</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
