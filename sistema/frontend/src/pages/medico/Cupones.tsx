import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, SectionHeader, Table, Tag, StatePill, Button } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import { asignarCuponAPaciente } from '@/services/gestionEconomica';
import type { Cupon } from '@/types';

interface Paciente {
  id_paciente: number;
  dni: string | null;
  nombre: string | null;
  apellido: string | null;
}

interface PacienteSeleccionado extends Paciente {
  label: string; // "Nombre Apellido — DNI: XXXXXXXX"
}

export function Cupones() {
  const { user } = useAuth();
  const {
    listarCuponesMedico: listarCuponesMedicoHook,
    error,
  } = useGestionEconomica();

  const [cupones, setCupones] = useState<Cupon[]>([]);
  const [todosPacientes, setTodosPacientes] = useState<Paciente[]>([]);
  const [pacientesCargados, setPacientesCargados] = useState(false);
  const [showAsignarModal, setShowAsignarModal] = useState(false);
  const [selectedCupon, setSelectedCupon] = useState<Cupon | null>(null);
  const [pacienteSeleccionado, setPacienteSeleccionado] = useState<PacienteSeleccionado | null>(null);
  const [buscarPaciente, setBuscarPaciente] = useState('');
  const [mostrarOpciones, setMostrarOpciones] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [errorAsignar, setErrorAsignar] = useState<string | null>(null);
  const [errorGeneral, setErrorGeneral] = useState<string | null>(null);

  const cargarCupones = useCallback(async () => {
    const result = await listarCuponesMedicoHook(1, 50);
    if (result) setCupones(result.items);
  }, [listarCuponesMedicoHook]);

  // Precargar todos los pacientes una vez (para dropdown y para mostrar en tabla)
  const cargarTodosPacientes = useCallback(async () => {
    try {
      const res = await fetch('/api/pacientes', { credentials: 'include' });
      if (res.ok) {
        const data = await res.json();
        setTodosPacientes(data.items || data);
        setPacientesCargados(true);
      }
    } catch {
      // Silencioso: el dropdown seguirá funcionando con búsqueda por query si falla
    }
  }, []);

  useEffect(() => {
    const cargarTodo = async () => {
      await cargarCupones();
      await cargarTodosPacientes();
    };
    cargarTodo();
  }, [cargarCupones, cargarTodosPacientes]);

  // Filtrar en memoria por nombre, apellido o DNI
  const pacientesFiltrados = useMemo(() => {
    if (!buscarPaciente.trim()) return todosPacientes;
    const q = buscarPaciente.toLowerCase();
    return todosPacientes.filter(p =>
      (p.nombre?.toLowerCase().includes(q)) ||
      (p.apellido?.toLowerCase().includes(q)) ||
      (p.dni?.toLowerCase().includes(q))
    );
  }, [buscarPaciente, todosPacientes]);

  const handleAsignarClick = (cupon: Cupon) => {
    setSelectedCupon(cupon);
    setPacienteSeleccionado(null);
    setBuscarPaciente('');
    setMostrarOpciones(false);
    setErrorAsignar(null);
    setErrorGeneral(null);
    setShowAsignarModal(true);
  };

  const handleAsignarSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCupon || !pacienteSeleccionado || enviando) return;

    setEnviando(true);
    setErrorAsignar(null);
    setErrorGeneral(null);
    try {
      await asignarCuponAPaciente(selectedCupon.codigo, {
        medico_id: String(user?.id_usuario),
        paciente_id: String(pacienteSeleccionado.id_paciente),
      });
      setShowAsignarModal(false);
      setPacienteSeleccionado(null);
      setBuscarPaciente('');
      setMostrarOpciones(false);
      const result = await listarCuponesMedicoHook(1, 50);
      if (result) setCupones(result.items);
    } catch (err) {
      // Extracción defensiva del mensaje de error
      const e = err as { detalleProveedor?: string; detail?: string; response?: { data?: { detail?: string; message?: string } }; message?: string };
      const msg = e?.detalleProveedor
        || e?.detail
        || e?.response?.data?.detail
        || e?.response?.data?.message
        || e?.message
        || (err instanceof Error ? err.message : 'No se pudo asignar el cupón');
      setErrorAsignar(msg);
      setErrorGeneral(msg);
    } finally {
      setEnviando(false);
    }
  };

  const handleBuscarPacientes = (e: React.ChangeEvent<HTMLInputElement>) => {
    const query = e.target.value;
    setBuscarPaciente(query);
    setMostrarOpciones(true);
    // Si el usuario borra el texto, limpiar selección
    if (!query.trim()) {
      setPacienteSeleccionado(null);
    }
  };

  const seleccionarPaciente = (p: Paciente) => {
    setPacienteSeleccionado({
      ...p,
      label: `${p.nombre ?? ''} ${p.apellido ?? ''}`.trim() + (p.dni ? ` — DNI: ${p.dni}` : ''),
    });
    setBuscarPaciente(`${p.nombre ?? ''} ${p.apellido ?? ''}`.trim() + (p.dni ? ` (DNI: ${p.dni})` : ''));
    setMostrarOpciones(false);
  };

  const formatearFecha = (fecha: string) => {
    const d = new Date(fecha);
    return d.toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit', year: 'numeric' });
  };

  const estaVencido = (fecha: string) => new Date(fecha) < new Date();

  // Resolver nombre del paciente para la tabla
  const getPacienteNombre = (cupon: Cupon) => {
    // El backend devuelve id_paciente en la respuesta del listado
    const idPaciente = (cupon as Cupon & { id_paciente?: number }).id_paciente;
    if (!idPaciente) return '—';
    const p = todosPacientes.find(p => p.id_paciente === idPaciente);
    if (!p) return `ID: ${idPaciente}`;
    return `${p.nombre ?? ''} ${p.apellido ?? ''}`.trim() + (p.dni ? ` (DNI: ${p.dni})` : '');
  };

  if (error) {
    return <div className="alert alert-danger">{error}</div>;
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Cupones</h1>
        <p className="page-subtitle">Asignación digital de unidades de cupón a pacientes. D-19: reduce disponibilidad del médico.</p>
      </div>

      {errorGeneral && (
        <div style={{ 
          padding: '12px 16px', 
          marginBottom: '16px', 
          borderRadius: '6px', 
          background: '#fdecea', 
          border: '1px solid #e57373', 
          color: '#c62828', 
          fontSize: 'var(--text-sm)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '12px'
        }}>
          <span style={{ flex: 1 }}>{errorGeneral}</span>
          <Button 
            variant="secondary" 
            size="sm" 
            onClick={() => setErrorGeneral(null)}
            style={{ padding: '4px 10px', fontSize: 'var(--text-xs)' }}
          >
            Cerrar
          </Button>
        </div>
      )}

      <Card>
        <SectionHeader title="Cupones asignados por gerente" tag={<Tag variant="bd">1 · BD: cupones del médico</Tag>} />
        <Table
          columns={[
            { key: 'codigo', header: 'Cupón' },
            { key: 'porcentaje', header: 'Descuento', render: (item) => `${item.porcentaje_descuento}%` },
            { key: 'paciente', header: 'Paciente', render: (item) => getPacienteNombre(item) },
            { key: 'estudio', header: 'Estudio' },
            {
              key: 'estado',
              header: 'Estado',
              render: (item: Cupon) => {
                const variants: Record<string, 'success' | 'default' | 'urgent' | 'muted'> = {
                  Disponible: 'success',
                  Medico: 'default',
                  Paciente: 'urgent',
                  Usado: 'muted',
                };
                const estadoLabel = item.estado.charAt(0).toUpperCase() + item.estado.slice(1);
                return <StatePill variant={variants[estadoLabel] || 'default'}>{estadoLabel}</StatePill>;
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
                item.estado === 'disponible' || item.estado === 'medico' ? (
                  <Button size="sm" variant="primary" onClick={() => handleAsignarClick(item)}>Asignar a paciente</Button>
                ) : item.estado === 'paciente' ? (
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
        <div className="modal-overlay" onClick={() => { setShowAsignarModal(false); setErrorGeneral(null); }}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>Asignar cupón {selectedCupon.codigo} a paciente</h3>
            <form onSubmit={handleAsignarSubmit}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                <label style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--color-text)' }}>Cupón (readonly)</label>
                <input
                  type="text"
                  value={selectedCupon.codigo}
                  readOnly
                  style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%', background: 'var(--color-bg-muted)' }}
                />
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                <label style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--color-text)' }}>
                  Paciente
                  {pacienteSeleccionado && (
                    <Tag variant="src" style={{ marginLeft: '8px', fontSize: 'var(--text-xs)' }}>
                      {pacienteSeleccionado.label}
                    </Tag>
                  )}
                </label>
                <div style={{ position: 'relative' }}>
                  <input
                    type="text"
                    placeholder={pacienteSeleccionado ? 'Paciente seleccionado — editar para cambiar' : 'Buscar por DNI, nombre o apellido...'}
                    value={buscarPaciente}
                    onChange={handleBuscarPacientes}
                    onFocus={() => setMostrarOpciones(true)}
                    onBlur={() => {
                      // Dejamos un pequeño delay para permitir clic en opciones
                      setTimeout(() => setMostrarOpciones(false), 150);
                    }}
                    style={{ padding: '8px', borderRadius: '6px', border: '1px solid var(--color-border)', width: '100%' }}
                    disabled={enviando}
                  />
                  {mostrarOpciones && pacientesFiltrados.length > 0 && (
                    <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, background: 'var(--color-card-bg)', border: '1px solid var(--color-border)', borderRadius: '6px', maxHeight: '200px', overflow: 'auto', zIndex: 10, boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}>
                      {pacientesFiltrados.map(p => (
                        <div
                          key={p.id_paciente}
                          onMouseDown={(e) => {
                            e.preventDefault(); // evita que onBlur cierre el dropdown antes de ejecutar onClick
                            seleccionarPaciente(p);
                          }}
                          style={{ padding: '8px 12px', cursor: 'pointer', borderBottom: '1px solid var(--color-border)' }}
                        >
                          {p.nombre ?? ''} {p.apellido ?? ''} — DNI: {p.dni ?? '—'}
                        </div>
                      ))}
                    </div>
                  )}
                  {!pacientesCargados && !mostrarOpciones && (
                    <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '4px' }}>
                      Cargando pacientes…
                    </p>
                  )}
                </div>
              </div>

              {errorAsignar && (
                    <div style={{ padding: '8px 12px', marginTop: '8px', borderRadius: '6px', background: '#fdecea', border: '1px solid #e57373', color: '#c62828', fontSize: 'var(--text-sm)' }}>
                      {errorAsignar}
                    </div>
                  )}
                  <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
                <Button variant="primary" type="submit" disabled={!pacienteSeleccionado || enviando}>
                  {enviando ? 'Asignando...' : 'Asignar'}
                </Button>
                <Button variant="secondary" type="button" onClick={() => {
                  setShowAsignarModal(false);
                  setPacienteSeleccionado(null);
                  setBuscarPaciente('');
                  setMostrarOpciones(false);
                  setErrorGeneral(null);
                }} disabled={enviando}>Cancelar</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}