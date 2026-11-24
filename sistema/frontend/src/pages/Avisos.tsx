import { useCallback, useEffect, useState } from 'react';
import { Alert, Card, Paginador, SectionHeader, Table, Tag, Skeleton } from '@/components/ui';
import { notificacionesService } from '@/services/notificaciones';
import { formatearFechaHora } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { AvisoInterno } from '@/types';

/** Lista de Avisos internos (ESC-48, O41 I3; Deseable). Cada usuario ve solo sus Avisos. Contenido: P-12. */
export function Avisos() {
  const [avisos, setAvisos] = useState<AvisoInterno[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const cargar = useCallback((numero: number) =>
    notificacionesService.misAvisos(numero)
      .then((p) => {
        setAvisos(p.items);
        setTotal(p.count);
        setPagina(numero);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los avisos.'))
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar(1);
  }, [cargar]);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Mis avisos</h1>
        <p className="page-subtitle">Avisos que el sistema le envió por correo electrónico.</p>
      </div>
      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      <Card>
        <SectionHeader title={`Avisos recibidos · ${total}`} tag={<Tag variant="pend">P-12</Tag>} />
        {cargando ? <Skeleton etiqueta="Cargando" /> : (
          <Table<AvisoInterno>
            columns={[
              { key: 'fecha', header: 'Fecha', render: (a) => formatearFechaHora(a.fecha_envio) },
              { key: 'evento', header: 'Aviso', render: (a) => a.evento },
              { key: 'estudio', header: 'Estudio', render: (a) => a.codigo_estudio ?? '—' },
              { key: 'canal', header: 'Canal', render: (a) => a.canal },
            ]}
            data={avisos}
            keyExtractor={(a) => String(a.id)}
            emptyMessage="Todavía no recibió avisos."
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
          unidad="avisos" onCambiar={(n) => { setCargando(true); void cargar(n); }} />
      </Card>
    </div>
  );
}
