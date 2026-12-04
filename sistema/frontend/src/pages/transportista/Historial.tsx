// Historial de recorridos del Transportista: Órdenes del día anteriores, de solo lectura.
// CT (P-54, DECISIONES.md): consulta decidida por el equipo, sin respaldo en LEL/escenarios. No hay estado de
// «recorrido completado»: las Muestras se atribuyen al día por su fecha de recogida, no a la Orden.
import { useCallback, useEffect, useState } from 'react';
import { Alert, Card, Paginador, SectionHeader, Skeleton, Table } from '@/components/ui';
import { logisticaService } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { RecorridoHistorial } from '@/types';

const formatearFecha = (fecha: string) =>
  new Date(`${fecha}T00:00:00`).toLocaleDateString('es-AR', { weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric' });

export function Historial() {
  const [recorridos, setRecorridos] = useState<RecorridoHistorial[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const cargar = useCallback((numero: number) =>
    logisticaService.historial(numero)
      .then((r) => {
        setRecorridos(r.items);
        setTotal(r.count);
        setPagina(numero);
        setError(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar el historial de recorridos.'))
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar(1);
  }, [cargar]);

  const irAPagina = (numero: number) => {
    setCargando(true);
    void cargar(numero);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <header style={{ padding: '16px', background: 'var(--color-header)', color: '#FFFFFF', display: 'flex', flexDirection: 'column', gap: '4px', borderRadius: '8px' }}>
        <span style={{ fontWeight: 600, fontSize: '0.9375rem' }}>Historial de recorridos</span>
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-light)' }}>Órdenes del día anteriores a hoy</span>
      </header>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px 0' }}>
          <SectionHeader title="Recorridos anteriores"
            subtitle="Las muestras son las que recogiste ese día; «con llegada» son las que ya tienen registrada la llegada al laboratorio central." />
        </div>
        {cargando ? <Skeleton etiqueta="Cargando" /> : (
          <Table<RecorridoHistorial>
            columns={[
              { key: 'fecha', header: 'Fecha', render: (r) => formatearFecha(r.fecha) },
              {
                key: 'paradas', header: 'Paradas', render: (r) => (
                  <ol style={{ margin: 0, paddingLeft: '1.25rem' }}>
                    {r.paradas.map((p) => <li key={p.posicion}>{p.centro}</li>)}
                  </ol>
                ),
              },
              { key: 'recogidas', header: 'Muestras recogidas', render: (r) => r.muestras_recogidas },
              { key: 'llegada', header: 'Con llegada', render: (r) => `${r.muestras_con_llegada} de ${r.muestras_recogidas}` },
            ]}
            data={recorridos}
            keyExtractor={(r) => String(r.id_orden)}
            emptyMessage="Todavía no tenés recorridos anteriores."
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
          unidad="recorridos" onCambiar={irAPagina} />
      </Card>
    </div>
  );
}
