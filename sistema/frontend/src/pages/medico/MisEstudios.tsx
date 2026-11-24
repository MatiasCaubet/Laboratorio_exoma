import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, SectionHeader, Table, Tag, StatePill, Button, Input, Skeleton } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import type { EstudioListOut } from '@/types';

export function MisEstudios() {
  const navigate = useNavigate();
  const [filtroEstado, setFiltroEstado] = useState<string>('');
  const [filtroPatologia, setFiltroPatologia] = useState<string>('');
  const {
    listarEstudios,
    loading,
    error,
    clearError,
  } = useEstudios();
  const [estudios, setEstudios] = useState<EstudioListOut[]>([]);

  useEffect(() => {
    listarEstudios({ estado: filtroEstado || undefined, patologia: filtroPatologia || undefined })
      .then((resultado) => {
        if (resultado) {
          setEstudios(resultado.items);
        }
      })
      .catch(() => clearError());
  }, [listarEstudios, filtroEstado, filtroPatologia, clearError]);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Estudios de mis pacientes</h1>
        <p className="page-subtitle">Estado de trazabilidad de cada estudio solicitado, con su informe cuando está disponible. D-15: acceso a estudios propios.</p>
      </div>

      {error && <div style={{ color: 'var(--color-danger-text)', padding: '0 20px 12px' }}>{error}</div>}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '24px', alignItems: 'flex-start' }}>
        <main style={{ flex: '999 1 560px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <Card>
            <SectionHeader
              title="Filtros"
              actions={
                <div style={{ display: 'flex', gap: '8px' }}>
                  <Input placeholder="Buscar por patología..." value={filtroPatologia} onChange={(e) => setFiltroPatologia(e.target.value)} style={{ width: '300px' }} />
                  <select
                    value={filtroEstado}
                    onChange={(e) => setFiltroEstado(e.target.value)}
                    className="in"
                    style={{ width: '200px' }}
                  >
                    <option value="">Todos</option>
                    <option value="Creado">Creado</option>
                    <option value="Por pagar">Por pagar</option>
                    <option value="Pendiente de autorización">Pendiente de autorización</option>
                    <option value="Turno sacado">Turno sacado</option>
                    <option value="Listo para retirar">Listo para retirar</option>
                    <option value="En viaje a la Facility de secuenciación">En viaje a la Facility de secuenciación</option>
                    <option value="Siendo procesado en la Facility de secuenciación">Siendo procesado en la Facility de secuenciación</option>
                    <option value="Datos crudos recibidos desde la Facility de secuenciación">Datos crudos recibidos desde la Facility de secuenciación</option>
                    <option value="En análisis de un bioinformático">En análisis de un bioinformático</option>
                    <option value="Informado">Informado</option>
                  </select>
                  <Button variant="primary" type="button" onClick={() => {}}>Filtrar</Button>
                </div>
              }
            />
            {loading ? (
              <Skeleton etiqueta="Cargando" />
            ) : (
              <Table<EstudioListOut>
                columns={[
                  { key: 'id', header: 'Estudio', render: (e) => `[EST-${String(e.id).padStart(4, '0')}]` },
                  { key: 'paciente', header: 'Paciente', render: (e) => e.paciente },
                  { key: 'patologias', header: 'Patologías', render: (e) => e.patologias || '—' },
                  {
                    key: 'estado',
                    header: 'Estado',
                    render: (e) => <StatePill variant={e.estado === 'Informado' ? 'success' : 'default'}>{e.estado}</StatePill>,
                  },
                  {
                    key: 'actions',
                    header: 'Acciones',
                    render: (e) => (
                      <Button size="sm" variant="secondary" type="button" onClick={() => navigate(`/medico/estudios/${e.id}`)}>
                        Ver detalle
                      </Button>
                    ),
                  },
                ]}
                data={estudios}
                keyExtractor={(item) => String(item.id)}
                emptyMessage="No hay estudios registrados"
              />
            )}
          </Card>

          <Card>
            <SectionHeader title="Reanálisis" tag={<Tag variant="pend">P-05</Tag>} />
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginBottom: '12px' }}>
              Reanálisis del exoma sin nueva extracción. Actor que lo solicita, cómo se eligen los genes y su precio pendientes.
            </p>
            <Button variant="secondary" type="button" disabled>Solicitar reanálisis</Button>
          </Card>
        </main>

        <aside className="card" style={{ flex: '1 1 300px', maxWidth: '380px', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <h2 className="sec" style={{ marginBottom: '8px' }}>Flujo de datos de esta pantalla</h2>
          <div className="fl"><Tag variant="bd" style={{ alignSelf: 'flex-start' }}>1 · BD ⇄ Estudios / Historial</Tag> Lectura de los estudios de los pacientes del médico y del estado vigente de cada uno. Rótulo de acceso: Estudios de mis pacientes (D-15), sin cambio de permisos.</div>
          <div className="fl"><Tag variant="bd" style={{ alignSelf: 'flex-start' }}>2 · BD ⇄ Informes / Variantes</Tag> Lectura del resultado y de las variantes registradas por el bioinformático.</div>
          <div className="fl"><Tag variant="out" style={{ alignSelf: 'flex-start' }}>3 · SALIDA → PDF</Tag> Descarga del informe individual en PDF.</div>
          <div className="fl"><Tag variant="out" style={{ alignSelf: 'flex-start' }}>4 · SALIDA → aviso</Tag> Aviso de informe disponible al médico y al paciente. Canal no definido.</div>
          <div className="fl"><Tag variant="pend" style={{ alignSelf: 'flex-start' }}>P-03 · P-05 · P-12</Tag> Señal de recepción e inicio en la Facility de secuenciación; iniciador y precio del reanálisis; lista de avisos internos: pendientes.</div>
        </aside>
      </div>
    </div>
  );
}