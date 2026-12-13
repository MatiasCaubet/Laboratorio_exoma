import { useState } from 'react';
import { Alert, Button, Card, SectionHeader } from '@/components/ui';
import { cargarReclamo } from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';
import { useParams, useSearchParams, useNavigate } from 'react-router-dom';

const MAX_PDF_SIZE = 5 * 1024 * 1024; // 5 MB

export function ReclamoObraSocial() {
  const { id_solicitud } = useParams<{ id_solicitud: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const idSolicitud = Number(id_solicitud);
  const estudioId = Number(searchParams.get('estudio'));

  const datosValidos = Number.isInteger(idSolicitud) && idSolicitud > 0 &&
                       Number.isInteger(estudioId) && estudioId > 0;

  const [archivo, setArchivo] = useState<File | null>(null);
  const [errorArchivo, setErrorArchivo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(false);

  // Validación cliente del PDF
  const validarArchivo = (file: File): string | null => {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      return 'El archivo debe ser un PDF (.pdf).';
    }
    if (file.size > MAX_PDF_SIZE) {
      return `El PDF no puede superar 5 MB (actual: ${(file.size / 1024 / 1024).toFixed(2)} MB).`;
    }
    return null;
  };

  const handleArchivoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setArchivo(file);
    if (file) {
      const err = validarArchivo(file);
      setErrorArchivo(err);
    } else {
      setErrorArchivo(null);
    }
  };

  const handleEnviar = async () => {
    if (!archivo) {
      setErrorArchivo('Seleccioná un archivo PDF.');
      return;
    }
    const err = validarArchivo(archivo);
    if (err) {
      setErrorArchivo(err);
      return;
    }
    setCargando(true);
    setError(null);
    setErrorArchivo(null);
    try {
      await cargarReclamo(idSolicitud, archivo);
      // Éxito: navegar a solicitud-obra-social con el estudioId
      navigate(`/paciente/solicitud-obra-social?estudio=${estudioId}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : 'No se pudo cargar el reclamo.');
    } finally {
      setCargando(false);
    }
  };

  if (!datosValidos) {
    return (
      <div className="page-enter">
        <div className="page-header">
          <h1 className="page-title">Cargar reclamo · Obra social</h1>
        </div>
        <Alert variant="danger" role="alert">
          Faltan datos. Accedé desde <strong>Solicitud de obra social</strong> con una solicitud rechazada.
        </Alert>
      </div>
    );
  }

  return (
    <div className="page-enter">
      <div className="page-header">
        <h1 className="page-title">Cargar reclamo · Obra social</h1>
        <p className="page-subtitle">
          Solicitud #{String(idSolicitud).padStart(4, '0')} · Subí el PDF del reclamo (máx. 5 MB).
        </p>
      </div>

      {error && (
        <Alert variant="danger" role="alert" style={{ marginBottom: '16px', display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
          <span>{error}</span>
          <Button variant="ghost" size="sm" onClick={() => setError(null)}>Cerrar</Button>
        </Alert>
      )}

      <Card>
        <SectionHeader title="PDF del reclamo" />

        <p style={{ margin: '0 0 16px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
          Mientras el reclamo esté en curso no se puede pagar. El administrativo lo presentará ante la obra social.
          Si cambiás de idea, podés desistir desde la pantalla anterior; el PDF se conserva en el sistema.
        </p>

        <label className="lbl" style={{ display: 'block' }}>
          Archivo PDF
          <input
            type="file"
            accept="application/pdf"
            className="in"
            onChange={handleArchivoChange}
            disabled={cargando}
            aria-invalid={!!errorArchivo}
          />
          {errorArchivo && <span className="field-error">{errorArchivo}</span>}
          <span className="field-hint">Máximo 5 MB · Solo .pdf</span>
        </label>

        <Button
          variant="primary"
          type="button"
          disabled={!archivo || cargando}
          isLoading={cargando}
          onClick={handleEnviar}
          style={{ width: '100%', marginTop: '16px' }}
        >
          {cargando ? 'Enviando…' : 'Cargar PDF de reclamo'}
        </Button>
      </Card>

      <div style={{ marginTop: '24px' }}>
        <Button variant="ghost" type="button" onClick={() => navigate(`/paciente/solicitud-obra-social?estudio=${estudioId}`)}>
          ← Volver a la solicitud
        </Button>
      </div>
    </div>
  );
}