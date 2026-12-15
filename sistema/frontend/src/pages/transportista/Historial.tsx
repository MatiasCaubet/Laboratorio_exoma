// Historial de recorridos del Transportista: Órdenes del día cerradas, de solo lectura.
// CT (P-54, DECISIONES.md): consulta decidida por el equipo, sin respaldo en LEL/escenarios. Las Muestras se
// atribuyen a la Orden por fecha de recogida, desde su día hasta el cierre.
import { useCallback, useEffect, useState } from 'react';
import { Alert, Card, PageHeader, Paginador, SectionHeader, Skeleton, Table } from '@/components/ui';
import { logisticaService } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { RecorridoHistorial } from '@/types';
import { fechaLarga } from '@/lib/formato';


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
      <PageHeader title="Historial de recorridos" description="Tus órdenes del día ya cerradas." />

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px 0' }}>
          <SectionHeader title="Recorridos anteriores"
            subtitle="Las muestras son las que recogiste desde la fecha de la orden hasta su cierre; «con llegada» son las que ya tienen registrada la llegada al laboratorio central." />
        </div>
        {cargando ? <Skeleton etiqueta="Cargando" /> : (
          <Table<RecorridoHistorial>
            columns={[
              { key: 'fecha', header: 'Fecha', render: (r) => fechaLarga(r.fecha) },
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
            emptyMessage="Todavía no tenés recorridos cerrados."
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
          unidad="recorridos" onCambiar={irAPagina} />
      </Card>
    </div>
  );
}
