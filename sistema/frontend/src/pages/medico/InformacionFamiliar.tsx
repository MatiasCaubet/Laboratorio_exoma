// Información familiar y Familiograma de un Paciente (fase 06, features 7 y 8; ESC-65 y ESC-66).
// Solo el Médico tratante, para Pacientes que dio de alta o con Estudios propios (D-32), incluidos propios sin Estudio.
// Al guardar se desactualiza el Familiograma y se pide uno nuevo (D-11, P-20 a).
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Alert, Button, Card, SectionHeader, Skeleton } from '@/components/ui';
import { EditorInformacionFamiliar } from '@/components/familia/EditorInformacionFamiliar';
import { familiarAPayload, familiarDesdeApi, type FamiliarEditable } from '@/components/familia/familiares';
import { VistaFamiliograma } from '@/components/familia/VistaFamiliograma';
import { ApiError } from '@/services/api';
import { pacientesService } from '@/services/pacientes';
import type { GeneracionFamiliograma, InformacionFamiliar as Informacion } from '@/types';

const firma = (lista: FamiliarEditable[]) => JSON.stringify(lista.map(familiarAPayload));

export function InformacionFamiliar() {
  const { id } = useParams<{ id: string }>();
  const idPaciente = Number(id);
  const [info, setInfo] = useState<Informacion | null>(null);
  const [familiares, setFamiliares] = useState<FamiliarEditable[]>([]);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [regenerando, setRegenerando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [generacion, setGeneracion] = useState<GeneracionFamiliograma | null>(null);

  const aplicar = useCallback((datos: Informacion) => {
    setInfo(datos);
    setFamiliares(datos.familiares.map(familiarDesdeApi));
    setGeneracion(datos.generacion);
  }, []);

  useEffect(() => {
    let activo = true;
    pacientesService.informacionFamiliar(idPaciente)
      .then((datos) => activo && aplicar(datos))
      .catch((e) => activo && setError(e instanceof ApiError ? e.detail : 'No se pudo cargar la información familiar.'))
      .finally(() => activo && setCargando(false));
    return () => {
      activo = false;
    };
  }, [idPaciente, aplicar]);

  const sinGuardar = useMemo(
    () => info !== null && firma(familiares) !== firma(info.familiares.map(familiarDesdeApi)),
    [familiares, info],
  );

  const guardar = async () => {
    setError(null);
    setGuardando(true);
    try {
      aplicar(await pacientesService.guardarInformacionFamiliar(idPaciente, familiares.map(familiarAPayload)));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : 'No se pudo guardar la información familiar.');
    } finally {
      setGuardando(false);
    }
  };

  const regenerar = async () => {
    setError(null);
    setRegenerando(true);
    try {
      aplicar(await pacientesService.regenerarFamiliograma(idPaciente));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : 'No se pudo generar el familiograma.');
    } finally {
      setRegenerando(false);
    }
  };

  const familiograma = info?.familiograma ?? null;
  const puedeRegenerar = !sinGuardar && (info?.familiares.length ?? 0) > 0 && !familiograma?.actual;

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Información familiar</h1>
        <p className="page-subtitle">
          Paciente ID {idPaciente}. La información familiar es el origen del familiograma: al guardarla, el familiograma
          anterior queda desactualizado y se pide uno nuevo al módulo.
        </p>
      </div>

      {error && <Alert variant="danger">{error}</Alert>}

      {cargando ? (
        <Skeleton etiqueta="Cargando" />
      ) : info ? (
        <>
          <Card>
            <SectionHeader title="Información familiar" />
            <EditorInformacionFamiliar familiares={familiares} onChange={setFamiliares} disabled={guardando} />
            {sinGuardar && (
              <Alert variant="info">
                Hay cambios sin guardar. Al guardarlos, el familiograma actual deja de presentarse como actual.
              </Alert>
            )}
            <div style={{ display: 'flex', gap: '12px', marginTop: 'var(--space-lg)' }}>
              <Button variant="primary" type="button" onClick={guardar} isLoading={guardando} disabled={!sinGuardar}>
                Guardar información familiar
              </Button>
              <Button type="button" variant="ghost" disabled={!sinGuardar || guardando}
                onClick={() => setFamiliares(info.familiares.map(familiarDesdeApi))}>
                Descartar cambios
              </Button>
            </div>
          </Card>

          <Card>
            <SectionHeader title="Familiograma" />
            <VistaFamiliograma
              src={familiograma ? pacientesService.familiogramaUrl(idPaciente, familiograma.id_familiograma) : null}
              actual={Boolean(familiograma?.actual) && !sinGuardar}
              fechaGeneracion={familiograma?.fecha_generacion}
              advertencias={familiograma?.advertencias ?? []}
              simulado={familiograma?.simulado}
              mensaje={generacion && generacion.estado === 'no_generado' ? generacion.mensaje : null}
              onRegenerar={puedeRegenerar ? regenerar : undefined}
              regenerando={regenerando}
            />
          </Card>
        </>
      ) : null}

      <Link to="/medico/estudios">
        <Button variant="secondary" type="button">Volver a Estudios de mis pacientes</Button>
      </Link>
    </div>
  );
}
