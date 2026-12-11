// «Estudios de mis pacientes» (D-15): inicio del Médico tratante. Filtros que se aplican solos (con espera de 300 ms al
// escribir), paginación y filas que abren el detalle. Sin el botón «Filtrar» que no hacía nada (Nielsen N8).
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FilePlus2, Search } from 'lucide-react';
import { Alert, Button, Card, Input, PageHeader, Paginador, Select, Skeleton, StatePill, Table } from '@/components/ui';
import { useEstudios } from '@/hooks/useEstudios';
import { useDebounce } from '@/hooks/useDebounce';
import { OPCIONES_ESTADO_ESTUDIO } from '@/lib/estados';
import { codigoEstudio } from '@/lib/formato';
import { LARGO } from '@/lib/validaciones';
import type { EstudioListOut } from '@/types';

import { TAMANIO_PAGINA } from '@/lib/paginacion';

export function MisEstudios() {
  const navigate = useNavigate();
  const [filtroEstado, setFiltroEstado] = useState('');
  const [filtroPatologia, setFiltroPatologia] = useState('');
  const [pagina, setPagina] = useState(1);
  const patologia = useDebounce(filtroPatologia.trim());
  const { listarEstudios, loading, error } = useEstudios();
  const [estudios, setEstudios] = useState<EstudioListOut[]>([]);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    listarEstudios({ estado: filtroEstado || undefined, patologia: patologia || undefined, pagina, por_pagina: TAMANIO_PAGINA })
      .then((resultado) => {
        if (resultado) {
          setEstudios(resultado.items);
          setTotal(resultado.count);
        }
      })
      .catch(() => undefined);
  }, [listarEstudios, filtroEstado, patologia, pagina]);

  const hayFiltros = Boolean(filtroEstado || patologia);
  const nuevoEstudio = (
    <Button variant="primary" onClick={() => navigate('/medico/estudios/alta')}>
      <FilePlus2 aria-hidden="true" /> Alta de estudio
    </Button>
  );

  return (
    <div>
      <PageHeader
        title="Estudios de mis pacientes"
        description="Estado de cada estudio que solicitaste, con su informe cuando está disponible. Elegí una fila para ver el detalle."
        actions={nuevoEstudio}
      />

      {error && <Alert variant="danger">{error}</Alert>}

      <Card className="p-0">
        <div className="flex flex-wrap items-end gap-3 p-4">
          <div className="min-w-56 flex-1">
            <Input
              label="Patología"
              placeholder="Buscar por patología"
              value={filtroPatologia}
              maxLength={LARGO.busqueda}
              onChange={(e) => { setFiltroPatologia(e.target.value); setPagina(1); }}
              type="search"
            />
          </div>
          <div className="w-full sm:w-72">
            <Select
              label="Estado"
              value={filtroEstado}
              options={OPCIONES_ESTADO_ESTUDIO}
              onValueChange={(v) => { setFiltroEstado(v); setPagina(1); }}
            />
          </div>
          {hayFiltros && (
            <Button variant="ghost" onClick={() => { setFiltroEstado(''); setFiltroPatologia(''); setPagina(1); }}>
              Limpiar filtros
            </Button>
          )}
        </div>
        {loading && estudios.length === 0 ? (
          <div className="px-4 pb-4"><Skeleton etiqueta="Cargando estudios" lineas={5} /></div>
        ) : (
          <Table<EstudioListOut>
            columns={[
              { key: 'id', header: 'Estudio', render: (e) => <span className="font-mono">{codigoEstudio(e.id)}</span> },
              { key: 'paciente', header: 'Paciente', render: (e) => e.paciente },
              { key: 'patologias', header: 'Patologías', render: (e) => e.patologias || '—' },
              {
                key: 'estado',
                header: 'Estado',
                render: (e) => <StatePill variant={e.estado === 'Informado' ? 'success' : 'default'}>{e.estado}</StatePill>,
              },
            ]}
            data={estudios}
            keyExtractor={(item) => String(item.id)}
            onRowClick={(e) => navigate(`/medico/estudios/${e.id}`)}
            emptyMessage={hayFiltros ? 'Ningún estudio coincide con los filtros' : 'Todavía no solicitaste estudios'}
            emptyAction={hayFiltros ? undefined : nuevoEstudio}
          />
        )}
        <Paginador pagina={pagina} total={total} tamanio={TAMANIO_PAGINA} cargando={loading} unidad="estudios" onCambiar={setPagina} />
      </Card>
      <p className="mt-3 flex items-center gap-1.5 text-xs text-muted-foreground">
        <Search className="size-3.5" aria-hidden="true" /> Los filtros se aplican mientras escribís.
      </p>
    </div>
  );
}
