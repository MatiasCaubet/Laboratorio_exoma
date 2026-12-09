import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Alert, Card, PageHeader, Paginador, Table, Skeleton, Tag } from '@/components/ui';
import { useAuth } from '@/hooks/useAuth';
import { notificacionesService } from '@/services/notificaciones';
import { formatearFechaHora } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { AvisoInterno } from '@/types';

const CANAL: Record<string, string> = { email: 'Correo', correo: 'Correo', whatsapp: 'WhatsApp', telegram: 'Telegram' };

// Detalle del estudio según el rol, para ir del aviso al estudio con un clic (Mandel 2).
const RUTA_ESTUDIO: Record<string, (id: number) => string> = {
  medico: (id) => `/medico/estudios/${id}`,
  paciente: (id) => `/paciente/historial/${id}`,
  bioinformatico: (id) => `/bioinformatico/variantes/${id}`,
};

/** Lista de Avisos internos (ESC-48, O41 I3; Deseable). Cada usuario ve solo sus Avisos. Contenido: P-12. */
export function Avisos() {
  const { user } = useAuth();
  const enlaceEstudio = (codigo: string | null) => {
    const id = codigo ? Number(codigo.replace(/\D/g, '')) : NaN;
    const ruta = user ? RUTA_ESTUDIO[user.rol] : undefined;
    if (!codigo) return '—';
    return ruta && id > 0 ? <Link to={ruta(id)} className="font-mono">{codigo}</Link> : <span className="font-mono">{codigo}</span>;
  };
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
    <div className="flex flex-col gap-4">
      <PageHeader title="Mis avisos" description={`Avisos que te envió el sistema${total ? ` · ${total} en total` : ''}.`} />
      {error && <Alert variant="danger">{error}</Alert>}
      <Card className="p-0">
        {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando avisos" /></div> : (
          <Table<AvisoInterno>
            columns={[
              { key: 'fecha', header: 'Fecha', render: (a) => formatearFechaHora(a.fecha_envio) },
              { key: 'evento', header: 'Aviso', render: (a) => a.evento },
              { key: 'estudio', header: 'Estudio', render: (a) => enlaceEstudio(a.codigo_estudio ?? null) },
              {
                key: 'canal', header: 'Canal', render: (a) => (a.correo_enviado
                  ? CANAL[a.canal?.toLowerCase()] ?? a.canal
                  : <Tag variant="pend" title={a.reenviable
                    ? 'El correo no se pudo enviar. El laboratorio puede volver a enviarlo.'
                    : 'El correo no se pudo enviar y no se vuelve a enviar automáticamente.'}>Correo no enviado</Tag>),
              },
            ]}
            data={avisos}
            keyExtractor={(a) => String(a.id)}
            emptyMessage="Todavía no recibiste avisos"
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
          unidad="avisos" onCambiar={(n) => { setCargando(true); void cargar(n); }} />
      </Card>
    </div>
  );
}
