import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
// Registro de variantes e informe (Bioinformático): migas y vuelta a la bandeja, selectores de shadcn, motivo visible
// cuando una variante no se puede registrar, confirmación y aviso al emitir el informe (Nielsen N1, N3, N5).
import { Download } from 'lucide-react';
import {
  Alert, Button, Card, DatoLectura, PageHeader, SectionHeader, Select, Table, Tag, Skeleton, Tooltip, TooltipContent,
  TooltipTrigger, useConfirmar,
} from '@/components/ui';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import {
  ESTADO_EN_ANALISIS, RESULTADOS_ESTUDIO, codigoEstudio, formatearFecha, resultadosService, type ResultadoEstudio,
} from '@/services/resultados';
import type { DetalleEstudioBio, VarianteDisponible, VarianteRegistrada, VariantesDisponibles } from '@/types';

const TAMANIO = 20;

function mensaje(e: unknown, defecto: string) {
  return e instanceof ApiError || e instanceof Error ? e.message : defecto;
}

export function Variantes() {
  const { estudioId } = useParams();
  const id = Number(estudioId);
  const navigate = useNavigate();
  const [detalle, setDetalle] = useState<DetalleEstudioBio | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [gen, setGen] = useState('');
  const [pagina, setPagina] = useState<VariantesDisponibles | null>(null);
  const [cargandoVariantes, setCargandoVariantes] = useState(false);
  const [registrando, setRegistrando] = useState<string | null>(null);
  const [resultado, setResultado] = useState<ResultadoEstudio | ''>('');
  const [emitiendo, setEmitiendo] = useState(false);
  const confirmar = useConfirmar();

  const cargarDetalle = useCallback(() =>
    resultadosService.detalle(id)
      .then((datos) => {
        setDetalle(datos);
        setGen((actual) => actual || datos.genes[0]?.nombre || '');
      })
      .catch((e) => setError(mensaje(e, 'No se pudo cargar el estudio.')))
      .finally(() => setCargando(false)), [id]);

  useEffect(() => {
    if (Number.isFinite(id)) void cargarDetalle();
  }, [id, cargarDetalle]);

  const consultarVariantes = useCallback((desplazamiento: number, vigente: () => boolean = () => true) =>
    resultadosService.variantesDisponibles(id, gen, TAMANIO, desplazamiento)
      .then((respuesta) => {
        if (vigente()) setPagina(respuesta);
      })
      .catch((e) => {
        if (vigente()) setError(mensaje(e, 'No se pudieron consultar las variantes.'));
      })
      .finally(() => {
        if (vigente()) setCargandoVariantes(false);
      }), [gen, id]);

  // Paginación: evento del usuario, puede marcar la carga antes de consultar.
  const buscarVariantes = (desplazamiento: number) => {
    setCargandoVariantes(true);
    setError(null);
    void consultarVariantes(desplazamiento);
  };

  // Al cambiar de gen se descarta la respuesta del gen anterior (evita la carrera).
  useEffect(() => {
    let vigente = true;
    if (gen && detalle?.estado === ESTADO_EN_ANALISIS) void consultarVariantes(0, () => vigente);
    return () => {
      vigente = false;
    };
  }, [gen, detalle?.estado, consultarVariantes]);

  const registrar = async (variante: VarianteDisponible) => {
    setRegistrando(variante.identificador);
    setError(null);
    try {
      await resultadosService.registrarVariante(id, gen, variante.identificador);
      avisarExito('Variante registrada', `${gen} · ${variante.identificador}`);
      await cargarDetalle();
    } catch (e) {
      setError(mensaje(e, 'No se pudo registrar la variante.'));
    } finally {
      setRegistrando(null);
    }
  };

  const emitir = async () => {
    if (!resultado) return;
    const ok = await confirmar({
      titulo: `¿Emitir el informe con resultado ${resultado.toLowerCase()}?`,
      descripcion: 'Se genera el PDF, el estudio pasa a Informado y se avisa al médico y al paciente. Después no se pueden sumar variantes.',
      confirmar: 'Emitir informe',
    });
    if (!ok) return;
    setEmitiendo(true);
    setError(null);
    try {
      await resultadosService.emitirInforme(id, resultado);
      avisarExito(`Informe de ${codigoEstudio(id)} emitido`, 'Se avisó al médico y al paciente.');
      navigate('/bioinformatico/informados');
    } catch (e) {
      setError(mensaje(e, 'No se pudo emitir el informe.'));
    } finally {
      setEmitiendo(false);
    }
  };

  const migas = [{ label: 'Estudios asignados', to: '/bioinformatico/bandeja?tab=asignados' }, { label: Number.isFinite(id) ? codigoEstudio(id) : 'Estudio' }];
  const volver = { to: '/bioinformatico/bandeja?tab=asignados', label: 'Volver a mis estudios' };
  if (!Number.isFinite(id)) return <><PageHeader title="Estudio" breadcrumbs={migas} volver={volver} /><Alert variant="danger">El enlace no corresponde a un estudio.</Alert></>;
  if (cargando) return <><PageHeader title={`Estudio ${codigoEstudio(id)}`} breadcrumbs={migas} /><Card><Skeleton etiqueta="Cargando estudio" /></Card></>;
  if (!detalle) return <><PageHeader title={`Estudio ${codigoEstudio(id)}`} breadcrumbs={migas} volver={volver} /><Alert variant="danger">{error ?? 'Este estudio no está disponible para vos.'}</Alert></>;

  const enAnalisis = detalle.estado === ESTADO_EN_ANALISIS;
  const registradas = new Set(detalle.variantes.map((v) => v.identificador));

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title={`Variantes e informe · ${codigoEstudio(detalle.id_estudio)}`}
        description={`${detalle.patologias.join(', ')} · ${detalle.estado}`} breadcrumbs={migas} volver={volver} />

      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <SectionHeader title="Datos del estudio" />
        <dl className="m-0 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <DatoLectura etiqueta="Paciente">{detalle.paciente}</DatoLectura>
          <DatoLectura etiqueta="Médico tratante">{detalle.medico_tratante ?? '—'}</DatoLectura>
          <DatoLectura etiqueta="Patologías incluidas">{detalle.patologias.join(', ')}</DatoLectura>
          <DatoLectura etiqueta="Genes del estudio"><span className="font-mono">{detalle.genes.map((g) => g.nombre).join(', ') || '—'}</span></DatoLectura>
          <DatoLectura etiqueta="Hallazgos secundarios">{detalle.solicita_hallazgos_secundarios ? 'Solicitados' : 'No solicitados'}</DatoLectura>
          <DatoLectura etiqueta="Datos crudos">
            <span className="flex flex-wrap items-center gap-2">
              Recibidos el {formatearFecha(detalle.fecha_recepcion_datos_crudos)}
              {detalle.tiene_datos_crudos && (
                <Button size="sm" onClick={() => void resultadosService.descargarDatosCrudos(id).catch((e) => setError(mensaje(e, 'No se pudo descargar.')))}>
                  <Download aria-hidden="true" /> Descargar
                </Button>
              )}
            </span>
          </DatoLectura>
        </dl>
        <p className="m-0 mt-3 text-sm text-muted-foreground">
          El procesamiento bioinformático se hace fuera del sistema; acá se registran las variantes encontradas.
        </p>
      </Card>

      {enAnalisis && (
        <Card>
          <SectionHeader title="Variantes informadas por gen"
            tag={pagina?.simulado ? <Tag variant="pend">Datos simulados</Tag> : undefined} />
          <div className="mb-3 w-full sm:w-64">
            <Select label="Gen" value={gen} onValueChange={setGen}
              options={detalle.genes.map((g) => ({ value: g.nombre, label: g.nombre }))} />
          </div>
          {cargandoVariantes ? (
            <Skeleton etiqueta="Consultando variantes" />
          ) : (
            <Table<VarianteDisponible>
              columns={[
                { key: 'identificador', header: 'Variante' },
                { key: 'proteina', header: 'Proteína', render: (v) => v.proteina ?? '—' },
                { key: 'clasificacion', header: 'Clasificación informada', render: (v) => v.clasificacion ?? <Tag variant="pend">Sin clasificación</Tag> },
                {
                  key: 'accion', header: 'Acción', render: (v) => registradas.has(v.identificador) ? <Tag variant="muted">Registrada</Tag>
                    : !v.clasificacion ? (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <span tabIndex={0} className="text-sm text-muted-foreground underline decoration-dotted">No registrable</span>
                        </TooltipTrigger>
                        <TooltipContent>Solo se registran variantes con clasificación informada.</TooltipContent>
                      </Tooltip>
                    ) : (
                      <Button size="sm" variant="primary" isLoading={registrando === v.identificador}
                        disabled={registrando !== null} onClick={() => void registrar(v)}>
                        Registrar
                      </Button>
                    ),
                },
              ]}
              data={pagina?.variantes ?? []}
              keyExtractor={(v) => v.identificador}
              emptyMessage="No hay variantes informadas para este gen."
            />
          )}
          {pagina && (pagina.total ?? 0) > TAMANIO && (
            <div style={{ display: 'flex', gap: '8px', marginTop: '8px', alignItems: 'center', fontSize: 'var(--text-sm)' }}>
              <Button size="sm" type="button" disabled={pagina.desplazamiento === 0}
                onClick={() => void buscarVariantes(Math.max(0, pagina.desplazamiento - TAMANIO))}>Anterior</Button>
              <span>{pagina.desplazamiento + 1}–{pagina.desplazamiento + pagina.variantes.length} de {pagina.total}</span>
              <Button size="sm" type="button" disabled={pagina.desplazamiento + TAMANIO >= (pagina.total ?? 0)}
                onClick={() => void buscarVariantes(pagina.desplazamiento + TAMANIO)}>Siguiente</Button>
            </div>
          )}
        </Card>
      )}

      <Card>
        <SectionHeader title="Variantes registradas" />
        <Table<VarianteRegistrada>
          columns={[
            { key: 'gen', header: 'Gen' },
            { key: 'identificador', header: 'Variante' },
            { key: 'clasificacion', header: 'Clasificación informada' },
          ]}
          data={detalle.variantes}
          keyExtractor={(v) => String(v.id_variante)}
          emptyMessage="Sin variantes registradas. Podés emitir el informe igual."
        />
      </Card>

      {enAnalisis && (
        <Card>
          <SectionHeader title="Generar informe" />
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-full sm:w-64">
              <Select label="Resultado" required value={resultado} placeholder="Elegí el resultado"
                onValueChange={(v) => setResultado(v as ResultadoEstudio | '')}
                options={RESULTADOS_ESTUDIO.map((valor) => ({ value: valor, label: valor }))}
                helperText="El sistema no infiere el diagnóstico: lo consignás vos." />
            </div>
            <Button variant="primary" isLoading={emitiendo} disabled={!resultado} onClick={() => void emitir()}>
              Emitir informe y avisar
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
}
