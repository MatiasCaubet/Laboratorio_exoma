// Simulación de la demo: el aviso del centro de extracción («la muestra está lista») llega normalmente por mensajería
// desde el centro. En la demo el Administrativo lo registra desde acá, con el volumen si se conoce. Cada registro se
// confirma y avisa el resultado (Nielsen N1/N5, Mandel 1).
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Alert, Button, Card, Input, Modal, Paginador, Skeleton, Table, Tag } from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { avisoCentroService } from '@/services/extracciones';
import { formatearFechaHora } from '@/services/logistica';
import { TAMANIO_PAGINA } from '@/services/resultados';
import type { TurnoSinAviso } from '@/types';

const VOLUMEN = /^\d{1,4}([.,]\d{1,2})?$/;

export function AvisoCentroDemo({ alRegistrar }: { alRegistrar: () => void }) {
  const [turnos, setTurnos] = useState<TurnoSinAviso[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [elegido, setElegido] = useState<TurnoSinAviso | null>(null);
  const [volumen, setVolumen] = useState('');
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback((numero: number) => {
    return avisoCentroService.turnosSinAviso(numero)
      .then((p) => {
        setTurnos(p.items);
        setTotal(p.count);
        setPagina(numero);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los turnos.'))
      .finally(() => setCargando(false));
  }, []);

  useEffect(() => {
    void cargar(1);
  }, [cargar]);

  const errorVolumen = volumen.trim() && (!VOLUMEN.test(volumen.trim()) || Number(volumen.replace(',', '.')) <= 0)
    ? 'Escribí los mililitros con hasta dos decimales, por ejemplo 2,5.' : null;

  const registrar = async (e: FormEvent) => {
    e.preventDefault();
    if (!elegido || errorVolumen) return;
    setGuardando(true);
    setError(null);
    try {
      const valor = volumen.trim() ? volumen.trim().replace(',', '.') : null;
      const aviso = await avisoCentroService.registrar(elegido.id_turno, valor);
      avisarExito(aviso.insuficiente
        ? `Aviso registrado para ${elegido.estudio}: muestra insuficiente, se habilitó un turno nuevo.`
        : `Aviso registrado para ${elegido.estudio}: la muestra está lista para retirar.`);
      setElegido(null);
      setVolumen('');
      await cargar(1);
      alRegistrar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo registrar el aviso.');
    } finally {
      setGuardando(false);
    }
  };

  return (
    <Card className="p-0">
      <div className="flex flex-col gap-2 px-4 pt-4">
        <p className="m-0 text-sm text-muted-foreground">
          Turnos de hoy o anteriores que todavía no tienen el aviso del centro. Registrá el aviso cuando el centro
          informa que la muestra está lista. <Tag variant="api">Simulación de la demo</Tag>
        </p>
        {error && <Alert variant="danger" role="alert">{error}</Alert>}
      </div>
      {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando turnos" /></div> : (
        <Table<TurnoSinAviso>
          columns={[
            { key: 'fecha', header: 'Turno', render: (t) => formatearFechaHora(t.fecha_hora) },
            { key: 'estudio', header: 'Estudio', render: (t) => t.estudio },
            { key: 'centro', header: 'Centro', render: (t) => t.centro },
            {
              key: 'accion', header: 'Acción', render: (t) => (
                <Button size="sm" variant="primary" onClick={() => { setElegido(t); setVolumen(''); }}>
                  Registrar aviso del centro
                </Button>
              ),
            },
          ]}
          data={turnos}
          keyExtractor={(t) => String(t.id_turno)}
          emptyMessage="No hay turnos esperando el aviso del centro."
        />
      )}
      <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={cargando}
        unidad="turnos" onCambiar={(n) => { setCargando(true); void cargar(n); }} />

      <Modal isOpen={elegido !== null} onClose={() => setElegido(null)}
        title={`Aviso del centro para ${elegido?.estudio ?? ''}`}
        description="La muestra queda lista para que la retire el transportista. Con menos de 2 ml se habilita un turno nuevo sin costo.">
        <form onSubmit={registrar} className="flex flex-col gap-4">
          <Input label="Volumen (ml)" inputMode="decimal" placeholder="Por ejemplo 2,5" maxLength={7} value={volumen}
            onChange={(e) => setVolumen(e.target.value.replace(/[^\d.,]/g, ''))}
            helperText="Opcional: dejalo vacío si el centro no informó el volumen."
            error={errorVolumen ?? undefined} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setElegido(null)} disabled={guardando}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={guardando} disabled={Boolean(errorVolumen)}>
              Registrar aviso
            </Button>
          </div>
        </form>
      </Modal>
    </Card>
  );
}
