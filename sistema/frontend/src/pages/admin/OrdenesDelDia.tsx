// Órdenes del día del próximo día hábil (Administrativo). El sistema las arma con los centros que tienen muestras
// listas para retirar, en el orden que devuelve el servicio de recorridos (D-51); un centro sin coordenadas no entra
// y se avisa acá para cargarlas en Centros. Acá se revisan y, si hace falta, se ajustan antes de que queden
// fijas (desde las 00:00 de su día). Todo cambio pide un motivo y queda registrado. Sin cambios, la orden queda como
// se armó. Mientras el transportista tenga una orden sin cerrar no se le arma otra: acá se puede cerrar o cancelar,
// salvo que tenga muestras en transporte. (Nielsen N1, N3, N5, N9; Mandel 1 y 3.)
import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ArrowDown, ArrowUp, CircleX, History, Plus, RefreshCw, Route, Save, Trash2, Undo2 } from 'lucide-react';
import {
  Alert, Button, Card, EmptyState, Modal, PageHeader, SectionHeader, Select, Skeleton, Tag, Textarea, useConfirmar,
} from '@/components/ui';
import { MapaRecorrido } from '@/components/logistica/MapaRecorrido';
import { fechaHora, fechaLarga } from '@/lib/formato';
import { avisarExito, avisarInfo } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { logisticaService } from '@/services/logistica';
import type { CentroDisponible, OrdenAbierta, OrdenesRevision, ParadaOrden, ProvinciaOrden } from '@/types';

const LARGO_MINIMO_MOTIVO = 10;

type Borrador = CentroDisponible[];

const mensajeDe = (e: unknown, alternativa: string) =>
  e instanceof ApiError ? e.detail : e instanceof Error ? e.message : alternativa;

function aParadas(borrador: Borrador): ParadaOrden[] {
  return borrador.map((c, i) => ({
    id_recorre: i + 1, posicion: i + 1, id_centro: c.id_centro, centro: c.centro, lat: c.lat, lon: c.lon,
    muestras_para_retirar: Array.from({ length: c.muestras_para_retirar }, (_, n) => n), recogidas: 0,
  }));
}

// Cerrar (ya iniciada) o cancelar (futura) la orden sin cerrar de un transportista, con motivo registrado.
function CierreDeOrden({ abierta, provincia, onCerrada }: {
  abierta: OrdenAbierta;
  provincia: string;
  onCerrada: (datos: OrdenesRevision) => void;
}) {
  const [dialogo, setDialogo] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [errorMotivo, setErrorMotivo] = useState<string | undefined>();
  const [errorCierre, setErrorCierre] = useState<string | null>(null);
  const [cerrando, setCerrando] = useState(false);
  const accion = abierta.iniciada ? 'Cerrar' : 'Cancelar';
  const conMuestras = abierta.muestras_en_transporte > 0;

  const abrir = () => {
    setMotivo('');
    setErrorMotivo(undefined);
    setErrorCierre(null);
    setDialogo(true);
  };

  const confirmarCierre = async (ev: FormEvent) => {
    ev.preventDefault();
    if (motivo.trim().length < LARGO_MINIMO_MOTIVO) {
      setErrorMotivo(`Explicá el motivo (al menos ${LARGO_MINIMO_MOTIVO} caracteres).`);
      return;
    }
    setCerrando(true);
    setErrorCierre(null);
    try {
      const datos = await logisticaService.cerrarOrden(abierta.id_orden, { motivo: motivo.trim() });
      avisarExito(`Orden de ${provincia} ${abierta.iniciada ? 'cerrada' : 'cancelada'}.`, 'El motivo quedó registrado.');
      setDialogo(false);
      onCerrada(datos);
    } catch (e) {
      setErrorCierre(mensajeDe(e, 'No se pudo cerrar la orden.'));
    } finally {
      setCerrando(false);
    }
  };

  return (
    <div className="flex flex-col gap-1">
      <Button className="self-start" variant="ghost" onClick={abrir} disabled={conMuestras}>
        <CircleX aria-hidden="true" /> {accion} orden
      </Button>
      {conMuestras && (
        <span className="text-xs text-muted-foreground">
          Tiene muestras en transporte: se puede cerrar cuando el transportista registre la llegada.
        </span>
      )}
      <Modal isOpen={dialogo} onClose={() => !cerrando && setDialogo(false)}
        title={`¿${accion} la orden de ${provincia} del ${fechaLarga(abierta.fecha)}?`}
        description="El transportista deja de verla y no se puede reabrir ni armar otra para esa misma fecha. El motivo, tu usuario y la fecha quedan registrados.">
        <form onSubmit={confirmarCierre} className="flex flex-col gap-4" noValidate>
          {errorCierre && <Alert variant="danger" role="alert">{errorCierre}</Alert>}
          <Textarea label="Motivo" required rows={3} maxLength={500} value={motivo} autoFocus
            placeholder="Por ejemplo: el transportista no pudo salir"
            onChange={(e) => { setMotivo(e.target.value); setErrorMotivo(undefined); }} error={errorMotivo}
            disabled={cerrando} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setDialogo(false)} disabled={cerrando}>Volver</Button>
            <Button variant="primary" type="submit" isLoading={cerrando}>{accion} orden</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

function TarjetaProvincia({ item, editable, laboratorio, onGuardada }: {
  item: ProvinciaOrden;
  editable: boolean;
  laboratorio: { lat: number; lon: number };
  onGuardada: (datos: OrdenesRevision) => void;
}) {
  const orden = item.orden;
  const original = useMemo<Borrador>(
    () => (orden?.paradas ?? []).map(({ id_centro, centro, lat, lon, muestras_para_retirar }) =>
      ({ id_centro, centro, lat, lon, muestras_para_retirar })),
    [orden],
  );
  // La tarjeta se vuelve a montar (key) cuando cambia la orden guardada, así el borrador parte de ella.
  const [borrador, setBorrador] = useState<Borrador>(original);
  const [agregar, setAgregar] = useState('');
  const [dialogo, setDialogo] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [errorMotivo, setErrorMotivo] = useState<string | undefined>();
  const [errorGuardar, setErrorGuardar] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [reoptimizando, setReoptimizando] = useState(false);
  const [verCambios, setVerCambios] = useState(false);
  const confirmar = useConfirmar();

  const paradasMapa = useMemo(() => aParadas(borrador), [borrador]);

  const modificado = borrador.map((c) => c.id_centro).join(',') !== original.map((c) => c.id_centro).join(',');
  // Un centro sin coordenadas no se puede agregar: el transportista no lo vería en su recorrido.
  const sinCoordenadas = item.centros_disponibles.filter((c) => c.lat === null || c.lon === null);
  const conMuestrasSinCoordenadas = sinCoordenadas.filter((c) => c.muestras_para_retirar > 0);
  const paraAgregar = item.centros_disponibles.filter((c) => c.lat !== null && c.lon !== null
    && !borrador.some((b) => b.id_centro === c.id_centro));

  const mover = (indice: number, delta: number) => setBorrador((b) => {
    const copia = [...b];
    [copia[indice], copia[indice + delta]] = [copia[indice + delta], copia[indice]];
    return copia;
  });
  const quitar = (indice: number) => setBorrador((b) => b.filter((_, i) => i !== indice));
  const sumar = () => {
    const centro = item.centros_disponibles.find((c) => String(c.id_centro) === agregar);
    if (centro) setBorrador((b) => [...b, centro]);
    setAgregar('');
  };

  const guardar = async (ev: FormEvent) => {
    ev.preventDefault();
    if (!orden) return;
    if (motivo.trim().length < LARGO_MINIMO_MOTIVO) {
      setErrorMotivo(`Explicá el motivo (al menos ${LARGO_MINIMO_MOTIVO} caracteres).`);
      return;
    }
    setGuardando(true);
    setErrorGuardar(null);
    try {
      const datos = await logisticaService.editarOrden(orden.id_orden, {
        centros: borrador.map((c) => c.id_centro), motivo: motivo.trim(),
      });
      avisarExito(`Orden de ${item.provincia} actualizada.`, 'El cambio y su motivo quedaron registrados.');
      setDialogo(false);
      setMotivo('');
      onGuardada(datos);
    } catch (e) {
      setErrorGuardar(mensajeDe(e, 'No se pudo guardar el cambio.'));
    } finally {
      setGuardando(false);
    }
  };

  const reoptimizar = async () => {
    if (!orden) return;
    const ok = await confirmar({
      titulo: `¿Reoptimizar la orden de ${item.provincia}?`,
      descripcion: 'Se consultará al servicio de recorridos para reordenar los centros actuales según la ruta óptima (salida y llegada al laboratorio). El cambio quedará registrado con motivo "Reoptimización automática".',
      confirmar: 'Reoptimizar',
    });
    if (!ok) return;
    setReoptimizando(true);
    setErrorGuardar(null);
    try {
      const datos = await logisticaService.reoptimizarOrden(orden.id_orden);
      const provinciaActualizada = datos.provincias.find((p) => p.id_provincia === item.id_provincia);
      const ordenActualizada = provinciaActualizada?.orden;
      const cambiosAnteriores = orden?.cambios.length ?? 0;
      const cambiosNuevos = ordenActualizada?.cambios.length ?? 0;

      if (cambiosNuevos > cambiosAnteriores) {
        avisarExito(`Orden de ${item.provincia} reoptimizada.`, 'El nuevo orden quedó registrado.');
      } else {
        avisarInfo('La orden ya estaba optimizada.', 'El servicio de recorridos devolvió el mismo orden.');
      }
      onGuardada(datos);
    } catch (e) {
      setErrorGuardar(mensajeDe(e, 'No se pudo reoptimizar.'));
    } finally {
      setReoptimizando(false);
    }
  };

  const puedeEditar = editable && orden?.editable;
  const abierta = item.orden_abierta;
  // Sin cerrar de otra fecha: bloquea el armado y no aparece en la lista de abajo.
  const deOtroDia = abierta && abierta.id_orden !== orden?.id_orden ? abierta : null;

  return (
    <Card className="flex flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex flex-col gap-1">
          <h2 className="m-0 text-base font-semibold">{item.provincia}</h2>
          <span className="text-sm text-muted-foreground">Transportista: {item.transportista}</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {orden && (orden.cerrado_en ? <Tag variant="muted">Cerrada</Tag>
            : orden.editable ? <Tag variant="pend">Editable hasta el día anterior</Tag> : <Tag variant="muted">Fija</Tag>)}
          {orden?.ajustada && <Tag variant="api">Ajustada por el laboratorio</Tag>}
        </div>
      </div>

      {conMuestrasSinCoordenadas.length > 0 && (
        <Alert variant="warn" role="status">
          {conMuestrasSinCoordenadas.length === 1 ? 'Este centro tiene' : 'Estos centros tienen'} muestras para
          retirar pero no {conMuestrasSinCoordenadas.length === 1 ? 'tiene' : 'tienen'} la ubicación en el mapa, así
          que no entran en la orden ni los ve el transportista: {conMuestrasSinCoordenadas.map((c) => c.centro).join(', ')}.{' '}
          <Link to="/admin/centros" className="font-medium underline">Cargar la ubicación en Centros</Link>
        </Alert>
      )}

      {deOtroDia && (
        <Alert variant="warn" role="status">
          <div className="flex flex-col gap-2">
            <span>
              El transportista tiene una orden sin cerrar del {fechaLarga(deOtroDia.fecha)}
              {' '}({deOtroDia.centros.join(' → ')}). Mientras siga así no se le arma otra.
            </span>
            <CierreDeOrden abierta={deOtroDia} provincia={item.provincia} onCerrada={onGuardada} />
          </div>
        </Alert>
      )}

      {!orden ? (
        <EmptyState titulo="Sin orden para este día">
          {deOtroDia
            ? 'No se arma mientras la orden anterior siga sin cerrar.'
            : editable
            ? 'Todavía no hay una orden: cuando haya muestras listas para retirar en la provincia, «Armar órdenes» la arma.'
            : 'No había muestras listas para retirar en la provincia. Las que se avisen después entran en la orden siguiente.'}
        </EmptyState>
      ) : (
        <>
          <MapaRecorrido paradas={paradasMapa} optimizacionSimulada={orden.optimizacion_simulada}
            ordenPorCercania={orden.orden_por_cercania} ajustada={orden.ajustada || modificado}
            laboratorio={laboratorio} />

          <ol className="m-0 flex list-none flex-col gap-2 p-0" aria-label={`Paradas de ${item.provincia}`}>
            {borrador.map((c, i) => (
              <li key={c.id_centro} className="flex flex-wrap items-center gap-3 rounded-md border p-3">
                <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                  {i + 1}
                </span>
                <span className="flex min-w-0 flex-1 flex-col">
                  <span className="font-medium">{c.centro}</span>
                  <span className="text-xs text-muted-foreground">
                    {c.muestras_para_retirar === 1 ? '1 muestra lista para retirar' : `${c.muestras_para_retirar} muestras listas para retirar`}
                  </span>
                </span>
                {puedeEditar && (
                  <span className="flex gap-1">
                    <Button size="sm" variant="ghost" onClick={() => mover(i, -1)} disabled={i === 0}
                      aria-label={`Subir ${c.centro}`}><ArrowUp aria-hidden="true" /></Button>
                    <Button size="sm" variant="ghost" onClick={() => mover(i, 1)} disabled={i === borrador.length - 1}
                      aria-label={`Bajar ${c.centro}`}><ArrowDown aria-hidden="true" /></Button>
                    <Button size="sm" variant="ghost" onClick={() => quitar(i)} disabled={borrador.length === 1}
                      aria-label={`Quitar ${c.centro}`}><Trash2 aria-hidden="true" /></Button>
                  </span>
                )}
              </li>
            ))}
          </ol>

          {puedeEditar && (
            <div className="flex flex-col gap-3">
              {paraAgregar.length > 0 && (
                <div className="flex flex-wrap items-end gap-2">
                  <div className="min-w-64 flex-1">
                    <Select label="Agregar un centro de la provincia" value={agregar} placeholder="Elegí el centro"
                      options={paraAgregar.map((c) => ({
                        value: String(c.id_centro),
                        label: `${c.centro} · ${c.muestras_para_retirar === 0 ? 'sin muestras por ahora' : `${c.muestras_para_retirar} para retirar`}`,
                      }))}
                      onValueChange={setAgregar} />
                  </div>
                  <Button onClick={sumar} disabled={!agregar}><Plus aria-hidden="true" /> Agregar</Button>
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                <Button variant="primary" disabled={!modificado} onClick={() => { setErrorMotivo(undefined); setErrorGuardar(null); setDialogo(true); }}>
                  <Save aria-hidden="true" /> Guardar cambios
                </Button>
                <Button variant="ghost" disabled={!modificado} onClick={() => setBorrador(original)}>
                  <Undo2 aria-hidden="true" /> Descartar
                </Button>
                <Button variant="secondary" disabled={guardando || reoptimizando || !orden} onClick={reoptimizar}
                  title="Reordenar según la API de optimización">
                  <RefreshCw aria-hidden="true" /> Reoptimizar
                </Button>
              </div>
            </div>
          )}

          {abierta && abierta.id_orden === orden.id_orden && (
            <CierreDeOrden abierta={abierta} provincia={item.provincia} onCerrada={onGuardada} />
          )}

          {orden.cambios.length > 0 && (
            <div className="flex flex-col gap-2">
              <Button size="sm" variant="ghost" className="self-start" onClick={() => setVerCambios((v) => !v)}
                aria-expanded={verCambios}>
                <History aria-hidden="true" /> {verCambios ? 'Ocultar' : 'Ver'} cambios registrados ({orden.cambios.length})
              </Button>
              {verCambios && (
                <ul className="m-0 flex list-none flex-col gap-2 p-0">
                  {orden.cambios.map((cambio, n) => (
                    <li key={n} className="rounded-md border p-3 text-sm">
                      <div className="font-medium">{fechaHora(cambio.fecha)} · {cambio.usuario}</div>
                      <div>Motivo: {cambio.motivo}</div>
                      <div className="text-muted-foreground">
                        {cambio.despues.length === 0 ? 'Orden cerrada con: ' : 'Antes: '}
                        {cambio.antes.map((p) => p.centro).join(' → ')}
                      </div>
                      {cambio.despues.length > 0 && (
                        <div className="text-muted-foreground">
                          Después: {cambio.despues.map((p) => p.centro).join(' → ')}
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </>
      )}

      <Modal isOpen={dialogo} onClose={() => !guardando && setDialogo(false)}
        title={`¿Guardar el cambio en la orden de ${item.provincia}?`}
        description="El cambio, su motivo, tu usuario y la fecha quedan registrados en el sistema. El transportista verá la orden ajustada el día del recorrido.">
        <form onSubmit={guardar} className="flex flex-col gap-4" noValidate>
          {errorGuardar && <Alert variant="danger" role="alert">{errorGuardar}</Alert>}
          <div className="text-sm">
            <div><span className="font-medium">Antes:</span> {original.map((c) => c.centro).join(' → ')}</div>
            <div><span className="font-medium">Después:</span> {borrador.map((c) => c.centro).join(' → ')}</div>
          </div>
          <Textarea label="Motivo del cambio" required rows={3} maxLength={500} value={motivo} autoFocus
            placeholder="Por ejemplo: el centro cierra temprano ese día"
            onChange={(e) => { setMotivo(e.target.value); setErrorMotivo(undefined); }} error={errorMotivo}
            disabled={guardando} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setDialogo(false)} disabled={guardando}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={guardando}>Guardar y registrar</Button>
          </div>
        </form>
      </Modal>
    </Card>
  );
}

export function OrdenesDelDia() {
  const [datos, setDatos] = useState<OrdenesRevision | null>(null);
  const [cargando, setCargando] = useState(true);
  const [armando, setArmando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const confirmar = useConfirmar();

  const cargar = useCallback(() => logisticaService.ordenesParaRevisar()
    .then(setDatos)
    .catch((e) => setError(mensajeDe(e, 'No se pudieron cargar las órdenes del día.')))
    .finally(() => setCargando(false)), []);

  useEffect(() => { void cargar(); }, [cargar]);

  const armar = async () => {
    if (!datos) return;
    const ok = await confirmar({
      titulo: `¿Armar las órdenes del ${fechaLarga(datos.fecha)}?`,
      descripcion: 'Se arma la orden de cada transportista con los centros que hoy tienen muestras listas para retirar, en el orden que calcula el servicio de recorridos saliendo del laboratorio y volviendo a él. Los centros sin ubicación en el mapa no entran. Las órdenes que ya existen no cambian, y a quien tenga una sin cerrar no se le arma otra.',
      confirmar: 'Armar órdenes',
    });
    if (!ok) return;
    setArmando(true);
    setError(null);
    try {
      const resultado = await logisticaService.armarOrdenes();
      const armadas = resultado.provincias.filter((p) => p.armada).length;
      const detalle = resultado.provincias.map((p) => `${p.provincia}: ${p.detalle}`).join(' · ');
      if (armadas > 0) avisarExito(armadas === 1 ? 'Se armó 1 orden.' : `Se armaron ${armadas} órdenes.`, detalle);
      else avisarInfo('No se armó ninguna orden.', detalle);
      await cargar();
    } catch (e) {
      setError(mensajeDe(e, 'No se pudieron armar las órdenes.'));
    } finally {
      setArmando(false);
    }
  };

  const faltan = datos?.provincias.some((p) => !p.orden && !p.orden_abierta) ?? false;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Órdenes del día"
        description={datos
          ? `Recorridos del ${fechaLarga(datos.fecha)}. Se pueden ajustar hasta el día anterior; desde las 00:00 de ese día quedan fijas y las ve el transportista.`
          : 'Recorridos del próximo día hábil.'}
        actions={datos?.editable && faltan && (
          <Button variant="primary" onClick={() => void armar()} isLoading={armando}>
            <Route aria-hidden="true" /> Armar órdenes
          </Button>
        )} />

      {error && <Alert variant="danger" role="alert">{error}</Alert>}

      {cargando ? <Card><Skeleton etiqueta="Cargando las órdenes del día" lineas={6} /></Card> : datos && (
        datos.provincias.length === 0 ? (
          <Card><EmptyState titulo="No hay transportistas dados de alta">
            Las órdenes se arman por provincia, para el transportista que la cubre.
          </EmptyState></Card>
        ) : (
          <>
            <SectionHeader title="Por provincia"
              subtitle="Si no hace falta ajustar nada, la orden queda tal como se armó." />
            {datos.provincias.map((item) => (
              <TarjetaProvincia key={`${item.id_provincia}-${item.orden?.id_orden ?? 0}-${item.orden?.cambios.length ?? 0}-${item.orden_abierta?.id_orden ?? 0}`} item={item} editable={datos.editable}
                laboratorio={{ lat: datos.laboratorio_lat, lon: datos.laboratorio_lon }} onGuardada={setDatos} />
            ))}
          </>
        )
      )}
    </div>
  );
}
