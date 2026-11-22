import { useEffect, useState } from 'react';
import { Card, SectionHeader, Table, Tag, StatePill, Button, Input } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import type { EstudioListOut } from '@/types';

export function MisEstudios() {
  const [filtroEstado, setFiltroEstado] = useState<string>('');
  const [filtroPatologia, setFiltroPatologia] = useState<string>('');
  const {
    listarEstudios,
    loading,
    error,
    clearError,
  } = useEstudios();
  const [estudios, setEstudios] = useState<EstudioListOut[]>([]);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    listarEstudios({ estado: filtroEstado || undefined, patologia: filtroPatologia || undefined })
      .then((resultado) => {
        if (resultado) {
          setEstudios(resultado.items);
          setTotal(resultado.count);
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

      {error && <div style={{ color: '#8F3E07', padding: '0 20px 12px' }}>{error}</div>}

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
          <p style={{ padding: '0 20px 20px' }} aria-live="polite">Cargando…</p>
        ) : (
          <Table<EstudioListOut>
            columns={[
              { key: 'id', header: 'Estudio', render: (e) => `[EST-${String(e.id_estudio).padStart(4, '0')}]` },
              { key: 'paciente', header: 'Paciente', render: (e) => String(e.id_paciente) },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') || '—' },
              {
                key: 'estado',
                header: 'Estado',
                render: (e) => <StatePill variant={e.estado === 'Informado' ? 'success' : 'default'}>{e.estado}</StatePill>,
              },
              { key: 'fecha', header: 'Actualizado', render: (e) => e.fecha_actualizacion },
              {
                key: 'actions',
                header: 'Acciones',
                render: () => (
                  <Button size="sm" variant="secondary" type="button">Ver detalle</Button>
                ),
              },
            ]}
            data={estudios}
            keyExtractor={(item) => String(item.id_estudio)}
            emptyMessage="No hay estudios registrados"
          />
        )}
      </Card>

      <Card>
        <SectionHeader title="Reanálisis" tag={<Tag variant="pend">P-05</Tag>} />
        <p style={{ fontSize: '13px', color: '#4A5563', marginBottom: '12px' }}>
          Reanálisis del exoma sin nueva extracción. Actor que lo solicita, costo e inicio pendientes.
        </p>
        <Button variant="secondary" type="button">Solicitar reanálisis</Button>
      </Card>
    </div>
  );
}
