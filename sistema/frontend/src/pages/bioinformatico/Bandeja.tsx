import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Alert, Button, Card, PageHeader, Paginador, StatePill, Table, Skeleton, Tabs, TabsContent, TabsList, TabsTrigger,
  useConfirmar,
} from '@/components/ui';
import { ApiError } from '@/services/api';
import { TAMANIO_PAGINA, codigoEstudio, formatearFecha, resultadosService } from '@/services/resultados';
import type { EstudioBandeja } from '@/types';

type Pestania = 'disponibles' | 'asignados';

export function Bandeja() {
  const navigate = useNavigate();
  const [parametros, setParametros] = useSearchParams();
  const pestania: Pestania = parametros.get('tab') === 'asignados' ? 'asignados' : 'disponibles';
  const setPestania = (valor: Pestania) => setParametros(valor === 'asignados' ? { tab: 'asignados' } : {});
  const [disponibles, setDisponibles] = useState<EstudioBandeja[]>([]);
  const [totalDisponibles, setTotalDisponibles] = useState(0);
  const [paginaCola, setPaginaCola] = useState(1);
  const [asignados, setAsignados] = useState<EstudioBandeja[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tomando, setTomando] = useState<number | null>(null);

  // Solo actualiza estado al resolver la promesa (regla react-hooks/set-state-in-effect).
  const cargar = useCallback((numero = 1) =>
    Promise.all([resultadosService.bandeja(numero), resultadosService.enAnalisis()])
      .then(([cola, propios]) => {
        setDisponibles(cola.items);
        setTotalDisponibles(cola.count);
        setPaginaCola(numero);
        setAsignados(propios);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar la bandeja.'))
      .finally(() => setCargando(false)), []);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  const confirmar = useConfirmar();
  const tomar = async (id: number) => {
    const ok = await confirmar({
      titulo: `¿Tomar el estudio ${codigoEstudio(id)}?`,
      descripcion: 'Queda asignado a vos, pasa a «En análisis de un bioinformático» y sale de la cola de los demás. No se puede devolver a la cola.',
      confirmar: 'Tomar estudio',
    });
    if (!ok) return;
    setTomando(id);
    setError(null);
    try {
      await resultadosService.tomar(id);
      navigate(`/bioinformatico/variantes/${id}`);
    } catch (e) {
      // 409: otro bioinformático lo tomó primero (toma exclusiva, S06 I1).
      setError(e instanceof ApiError && e.status === 409
        ? 'Otro bioinformático ya tomó este estudio. La cola se actualizó.'
        : e instanceof Error ? e.message : 'No se pudo tomar el estudio.');
      await cargar();
    } finally {
      setTomando(null);
    }
  };

  const columnas = [
    {
      key: 'prioridad',
      header: 'Prioridad',
      render: (item: EstudioBandeja, indice: number) =>
        item.pompe_urgente
          ? <StatePill variant="urgent">Pompe urgente</StatePill>
          : <span>{(paginaCola - 1) * TAMANIO_PAGINA + indice + 1}</span>,
    },
    { key: 'estudio', header: 'Estudio', render: (item: EstudioBandeja) => codigoEstudio(item.id_estudio) },
    { key: 'patologias', header: 'Patologías', render: (item: EstudioBandeja) => item.patologias.join(', ') },
    { key: 'genes', header: 'Genes', render: (item: EstudioBandeja) => item.cantidad_genes },
    {
      key: 'hallazgos',
      header: 'Hallazgos secundarios',
      render: (item: EstudioBandeja) => (item.solicita_hallazgos_secundarios ? 'Sí' : 'No'),
    },
    {
      key: 'datos',
      header: 'Datos recibidos',
      render: (item: EstudioBandeja) => formatearFecha(item.fecha_recepcion_datos_crudos),
    },
    { key: 'estado', header: 'Estado', render: (item: EstudioBandeja) => <StatePill>{item.estado}</StatePill> },
    {
      key: 'accion',
      header: 'Acción',
      render: (item: EstudioBandeja) => (
        <Button size="sm" variant="primary" type="button" isLoading={tomando === item.id_estudio}
          disabled={tomando !== null} onClick={() => void tomar(item.id_estudio)}>
          Tomar estudio
        </Button>
      ),
    },
  ];

  const titulo = pestania === 'asignados' ? 'Estudios asignados en análisis' : 'Estudios disponibles para análisis';
  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={titulo}
        description={pestania === 'asignados'
          ? 'Los estudios que tomaste. Registrá sus variantes y emití el informe.'
          : 'Estudios con datos crudos recibidos, todavía sin bioinformático. Primero los Pompe urgente; después, por fecha de recepción.'}
      />

      {error && <Alert variant="danger">{error}</Alert>}

      <Tabs value={pestania} onValueChange={(v) => setPestania(v as Pestania)} className="gap-4">
        <TabsList className="h-auto flex-wrap">
          <TabsTrigger value="disponibles" className="h-9 cursor-pointer px-3">Disponibles ({totalDisponibles})</TabsTrigger>
          <TabsTrigger value="asignados" className="h-9 cursor-pointer px-3">Asignados a mí ({asignados.length})</TabsTrigger>
        </TabsList>

        <TabsContent value="disponibles">
          <Card className="p-0">
            {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando estudios" /></div> : (
              <Table<EstudioBandeja> columns={columnas} data={disponibles}
                keyExtractor={(item) => String(item.id_estudio)} emptyMessage="No hay estudios disponibles para tomar" />
            )}
            <Paginador pagina={paginaCola} total={totalDisponibles} tamanio={TAMANIO_PAGINA} cargando={cargando}
              unidad="estudios" onCambiar={(n) => { setCargando(true); void cargar(n); }} />
          </Card>
        </TabsContent>

        <TabsContent value="asignados">
          <Card className="p-0">
            {cargando ? <div className="p-4"><Skeleton etiqueta="Cargando estudios" /></div> : (
              <Table<EstudioBandeja>
                columns={[
                  { key: 'estudio', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id_estudio)}</span> },
                  {
                    key: 'patologias', header: 'Patologías', render: (e) => (
                      <span className="inline-flex flex-wrap items-center gap-1.5">
                        {e.patologias.join(', ')}
                        {e.pompe_urgente && <StatePill variant="urgent">Pompe urgente</StatePill>}
                      </span>
                    ),
                  },
                  { key: 'estado', header: 'Estado', render: (e) => <StatePill>{e.estado}</StatePill> },
                  {
                    key: 'accion', header: 'Acción', render: (e) => (
                      <Button size="sm" variant="primary" onClick={() => navigate(`/bioinformatico/variantes/${e.id_estudio}`)}>
                        Registrar variantes
                      </Button>
                    ),
                  },
                ]}
                data={asignados}
                keyExtractor={(e) => String(e.id_estudio)}
                onRowClick={(e) => navigate(`/bioinformatico/variantes/${e.id_estudio}`)}
                emptyMessage="No tenés estudios en análisis"
              />
            )}
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
