import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, SectionHeader, Table, Tag, Skeleton } from '@/components/ui';
import { TAMANIO_PAGINA, codigoEstudio, formatearFecha, resultadosService, type FiltrosInformados } from '@/services/resultados';
import type { EstudioInformado } from '@/types';

export function Informados() {
  const [filtros, setFiltros] = useState<FiltrosInformados>({});
  const [estudios, setEstudios] = useState<EstudioInformado[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [seleccionado, setSeleccionado] = useState<EstudioInformado | null>(null);

  const cargar = useCallback((aplicados: FiltrosInformados, numero = 1) =>
    resultadosService.informados(aplicados, numero)
      .then((respuesta) => {
        setEstudios(respuesta.items);
        setTotal(respuesta.count);
        setPagina(numero);
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar los estudios informados.'))
      .finally(() => setCargando(false)), []);

  const irA = (numero: number) => {
    setCargando(true);
    setError(null);
    void cargar(filtros, numero);
  };
  const filtrar = () => irA(1);
  const paginas = Math.max(1, Math.ceil(total / TAMANIO_PAGINA));

  useEffect(() => {
    void cargar({});
  }, [cargar]);

  const descargar = (id: number) =>
    void resultadosService.descargarInforme(id).catch((e) => setError(e instanceof Error ? e.message : 'No se pudo descargar.'));

  const campo = (clave: keyof FiltrosInformados, etiqueta: string, tipo = 'text') => (
    <div>
      <label className="lbl" htmlFor={`f-${clave}`}>{etiqueta}</label>
      <input id={`f-${clave}`} className="in" type={tipo} value={filtros[clave] ?? ''}
        onChange={(e) => setFiltros({ ...filtros, [clave]: e.target.value })} />
    </div>
  );

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Estudios informados</h1>
        <p className="page-subtitle">Estudios que tomaste y que ya tienen el informe individual publicado.</p>
      </div>

      <Card>
        <form className="grid-3" style={{ alignItems: 'end' }}
          onSubmit={(e) => { e.preventDefault(); filtrar(); }}>
          {campo('estudio', 'N.º de estudio', 'number')}
          {campo('patologia', 'Patología')}
          {campo('desde', 'Informado desde', 'date')}
          {campo('hasta', 'Informado hasta', 'date')}
          <Button variant="primary" type="submit">Filtrar</Button>
        </form>
      </Card>

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      <Card style={{ padding: 0, overflow: 'hidden' }}>
        {cargando ? (
          <Skeleton etiqueta="Cargando" />
        ) : (
          <Table<EstudioInformado>
            columns={[
              { key: 'estudio', header: 'Estudio', render: (e) => codigoEstudio(e.id_estudio) },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias.join(', ') },
              { key: 'genes', header: 'Genes', render: (e) => e.cantidad_genes },
              { key: 'variantes', header: 'Variantes', render: (e) => e.cantidad_variantes },
              { key: 'fecha', header: 'Informado', render: (e) => formatearFecha(e.fecha_publicacion) },
              {
                key: 'acciones', header: 'Acciones', render: (e) => (
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <Button size="sm" type="button" onClick={() => setSeleccionado(e)}>Ver detalle</Button>
                    <Button size="sm" type="button" onClick={() => descargar(e.id_estudio)}>Descargar PDF</Button>
                  </div>
                ),
              },
            ]}
            data={estudios}
            keyExtractor={(e) => String(e.id_estudio)}
            emptyMessage="No hay estudios informados con esos filtros."
          />
        )}
      </Card>

      {paginas > 1 && (
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: 'var(--text-sm)', marginBottom: '12px' }}>
          <Button size="sm" type="button" disabled={pagina <= 1} onClick={() => irA(pagina - 1)}>Anterior</Button>
          <span>Página {pagina} de {paginas} · {total} estudios</span>
          <Button size="sm" type="button" disabled={pagina >= paginas} onClick={() => irA(pagina + 1)}>Siguiente</Button>
        </div>
      )}

      {seleccionado && (
        <Card>
          <SectionHeader title={`Detalle · ${codigoEstudio(seleccionado.id_estudio)}`} />
          <p style={{ fontSize: 'var(--text-md)' }}><strong>Resultado consignado:</strong> {seleccionado.resultado ?? '—'}</p>
          <p style={{ fontSize: 'var(--text-md)' }}><strong>Variantes registradas:</strong> {seleccionado.cantidad_variantes}</p>
          <Button variant="primary" type="button" onClick={() => descargar(seleccionado.id_estudio)}>Descargar informe</Button>
        </Card>
      )}

      <div style={{ marginTop: '12px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
        <Tag variant="pend">P-05</Tag> Reanálisis sin nueva extracción: iniciador y costo pendientes.
        <Tag variant="pend">Zona 20</Tag> Corrección de un informe ya emitido.
      </div>
    </div>
  );
}
