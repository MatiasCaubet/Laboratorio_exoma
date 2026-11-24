import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Alert, Button, Card, Label, SectionHeader, Table, Tag, Skeleton } from '@/components/ui';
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
      await cargarDetalle();
    } catch (e) {
      setError(mensaje(e, 'No se pudo registrar la variante.'));
    } finally {
      setRegistrando(null);
    }
  };

  const emitir = async () => {
    if (!resultado) return;
    if (!window.confirm('Se generará el PDF, el estudio pasará a Informado y se avisará al médico y al paciente. ¿Continuar?')) {
      return;
    }
    setEmitiendo(true);
    setError(null);
    try {
      await resultadosService.emitirInforme(id, resultado);
      navigate('/bioinformatico/informados');
    } catch (e) {
      setError(mensaje(e, 'No se pudo emitir el informe.'));
    } finally {
      setEmitiendo(false);
    }
  };

  if (!Number.isFinite(id)) return <Alert variant="danger">Estudio inválido.</Alert>;
  if (cargando) return <Card><Skeleton etiqueta="Cargando estudio" /></Card>;
  if (!detalle) return <Alert variant="danger" role="alert">{error ?? 'Estudio no disponible.'}</Alert>;

  const enAnalisis = detalle.estado === ESTADO_EN_ANALISIS;
  const registradas = new Set(detalle.variantes.map((v) => v.identificador));

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Registro de variantes e informe · {codigoEstudio(detalle.id_estudio)}</h1>
        <p className="page-subtitle">{detalle.patologias.join(', ')} · {detalle.estado}</p>
      </div>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <Card>
        <SectionHeader title="Datos del estudio" />
        <div className="grid-3" style={{ fontSize: 'var(--text-md)' }}>
          <div><Label>Paciente</Label> {detalle.paciente}</div>
          <div><Label>Médico tratante</Label> {detalle.medico_tratante ?? '—'}</div>
          <div><Label>Patologías incluidas</Label> {detalle.patologias.join(', ')}</div>
          <div><Label>Genes del estudio</Label> {detalle.genes.map((g) => g.nombre).join(', ') || '—'}</div>
          <div><Label>Hallazgos secundarios solicitados</Label> {detalle.solicita_hallazgos_secundarios ? 'Sí' : 'No'}</div>
          <div>
            <Label>Datos crudos</Label> {formatearFecha(detalle.fecha_recepcion_datos_crudos)} · ACTG{' '}
            {detalle.tiene_datos_crudos && (
              <Button size="sm" type="button" onClick={() => void resultadosService.descargarDatosCrudos(id).catch((e) => setError(mensaje(e, 'No se pudo descargar.')))}>
                Descargar datos crudos
              </Button>
            )}
          </div>
        </div>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '12px' }}>
          El procesamiento bioinformático se hace fuera del sistema; acá se registran las variantes encontradas.
        </p>
      </Card>

      {enAnalisis && (
        <Card>
          <SectionHeader title="Variantes informadas por la API bioinformática"
            tag={pagina?.simulado ? <Tag variant="pend">Datos simulados</Tag> : <Tag variant="api">Apigen</Tag>} />
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-end', marginBottom: '12px', flexWrap: 'wrap' }}>
            <div>
              <label className="lbl" htmlFor="gen">Gen</label>
              <select id="gen" className="in" value={gen} onChange={(e) => setGen(e.target.value)}>
                {detalle.genes.map((g) => <option key={g.nombre} value={g.nombre}>{g.nombre}</option>)}
              </select>
            </div>
          </div>
          {cargandoVariantes ? (
            <p aria-live="polite">Consultando variantes…</p>
          ) : (
            <Table<VarianteDisponible>
              columns={[
                { key: 'identificador', header: 'Variante' },
                { key: 'proteina', header: 'Proteína', render: (v) => v.proteina ?? '—' },
                { key: 'clasificacion', header: 'Clasificación informada', render: (v) => v.clasificacion ?? <Tag variant="pend">Sin clasificación · P-35</Tag> },
                {
                  key: 'accion', header: 'Acción', render: (v) => registradas.has(v.identificador) ? 'Registrada' : (
                    <Button size="sm" variant="primary" type="button" isLoading={registrando === v.identificador}
                      disabled={registrando !== null || !v.clasificacion} onClick={() => void registrar(v)}>
                      Registrar
                    </Button>
                  ),
                },
              ]}
              data={pagina?.variantes ?? []}
              keyExtractor={(v) => v.identificador}
              emptyMessage="La API no informa variantes para este gen."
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
            { key: 'clasificacion', header: 'Clasificación informada por la API' },
          ]}
          data={detalle.variantes}
          keyExtractor={(v) => String(v.id_variante)}
          emptyMessage="Sin variantes registradas. El informe puede emitirse igual (ESC-27)."
        />
      </Card>

      {enAnalisis && (
        <Card>
          <SectionHeader title="Generar informe" />
          <label className="lbl" htmlFor="resultado">Resultado consignado</label>
          <select id="resultado" className="in" value={resultado}
            onChange={(e) => setResultado(e.target.value as ResultadoEstudio | '')}>
            <option value="">Seleccioná el resultado</option>
            {RESULTADOS_ESTUDIO.map((valor) => <option key={valor} value={valor}>{valor}</option>)}
          </select>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            El sistema no infiere diagnóstico: el resultado lo consigna el bioinformático.
          </p>
          <Button variant="primary" type="button" isLoading={emitiendo} disabled={!resultado}
            onClick={() => void emitir()}>
            Emitir informe y avisar
          </Button>
        </Card>
      )}

      <div style={{ marginTop: '12px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
        <Tag variant="pend">P-31</Tag> Hallazgos secundarios encontrados.
        <Tag variant="pend">P-35</Tag> Clasificación no informada por la API.
        <Tag variant="pend">Zona 20</Tag> Firma y corrección del informe.
      </div>
    </div>
  );
}
