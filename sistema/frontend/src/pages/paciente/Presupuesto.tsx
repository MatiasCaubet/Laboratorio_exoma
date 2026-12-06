import { useState, useEffect, useCallback, useRef } from 'react';
import { createPortal } from 'react-dom';
import QRCode from 'qrcode';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { Card, SectionHeader, Tag, Alert, Label, Table, Skeleton, Button } from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { extraccionesService } from '@/services/extracciones';
import { obtenerSolicitudEstudio } from '@/services/gestionEconomica';
import { ApiError } from '@/services/api';
import type { Presupuesto, Autorizacion, CuponAsignadoOut, Pago, EstudioTurno, PagoPayload, ComprobanteARCAOut, SolicitudOutPaciente, EstadoSolicitud } from '@/types';
import styles from './Presupuesto.module.css';

interface EstudioInfo {
  id_estudio: number;
  paciente_nombre: string;
  medico_nombre: string;
}

export function Presupuesto() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const estudioQuery = Number(searchParams.get('estudio'));
  const mpStatus = searchParams.get('mp_status');

  const {
    obtenerPresupuesto,
    listarAutorizaciones,
    obtenerCuponPaciente,
    registrarPago,
    obtenerPagos,
    crearPreferenciaMP,
    error,
    clearError,
  } = useGestionEconomica();

  const [estudios, setEstudios] = useState<EstudioTurno[]>([]);
  const [estudio, setEstudio] = useState<EstudioInfo>({ id_estudio: estudioQuery || 1, paciente_nombre: 'Paciente', medico_nombre: 'Dr. Ejemplo' });
  const [filtroEstudios, setFiltroEstudios] = useState<'todos' | 'pendientes'>('pendientes');
  const [presupuesto, setPresupuesto] = useState<Presupuesto | null>(null);
  const [cargandoPresupuesto, setCargandoPresupuesto] = useState(false);
  const [autorizacion, setAutorizacion] = useState<Autorizacion | null>(null);
  const [cuponAsignado, setCuponAsignado] = useState<CuponAsignadoOut | null>(null);
  const [aplicarCupon, setAplicarCupon] = useState(false);
  const [solicitudesPorEstudio, setSolicitudesPorEstudio] = useState<Record<number, SolicitudOutPaciente | null>>({});
  const [erroresSolicitudPorEstudio, setErroresSolicitudPorEstudio] = useState<Record<number, string | null>>({});
  const [pagosPrevios] = useState<number>(0);
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [pagosUnificados, setPagosUnificados] = useState<Pago[]>([]);
  const [mostrarTodosPagos, setMostrarTodosPagos] = useState(true);
  const [filtroHistorial, setFiltroHistorial] = useState('');
  const [, setLoading] = useState(false);
  const [confirmandoPago, setConfirmandoPago] = useState(() => mpStatus === 'success' || mpStatus === 'approved');
  const [comprobanteSeleccionado, setComprobanteSeleccionado] = useState<{pago: Pago} | null>(null);
  const [pagoConfirmado, setPagoConfirmado] = useState<{id_pago: number; importe_neto: number} | null>(null);
  const [qr, setQr] = useState<{ pago: Pago; url: string | null } | null>(null);
  /* ---------- Feature 6: modal de pago con tarjeta simulada ---------- */
  const [mostrarModalTarjeta, setMostrarModalTarjeta] = useState(false);
  const [tarjetaNumero, setTarjetaNumero] = useState('');
  const [tarjetaTitular, setTarjetaTitular] = useState('');
  const [tarjetaVencimiento, setTarjetaVencimiento] = useState('');
  const [tarjetaCVV, setTarjetaCVV] = useState('');
  const confirmadoRef = useRef(false);
  // Resultado de verificar el pago de Mercado Pago al volver del checkout: se informa recién después de verificarlo.
  const [resultadoMP, setResultadoMP] = useState<{ ok: boolean; mensaje: string } | null>(null);
  const [erroresTarjeta, setErroresTarjeta] = useState<Record<string, string | undefined>>({});
  const [cuotasSeleccionadas, setCuotasSeleccionadas] = useState<1 | 3 | 6 | 12>(1);
  const [procesandoTarjeta, setProcesandoTarjeta] = useState(false);

  const cargarDatos = useCallback(async () => {
    const estudioId = estudio.id_estudio;
    setCargandoPresupuesto(true);
    setPresupuesto(null); // Resetear al iniciar carga de nuevo estudio (evita datos obsoletos en 404)
    try {
      // Cargar cada dato de forma independiente: un fallo en uno no bloquea los demás
      const pres = await obtenerPresupuesto(estudioId).catch(() => null);
      if (pres) setPresupuesto(pres);

      const auths = await listarAutorizaciones(estudioId).catch(() => null);
      if (auths && auths.length > 0) {
        const ultima = auths[0];
        setAutorizacion(ultima);
      }

      const cupon = await obtenerCuponPaciente().catch(() => null);
      if (cupon) setCuponAsignado(cupon);

      const pagosData = await obtenerPagos(estudioId).catch(() => null);
      if (pagosData) setPagos(pagosData);
    } catch (err) {
      console.error('Error cargando datos:', err);
    } finally {
      setCargandoPresupuesto(false);
    }
  }, [obtenerPresupuesto, listarAutorizaciones, obtenerCuponPaciente, obtenerPagos, estudio.id_estudio]);

  const cargarEstudios = useCallback(async () => {
    // Misma carga inicial de misEstudios: se usa también tras un pago exitoso para que
    // la lista de estudios refleje el nuevo estado sin recargar la página.
    try {
      const data = await extraccionesService.misEstudios();
      setEstudios(data);
    } catch {
      // Sin estudios o error de red: la lista queda vacía.
    }
  }, []);

  useEffect(() => {
    if (estudioQuery) {
      // El estudio elegido vive en la URL (?estudio=); este efecto la sincroniza con el estado local.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setEstudio(prev => ({ ...prev, id_estudio: estudioQuery }));
    } else if (!estudioQuery && estudios.length > 0) {
      // Seleccionar por defecto: primero estudio con pago registrado (tiene presupuesto), o Por pagar, o el más reciente
      const estudiosConPago = pagosUnificados.map(p => p.id_estudio);
      const estudioPresupuesto = estudios.find(e => estudiosConPago.includes(e.id_estudio));
      const estudioPorPagar = estudios.find(e => e.estado === 'Por pagar' || e.estado === 'Pendiente de autorización');
      const elegido = estudioPresupuesto || estudioPorPagar || estudios[0];
      setEstudio(prev => ({ ...prev, id_estudio: elegido.id_estudio }));
      setSearchParams({ estudio: String(elegido.id_estudio) }, { replace: true });
    }
  }, [estudioQuery, estudios.length, estudios, pagosUnificados, setSearchParams]);

  useEffect(() => {
    // Cargar estudios del paciente logueado una sola vez
    if (estudios.length === 0) {
      cargarEstudios();
    }
  }, [estudios.length, cargarEstudios]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    cargarDatos();
  }, [cargarDatos, estudio.id_estudio]);

  // Cargar solicitud de obra social del estudio actual (servicio directo, no hook)
  useEffect(() => {
    const idEstudio = estudio.id_estudio;
    let vigente = true;
    obtenerSolicitudEstudio(idEstudio)
      .then((data) => {
        if (vigente) setSolicitudesPorEstudio(prev => ({ ...prev, [idEstudio]: data as SolicitudOutPaciente }));
      })
      .catch((e) => {
        if (!vigente) return;
        if (e instanceof ApiError && e.status === 404) {
          if (vigente) setSolicitudesPorEstudio(prev => ({ ...prev, [idEstudio]: null }));
        } else {
          if (vigente) setErroresSolicitudPorEstudio(prev => ({ ...prev, [idEstudio]: e instanceof ApiError ? e.detail : 'No se pudo consultar la solicitud.' }));
        }
      });
    return () => { vigente = false; };
  }, [estudio.id_estudio]);

  useEffect(() => {
    // Al volver del checkout de Mercado Pago se verifica el pago en el backend (que consulta la API de MP) y se
    // informa el resultado real. Reintenta solo mientras MP no pueda responder; los rechazos se informan enseguida.
    if (!(mpStatus === 'success' || mpStatus === 'approved') || confirmadoRef.current) return undefined;
    confirmadoRef.current = true;
    let cancelado = false;
    const MENSAJES: Record<string, string> = {
      no_aprobado: 'Mercado Pago todavía no aprobó el pago. Si lo completaste, recargá la página en unos minutos.',
      estudio_ya_pagado: 'Este estudio ya tenía un pago registrado. Comunicate con el laboratorio por el cobro de Mercado Pago.',
      monto_no_coincide: 'No pudimos asociar el cobro de Mercado Pago a este estudio. Comunicate con el laboratorio.',
      pago_de_otro_estudio: 'No pudimos asociar el cobro de Mercado Pago a este estudio. Comunicate con el laboratorio.',
      preferencia_no_encontrada: 'No pudimos asociar el cobro de Mercado Pago a este estudio. Comunicate con el laboratorio.',
      estado_no_permite_pago: 'El estudio no está en un estado que permita pagar. Comunicate con el laboratorio.',
    };
    const sinVerificar = 'No se pudo verificar el pago con Mercado Pago. Recargá la página en unos minutos.';
    const cuerpo = JSON.stringify({
      payment_id: searchParams.get('payment_id'),
      collection_id: searchParams.get('collection_id'),
      status: mpStatus,
      external_reference: searchParams.get('external_reference') || String(estudio.id_estudio),
      id_estudio: estudio.id_estudio,
    });

    const verificar = async () => {
      setConfirmandoPago(true);
      let resultado: { ok: boolean; mensaje: string } = { ok: false, mensaje: sinVerificar };
      for (let intento = 0; intento < 5 && !cancelado; intento += 1) {
        try {
          const res = await fetch('/api/gestion-economica/pagos/mercadopago/confirmar-retorno', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRFToken': (document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ''),
            },
            credentials: 'include',
            body: cuerpo,
          });
          const datos = await res.json().catch(() => ({}));
          if (res.ok && datos.ok) {
            clearError();
            resultado = { ok: true, mensaje: 'Pago confirmado. Ya podés reservar el turno de extracción.' };
            break;
          }
          const detalle = typeof datos.detail === 'string' ? datos.detail : '';
          if (!res.ok || MENSAJES[detalle]) {
            resultado = { ok: false, mensaje: MENSAJES[detalle] || detalle || sinVerificar };
            break;
          }
        } catch {
          // Sin red: se reintenta.
        }
        await new Promise((r) => setTimeout(r, 2000));
      }
      if (cancelado) return;
      setResultadoMP(resultado);
      setConfirmandoPago(false);
      // Limpiar los parámetros de Mercado Pago para no volver a procesarlos al recargar.
      setSearchParams({ estudio: String(estudio.id_estudio) }, { replace: true });
      await cargarDatos();
      await cargarEstudios();
    };
    void verificar();
    return () => { cancelado = true; };
    // Se ejecuta una sola vez por retorno (confirmadoRef).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mpStatus]);

  useEffect(() => {
    if (mostrarTodosPagos) {
      fetch('/api/gestion-economica/pagos/mis-pagos', { credentials: 'include' })
        .then(r => r.json())
        .then((data: Pago[]) => setPagosUnificados(data || []))
        .catch(() => setPagosUnificados([]));
    }
  }, [mostrarTodosPagos, estudio.id_estudio]);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && comprobanteSeleccionado) {
        setComprobanteSeleccionado(null);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [comprobanteSeleccionado]);

  /* ---------- Helpers del comprobante ARCA (Factura C oficial) ---------- */
  const CUIT_EMISOR = '20-12345678-9';
  const DOMICILIO_EMISOR = '62 Nro. 555, La Plata, Buenos Aires';
  const CONDICION_IVA_EMISOR = 'Responsable Monotributo';
  const INGRESOS_BRUTOS = 'IIBB 00000000000';
  const PERIODO_DESDE = '01/01/2026';
  const PERIODO_HASTA = '31/12/2026';

  function formatearARS(valor: number | string | null | undefined): string {
    const v = valor == null ? 0 : Number(valor);
    return v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function formatearUSD(valor: number | string | null | undefined): string {
    const v = valor == null ? 0 : Number(valor);
    return v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function formatearFechaAR(fecha: string | Date | null | undefined): string {
    if (!fecha) return '';
    try { return new Date(fecha).toLocaleDateString('es-AR'); } catch { return ''; }
  }

  function formatearVencimiento(iso: string): string {
    try {
      return new Date(iso).toLocaleString('es-AR', {
        weekday: 'long',
        day: 'numeric',
        month: 'long',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
        timeZone: 'America/Argentina/Buenos_Aires',
      });
    } catch {
      return '';
    }
  }

  /* ---------- Feature 6: validación de tarjeta solo en cliente ---------- */

  function luhnCheck(numero: string): boolean {
    let suma = 0;
    let alternate = false;
    for (let i = numero.length - 1; i >= 0; i--) {
      let n = parseInt(numero[i], 10);
      if (alternate) {
        n *= 2;
        if (n > 9) n -= 9;
      }
      suma += n;
      alternate = !alternate;
    }
    return suma % 10 === 0;
  }

  function validarNumeroTarjeta(numero: string): string | null {
    const digitos = numero.replace(/\s/g, '');
    if (!/^\d{13,19}$/.test(digitos)) return 'Número de tarjeta inválido (13 a 19 dígitos).';
    if (!luhnCheck(digitos)) return 'Número de tarjeta inválido (falla Luhn).';
    return null;
  }

  function validarTitular(titular: string): string | null {
    if (!titular.trim()) return 'El titular es obligatorio.';
    if (!/^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]+$/.test(titular.trim())) return 'El titular solo puede contener letras.';
    return null;
  }

  function validarVencimiento(vencimiento: string): string | null {
    if (!/^(0[1-9]|1[0-2])\/\d{2}$/.test(vencimiento)) return 'Formato de vencimiento inválido (MM/AA).';
    const [mes, anio] = vencimiento.split('/').map(Number);
    const ahora = new Date();
    const añoActual = ahora.getFullYear() % 100;
    const mesActual = ahora.getMonth() + 1;
    if (anio < añoActual || (anio === añoActual && mes < mesActual)) return 'La tarjeta está vencida.';
    return null;
  }

  function validarCVV(cvv: string): string | null {
    if (!/^\d{3,4}$/.test(cvv)) return 'CVV inválido (3 o 4 dígitos).';
    return null;
  }

  function validarTarjeta(): boolean {
    const errores: Record<string, string> = {};
    const eNumero = validarNumeroTarjeta(tarjetaNumero);
    if (eNumero) errores.numero = eNumero;
    const eTitular = validarTitular(tarjetaTitular);
    if (eTitular) errores.titular = eTitular;
    const eVencimiento = validarVencimiento(tarjetaVencimiento);
    if (eVencimiento) errores.vencimiento = eVencimiento;
    const eCVV = validarCVV(tarjetaCVV);
    if (eCVV) errores.cvv = eCVV;
    setErroresTarjeta(errores);
    return Object.keys(errores).length === 0;
  }

  function autocompletarTarjetaPrueba(): void {
    // Tarjeta de prueba simulada (no se envía al backend) — número válido según algoritmo de Luhn
    setTarjetaNumero('4242 4242 4242 4242');
    setTarjetaTitular('JUAN PEREZ');
    setTarjetaVencimiento('12/30');
    setTarjetaCVV('123');
    setErroresTarjeta({});
  }

  const importeTotal = Number(presupuesto?.saldo_a_pagar ?? presupuesto?.total_usd) || 0;

  const handlePagarTarjeta = async () => {
    if (!validarTarjeta()) return;
    if (bloqueaPago) return;
    clearError();
    setProcesandoTarjeta(true);
    try {
      const payload: PagoPayload = {
        id_estudio: estudio?.id_estudio ?? 0,
        origen: 'particular_tarjeta',
        cupon_codigo: aplicarCupon && cuponAsignado ? cuponAsignado.codigo : undefined,
        cuotas_totales: cuotasSeleccionadas,
      };
      const result = await registrarPago(payload);
      if (result) {
        clearError();
        // Recargar datos para mostrar el nuevo pago al instante (sin F5)
        await cargarDatos();
        // Refrescar pagos del paciente (historial unificado)
        try {
          const resp = await fetch('/api/gestion-economica/pagos/mis-pagos', { credentials: 'include' });
          if (resp.ok) {
            const data = await resp.json();
            setPagosUnificados(data || []);
          }
        } catch {
          // Sin red o sin pagos: la lista queda como estaba.
        }
        // Recargar la lista de estudios (misEstudios) tras pagar, igual que los pagos.
        await cargarEstudios();
        // Capturar id_pago para acceso directo a Factura C
        setPagoConfirmado({ id_pago: result.id_pago, importe_neto: Number(result.importe_neto ?? 0) });
        setMostrarModalTarjeta(false);
        // Resetear formulario de tarjeta
        setTarjetaNumero('');
        setTarjetaTitular('');
        setTarjetaVencimiento('');
        setTarjetaCVV('');
        setErroresTarjeta({});
        setCuotasSeleccionadas(1);
      }
    } catch (err) {
      console.error('Error al pagar con tarjeta:', err);
    } finally {
      setProcesandoTarjeta(false);
    }
  };

  // Generación de QR fiscal (RG 4892) vía librería qrcode, solo cuando se abre el modal
  useEffect(() => {
    if (!comprobanteSeleccionado) return;
    const pagoQr = comprobanteSeleccionado.pago;
    const comp = pagoQr.comprobante_arca;
    const fechaEmision = comprobanteSeleccionado.pago.fecha_creacion ? formatearFechaAR(comprobanteSeleccionado.pago.fecha_creacion) : '';
    const payload = armarPayloadQR(comp, fechaEmision);
    const urlArcaQr = `https://www.afip.gob.ar/fe/qr/?p=${btoa(unescape(encodeURIComponent(payload)))}`;
    QRCode.toDataURL(urlArcaQr, { width: 120, margin: 1 })
      .then((url) => setQr({ pago: pagoQr, url }))
      .catch(() => setQr({ pago: pagoQr, url: null }));
    // armarPayloadQR solo usa constantes y sus argumentos.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [comprobanteSeleccionado]);

  const isPagoRegistrado = pagos && pagos.some(p => Number(p.id_estudio) === Number(estudio.id_estudio));
  const solicitudActual = solicitudesPorEstudio[estudio.id_estudio];
  const solicitudBloqueante = solicitudActual?.estado === 'pendiente' || solicitudActual?.estado === 'en_reclamo';
  const bloqueaPago = isPagoRegistrado || presupuesto?.habilitacion_completa === true || presupuesto?.vencido === true || solicitudBloqueante;

  function armarPayloadQR(comp: ComprobanteARCAOut | undefined, fechaEmision: string): string {
    const cuitDigits = (comp?.emisor_cuit || CUIT_EMISOR).replace(/-/g, '');
    let tipoDocRec = 99;
    let nroDocRec = '0';
    if (comp?.receptor_doc_tipo === 'CUIT') {
      tipoDocRec = 80;
      nroDocRec = comp?.receptor_doc_nro || '0';
    } else if (comp?.receptor_doc_tipo === 'DNI') {
      tipoDocRec = 96;
      nroDocRec = comp?.receptor_doc_nro || '0';
    }
    const payload = {
      ver: 1,
      fecha: fechaEmision,
      cuit: cuitDigits,
      ptoVta: String(comp?.punto_venta || 1).padStart(4, '0'),
      tipoCmp: comp?.tipo_comprobante ?? 11,
      nroCmp: String(comp?.numero_comprobante || 0).padStart(8, '0'),
      importe: formatearARS(comp?.importe_ars ?? 0),
      moneda: 'PES',
      ctz: Number(comp?.cotizacion_usd ?? 1),
      tipoDocRec,
      nroDocRec,
      tipoCodAut: 'E',
      codAut: comp?.cae || '',
    };
    return JSON.stringify(payload);
  }

  function handleImprimirComprobante() {
    const idEstudio = comprobanteSeleccionado?.pago?.id_estudio ?? 0;
    const tituloOriginal = document.title;
    document.title = `Laboratorio Exoma - Factura C - Estudio #${String(idEstudio).padStart(4, '0')}`;
    window.print();
    window.addEventListener('afterprint', () => {
      document.title = tituloOriginal;
    }, { once: true });
  }

  const handlePagarMP = async () => {
    if (bloqueaPago) return;
    clearError();
    setLoading(true);
    try {
      const res = await crearPreferenciaMP({ id_estudio: estudio.id_estudio, cupon_codigo: aplicarCupon && cuponAsignado ? cuponAsignado.codigo : undefined, cuotas: 1 });
      if (res?.init_point) {
        window.location.href = res.init_point;
      }
    } catch (err) {
      console.error('Error crear preferencia MP:', err);
    } finally {
      setLoading(false);
    }
  };

  const tieneAutorizada = autorizacion?.resultado === 'Autorizada';
  const tieneRechazada = autorizacion?.resultado === 'Rechazada' && !tieneAutorizada;

  const getEstadoEconomico = (e: EstudioTurno) => {
    const tienePago = pagosUnificados.some(p => Number(p.id_estudio) === Number(e.id_estudio));
    const habilitada = e.habilitacion_economica || tienePago;
    if (habilitada) {
      return tienePago ? { label: 'Pagado', variant: 'default' as const } : { label: 'Autorizado OS', variant: 'default' as const };
    }
    return { label: 'Pendiente de pago', variant: 'pend' as const };
  };

  const handleChangeEstudio = (id: number) => {
    clearError();
    setResultadoMP(null);
    setEstudio(prev => ({ ...prev, id_estudio: id }));
    setSearchParams({ estudio: String(id) });
  };



  return (
    <>
      <style>{`
        @page { size: A4 portrait; margin: 12mm; }
        @media print {
          #root { display: none !important; }
          #comprobante-arca-print-sheet { display: block !important; width: 100% !important; position: static !important; margin: 0 !important; box-shadow: none !important; }
          #comprobante-arca-print-sheet .grid-header { display: grid !important; grid-template-columns: 1fr auto 1fr !important; gap: 16px !important; }
          #comprobante-arca-print-sheet .grid-pie { display: grid !important; grid-template-columns: 1fr auto !important; gap: 24px !important; }
          .no-print { display: none !important; }
        }
      `}</style>
      {pagoConfirmado && (
        <div className={styles.pagoConfirmadoBanner} role="status">
          <strong>Pago registrado exitosamente</strong>
          <br />
          Importe neto: USD {Number(pagoConfirmado.importe_neto).toFixed(2)}. El comprobante ARCA ya está disponible.
          <div className={styles.bannerAcciones}>
            <button
              className={styles.bannerBtnFactura}
              type="button"
              onClick={() => {
                // Abrir el modal del comprobante del pago recién emitido
                const pagoReciente = pagos.find(p => p.id_pago === pagoConfirmado.id_pago);
                if (pagoReciente) {
                  setComprobanteSeleccionado({ pago: pagoReciente });
                }
              }}
            >
              Ver Factura C (ARCA)
            </button>
            <button className={styles.bannerBtnCerrar} type="button" onClick={() => setPagoConfirmado(null)}>
              Cerrar
            </button>
          </div>
        </div>
      )}
      {/* Modal de pago con tarjeta simulada (Feature 6) */}
      {mostrarModalTarjeta && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.5)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
            padding: '24px',
          }}
          onClick={() => setMostrarModalTarjeta(false)}
        >
          <div
            style={{
              position: 'relative',
              background: 'var(--color-card-bg)',
              borderRadius: '12px',
              boxShadow: '0 24px 80px rgba(0, 0, 0, 0.25)',
              width: '100%',
              maxWidth: '480px',
              maxHeight: '90vh',
              overflowY: 'auto',
              padding: '24px',
              display: 'flex',
              flexDirection: 'column',
              gap: '20px',
            }}
            onClick={e => e.stopPropagation()}
          >
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                paddingBottom: '12px',
                borderBottom: '1px solid var(--color-border)',
                marginBottom: '16px',
              }}
            >
              <h2 style={{ fontSize: '1.0625rem', fontWeight: '700', color: 'var(--color-text)', margin: 0, letterSpacing: '-0.01em' }}>Pago con tarjeta simulada</h2>
              <button
                type="button"
                onClick={() => setMostrarModalTarjeta(false)}
                style={{
                  background: 'none',
                  border: 'none',
                  fontSize: '1.375rem',
                  lineHeight: '1',
                  cursor: 'pointer',
                  color: 'var(--color-text-muted)',
                  padding: '4px 8px',
                  borderRadius: '6px',
                }}
              >
                ×
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
              <label style={{ fontSize: 'var(--text-xs)', fontWeight: '600', color: 'var(--color-text)', marginBottom: '4px' }}>Número de tarjeta</label>
              <input
                type="text"
                placeholder="4532 0151 1234 5678"
                value={tarjetaNumero}
                onChange={e => {
                  setTarjetaNumero(e.target.value);
                  if (erroresTarjeta.numero) setErroresTarjeta(prev => ({ ...prev, numero: undefined }));
                }}
                maxLength={19}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: erroresTarjeta.numero ? '1px solid var(--color-error)' : '1px solid var(--color-border)',
                  borderRadius: '8px',
                  fontSize: 'var(--text-md)',
                  color: 'var(--color-text)',
                  background: 'var(--color-card-bg)',
                  boxSizing: 'border-box',
                }}
              />
              {erroresTarjeta.numero && <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-error)', marginTop: '4px' }}>{erroresTarjeta.numero}</span>}
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
              <label style={{ fontSize: 'var(--text-xs)', fontWeight: '600', color: 'var(--color-text)', marginBottom: '4px' }}>Titular</label>
              <input
                type="text"
                placeholder="JUAN PEREZ"
                value={tarjetaTitular}
                onChange={e => {
                  setTarjetaTitular(e.target.value);
                  if (erroresTarjeta.titular) setErroresTarjeta(prev => ({ ...prev, titular: undefined }));
                }}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: erroresTarjeta.titular ? '1px solid var(--color-error)' : '1px solid var(--color-border)',
                  borderRadius: '8px',
                  fontSize: 'var(--text-md)',
                  color: 'var(--color-text)',
                  background: 'var(--color-card-bg)',
                  boxSizing: 'border-box',
                }}
              />
              {erroresTarjeta.titular && <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-error)', marginTop: '4px' }}>{erroresTarjeta.titular}</span>}
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
                <label style={{ fontSize: 'var(--text-xs)', fontWeight: '600', color: 'var(--color-text)', marginBottom: '4px' }}>Vencimiento (MM/AA)</label>
                <input
                  type="text"
                  placeholder="12/30"
                  value={tarjetaVencimiento}
                  onChange={e => {
                    setTarjetaVencimiento(e.target.value);
                    if (erroresTarjeta.vencimiento) setErroresTarjeta(prev => ({ ...prev, vencimiento: undefined }));
                  }}
                  maxLength={5}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    border: erroresTarjeta.vencimiento ? '1px solid var(--color-error)' : '1px solid var(--color-border)',
                    borderRadius: '8px',
                    fontSize: 'var(--text-md)',
                    color: 'var(--color-text)',
                    background: 'var(--color-card-bg)',
                    boxSizing: 'border-box',
                  }}
                />
                {erroresTarjeta.vencimiento && <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-error)', marginTop: '4px' }}>{erroresTarjeta.vencimiento}</span>}
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
                <label style={{ fontSize: 'var(--text-xs)', fontWeight: '600', color: 'var(--color-text)', marginBottom: '4px' }}>CVV</label>
                <input
                  type="text"
                  placeholder="123"
                  value={tarjetaCVV}
                  onChange={e => {
                    setTarjetaCVV(e.target.value);
                    if (erroresTarjeta.cvv) setErroresTarjeta(prev => ({ ...prev, cvv: undefined }));
                  }}
                  maxLength={4}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    border: erroresTarjeta.cvv ? '1px solid var(--color-error)' : '1px solid var(--color-border)',
                    borderRadius: '8px',
                    fontSize: 'var(--text-md)',
                    color: 'var(--color-text)',
                    background: 'var(--color-card-bg)',
                    boxSizing: 'border-box',
                  }}
                />
                {erroresTarjeta.cvv && <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-error)', marginTop: '4px' }}>{erroresTarjeta.cvv}</span>}
              </div>
            </div>

            <button
              type="button"
              onClick={autocompletarTarjetaPrueba}
              style={{
                width: '100%',
                padding: '10px 14px',
                border: '1px solid var(--color-border)',
                borderRadius: '8px',
                background: 'var(--color-surface-raised)',
                color: 'var(--color-text)',
                fontSize: 'var(--text-sm)',
                fontWeight: '500',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '8px',
              }}
            >
              Autocompletar tarjeta de prueba
            </button>

            <div style={{ marginTop: '8px', padding: '16px', border: '1px solid var(--color-border)', borderRadius: '10px', background: 'var(--color-surface-raised)' }}>
              <div style={{ fontSize: 'var(--text-xs)', fontWeight: '600', color: 'var(--color-text)', marginBottom: '8px' }}>Cuotas</div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '8px', marginBottom: '16px' }}>
                {[1, 3, 6, 12].map(c => (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setCuotasSeleccionadas(c as 1 | 3 | 6 | 12)}
                    style={{
                      padding: '10px 6px',
                      border: cuotasSeleccionadas === c ? '1px solid var(--color-primary)' : '1px solid var(--color-border)',
                      borderRadius: '8px',
                      background: cuotasSeleccionadas === c ? 'var(--color-accent-soft)' : 'var(--color-card-bg)',
                      color: cuotasSeleccionadas === c ? 'var(--color-primary)' : 'var(--color-text)',
                      fontSize: 'var(--text-md)',
                      fontWeight: '600',
                      cursor: 'pointer',
                    }}
                  >
                    {c}
                  </button>
                ))}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-sm)', color: 'var(--color-text)', marginBottom: '6px' }}>
                <span>Importe total</span>
                <span>USD {importeTotal.toFixed(2)}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-sm)', color: 'var(--color-text)', marginBottom: '6px' }}>
                <span>Por cuota</span>
                <span>USD {(importeTotal / cuotasSeleccionadas).toFixed(2)}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-sm)', fontWeight: '700', color: 'var(--color-text)', borderTop: '1px solid var(--color-border)', paddingTop: '8px', marginTop: '6px' }}>
                <span>Total (ARS, ref. 1 USD = ARS 1000)</span>
                <span>ARS {(importeTotal * 1000).toFixed(2)}</span>
              </div>
            </div>

            <button
              type="button"
              onClick={handlePagarTarjeta}
              disabled={procesandoTarjeta || cargandoPresupuesto || !presupuesto}
              style={{
                width: '100%',
                padding: '12px',
                border: 'none',
                borderRadius: '8px',
                background: procesandoTarjeta || cargandoPresupuesto || !presupuesto ? 'var(--color-state-pill-bg)' : 'var(--color-primary)',
                color: '#fff',
                fontSize: 'var(--text-md)',
                fontWeight: '600',
                cursor: procesandoTarjeta || cargandoPresupuesto || !presupuesto ? 'not-allowed' : 'pointer',
                marginTop: '4px',
              }}
            >
              {procesandoTarjeta ? 'Procesando...' : 'Confirmar pago con tarjeta'}
            </button>
          </div>
        </div>
      )}
    <div>
      <div className="page-header">
        <h1 className="page-title">Presupuesto y habilitación económica</h1>
        <p className="page-subtitle">
          Estudio {estudio?.id_estudio} · Solicitado por Dr/a. {estudio?.medico_nombre}. El turno se habilita después del pago o de la autorización de la obra social.
        </p>
      </div>

      {/* Un error de una acción se muestra arriba sin reemplazar la pantalla: se puede reintentar o cambiar de estudio. */}
      {error && (
        <Alert variant="danger" style={{ marginBottom: '16px', display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
          <span>{error}</span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={clearError}>Cerrar</button>
        </Alert>
      )}

      {/* Selector de estudios del paciente */}
      {estudios.length > 0 && (
        <div style={{ marginBottom: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '12px' }}>
            <label style={{ fontWeight: 600, fontSize: 'var(--text-md)', color: 'var(--color-text)' }}>Seleccionar estudio:</label>
            <select
              value={String(estudio.id_estudio)}
              onChange={e => handleChangeEstudio(Number(e.target.value))}
              style={{
                padding: '8px 12px',
                borderRadius: '6px',
                border: '1px solid var(--color-border)',
                background: 'var(--color-card-bg)',
                fontSize: 'var(--text-md)',
                minWidth: '260px',
              }}
            >
              {estudios
                .filter(e => {
                  if (filtroEstudios === 'pendientes') {
                    const estado = getEstadoEconomico(e);
                    return estado.label === 'Pendiente de pago';
                  }
                  return true;
                })
                .map(e => {
                  const estado = getEstadoEconomico(e);
                  return (
                    <option key={e.id_estudio} value={e.id_estudio}>
                      #{String(e.id_estudio).padStart(4, '0')} · {e.patologias?.join(', ') || 'Estudio'}
                      {estado.label === 'Autorizado OS' ? '' : ` · ${estado.label}`}
                    </option>
                  );
                })}
            </select>
            <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              {estudios.filter(e => {
                if (filtroEstudios === 'pendientes') {
                  const estado = getEstadoEconomico(e);
                  return estado.label === 'Pendiente de pago';
                }
                return true;
              }).length} de {estudios.length} estudios
            </span>
          </div>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '12px', flexWrap: 'wrap' }}>
            <button
              type="button"
              onClick={() => setFiltroEstudios('pendientes')}
              style={{
                padding: '6px 12px',
                borderRadius: '6px',
                border: '1px solid var(--color-border)',
                background: filtroEstudios === 'pendientes' ? 'var(--color-primary)' : 'transparent',
                color: filtroEstudios === 'pendientes' ? 'white' : 'inherit',
                cursor: 'pointer',
                fontSize: 'var(--text-sm)'
              }}
            >
              Pendientes de pago
            </button>
            <button
              type="button"
              onClick={() => setFiltroEstudios('todos')}
              style={{
                padding: '6px 12px',
                borderRadius: '6px',
                border: '1px solid var(--color-border)',
                background: filtroEstudios === 'todos' ? 'var(--color-primary)' : 'transparent',
                color: filtroEstudios === 'todos' ? 'white' : 'inherit',
                cursor: 'pointer',
                fontSize: 'var(--text-sm)'
              }}
            >
              Todos
            </button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '12px' }}>
            {estudios
              .filter(e => {
                if (filtroEstudios === 'pendientes') {
                  const estado = getEstadoEconomico(e);
                  return estado.label === 'Pendiente de pago';
                }
                return true;
              })
              .map(e => {
                const estado = getEstadoEconomico(e);
                const pagoEstudio = pagosUnificados.find(p => Number(p.id_estudio) === Number(e.id_estudio));
                const nombreEstudio = e.patologias?.join(', ') || 'Estudio';
                const importe = pagoEstudio ? `USD ${pagoEstudio.importe}` : '—';
                const activo = e.id_estudio === estudio.id_estudio;
                return (
                  <div
                    key={e.id_estudio}
                    onClick={() => handleChangeEstudio(e.id_estudio)}
                    style={{
                      border: activo ? '2px solid var(--color-primary)' : '1px solid var(--color-border)',
                      borderRadius: '8px',
                      padding: '12px',
                      background: 'var(--color-card-bg)',
                      cursor: 'pointer',
                      boxShadow: activo ? '0 0 0 2px rgba(0,123,255,0.2)' : 'none'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                      <div style={{ fontWeight: 600, fontSize: 'var(--text-md)' }}>
                        #{String(e.id_estudio).padStart(4, '0')} · {nombreEstudio}
                      </div>
                      <Tag variant={estado.variant}>{estado.label}</Tag>
                    </div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)', lineHeight: 1.4 }}>
                      <div>Estado: {estado.label}</div>
                      <div>Médico: {estudio.medico_nombre}</div>
                      <div>Importe: {importe}</div>
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {confirmandoPago && (mpStatus === 'success' || mpStatus === 'approved') && (
        <Alert variant="info" style={{ marginBottom: '16px' }}>Verificando el pago con Mercado Pago…</Alert>
      )}
      {resultadoMP && (
        <Alert variant={resultadoMP.ok ? 'success' : 'danger'} style={{ marginBottom: '16px' }}>
          {resultadoMP.mensaje}
        </Alert>
      )}
      {mpStatus === 'failure' && (
        <Alert variant="danger" style={{ marginBottom: '16px' }}>
          <strong>Pago fallido</strong>
          <br />
          No se pudo completar el pago con Mercado Pago. Podés intentar nuevamente.
        </Alert>
      )}

      {presupuesto?.habilitacion_completa === true && (
        <Alert variant="info" style={{ marginBottom: '16px' }}>
          <strong>Habilitación económica completa</strong>
          <br />
          {isPagoRegistrado
            ? 'El estudio ya cuenta con un pago registrado. No se pueden registrar nuevos pagos. Consultá el historial de pagos a continuación.'
            : 'Tu obra social autorizó el estudio y no necesitás pagar.'}
        </Alert>
      )}

      {presupuesto?.vencido === true && (
        <Alert variant="danger" style={{ marginBottom: '16px' }}>
          <strong>El plazo para pagar venció</strong>
          <br />
          {presupuesto?.vence_en != null ? `Venció el ${formatearVencimiento(presupuesto.vence_en)}. ` : ''}
          Si el estudio se pierde por vencimiento no hay devolución.
        </Alert>
      )}
      {presupuesto?.vencido !== true && typeof presupuesto?.vence_en === 'string' && !bloqueaPago && (
        <Alert variant="info" style={{ marginBottom: '16px' }}>
          Tenés tiempo para pagar hasta el {formatearVencimiento(presupuesto.vence_en)}.
        </Alert>
      )}

      {pagosPrevios > 0 && (
        <Alert variant="warn">
          <strong>Estudio nuevamente Por pagar: más de cinco inasistencias</strong>
          <br />
          Existe un pago anterior conservado. Esta es una nueva instancia de pago. El pago anterior no se devuelve ni borra.
        </Alert>
      )}

      <Card>
        <SectionHeader title="Presupuesto" />
        {cargandoPresupuesto ? (
          <Skeleton etiqueta="Cargando presupuesto" />
        ) : presupuesto ? (
          <>
            <div className="row"><span>Estudio base (hasta 5 genes)</span><span>USD {presupuesto.estudio_base_usd}</span></div>
            <div className="row"><span>Genes adicionales: {presupuesto.cantidad_genes_adicionales} × USD {presupuesto.genes_adicionales_usd}</span><span>USD {presupuesto.cantidad_genes_adicionales * presupuesto.genes_adicionales_usd}</span></div>
            <div className="row"><span>Hallazgos secundarios</span><span>{presupuesto.hallazgos_secundarios_registrados ? 'Registrados' : 'No solicitados'}</span></div>
            <div className="row" style={{ fontWeight: 600, borderBottom: 'none' }}><span>Total</span><span>USD {presupuesto.total_usd}</span></div>
            {presupuesto.porcentaje_cobertura != null && (
              <div className="row"><span>Cobertura de tu obra social</span><span>{Number(presupuesto.porcentaje_cobertura)}%</span></div>
            )}
            {presupuesto.saldo_a_pagar != null && (
              <div className="row"><span>Saldo a pagar</span><span>USD {formatearUSD(presupuesto.saldo_a_pagar)}</span></div>
            )}
          </>
        ) : (
          <div style={{ padding: '20px', textAlign: 'center', color: 'var(--color-text-muted)' }}>
            Aún no se ha emitido un presupuesto para este estudio. Solicitá al administrativo que lo genere.
          </div>
        )}
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        <Card>
          <SectionHeader title="Opción A · Pago particular" />
          <p style={{ margin: '0 0 12px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Pago en una única operación.</p>
          <div className="form-group">
            <Label>Cupón asignado por su médico (opcional)</Label>
            {cuponAsignado ? (
              <label className="checkbox-label">
                <input type="checkbox" checked={aplicarCupon} onChange={e => setAplicarCupon(e.target.checked)} disabled={bloqueaPago} />
                Cupón {cuponAsignado.codigo} · {cuponAsignado.porcentaje}% · asignado el {new Date(cuponAsignado.fecha_asignacion).toLocaleDateString('es-AR')} · Vence {new Date(cuponAsignado.fecha_vencimiento).toLocaleDateString('es-AR')}
              </label>
            ) : (
              <div style={{ padding: '12px', background: 'var(--color-surface-raised)', borderRadius: '6px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                No tenés cupones de descuento activos para este estudio.
              </div>
            )}
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Aplicarla a este pago es una operación distinta de la asignación.</p>
          </div>

          {aplicarCupon && cuponAsignado && (() => {
            const subtotal = Number(presupuesto?.saldo_a_pagar ?? presupuesto?.total_usd) || 0;
            const porcentajeDescuento = Number(cuponAsignado.porcentaje);
            const montoDescuento = subtotal * (porcentajeDescuento / 100);
            const montoFinal = subtotal - montoDescuento;
            return (
              <div style={{ marginTop: '12px', padding: '12px', background: 'var(--color-surface-raised)', borderRadius: '6px' }}>
                <div className="row" style={{ marginBottom: '4px' }}>
                  <span>Subtotal</span>
                  <span>USD {subtotal.toFixed(2)}</span>
                </div>
                <div className="row" style={{ marginBottom: '4px', color: 'var(--color-primary)' }}>
                  <span>Descuento cupón ({porcentajeDescuento.toFixed(2)}%)</span>
                  <span>- USD {montoDescuento.toFixed(2)}</span>
                </div>
                <div className="row" style={{ borderBottom: 'none', fontWeight: 700, fontSize: 'var(--text-lg)', marginTop: '4px' }}>
                  <span>A pagar</span>
                  <span>USD {montoFinal.toFixed(2)}</span>
                </div>
              </div>
            );
          })()}
          <button
            type="button"
            onClick={() => setMostrarModalTarjeta(true)}
            disabled={cargandoPresupuesto || confirmandoPago || !presupuesto || bloqueaPago}
            className="btn btn-primary"
            style={{ width: '100%', marginTop: '12px' }}
          >
            {procesandoTarjeta ? 'Procesando pago con tarjeta...' : 'Pagar con tarjeta'}
          </button>
          <button
            type="button"
            onClick={handlePagarMP}
            disabled={cargandoPresupuesto || confirmandoPago || !presupuesto || bloqueaPago}
            className="btn"
            style={{ width: '100%', marginTop: '8px' }}
          >
            {confirmandoPago ? 'Confirmando acreditación con Mercado Pago...' : 'Pagar con Mercado Pago'}
          </button>
        </Card>

        {/* Nueva tarjeta: Solicitud de obra social (flujo nuevo) + fallback a autorización vieja */}
        <Card>
          <SectionHeader title="Opción B · Obra social" />

          {(() => {
            const idEstudio = estudio.id_estudio;
            const solicitud = solicitudesPorEstudio[idEstudio]; // undefined = cargando, null = 404 sin solicitud
            const errorSolicitud = erroresSolicitudPorEstudio[idEstudio] ?? null;

            if (errorSolicitud) {
              return (
                <Alert variant="danger" role="alert" style={{ marginBottom: '12px' }}>
                  {errorSolicitud}
                </Alert>
              );
            }

            if (solicitud === undefined) {
              // ===== CARGANDO =====
              return <Skeleton etiqueta="Consultando solicitud" />;
            }

            if (solicitud) {
              // ===== FLUJO NUEVO: hay solicitud (cualquier estado) =====
              return (
                <>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '12px' }}>
                    <div className="row"><span>N° de afiliado</span><span>{solicitud.numero_afiliado}</span></div>
                    <div className="row"><span>ID solicitud externa</span><span className="mono">{solicitud.id_solicitud_externa || '—'}</span></div>
                    <div className="row"><span>Fecha creación</span><span>{new Date(solicitud.fecha_creacion).toLocaleDateString('es-AR')}</span></div>
                    {solicitud.motivo_rechazo && (
                      <div className="row" style={{ color: 'var(--color-error)' }}><span>Motivo de rechazo</span><span>{solicitud.motivo_rechazo}</span></div>
                    )}
                    {solicitud.reclamo_cargado && (
                      <div className="row"><span>Reclamo</span><span>Cargado {solicitud.demanda_presentada_en ? ('· presentado el ' + new Date(solicitud.demanda_presentada_en).toLocaleDateString('es-AR')) : '· pendiente de presentación'}</span></div>
                    )}
                  </div>

                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '8px' }}>
                    {(() => {
                      const estado: EstadoSolicitud = solicitud.estado;
                      const esFinal = estado === 'autorizada' || estado === 'desistida';
                      if (esFinal) return null;

                      switch (estado) {
                        case 'pendiente':
                          return (
                            <Button variant="ghost" type="button" onClick={() => navigate(`/paciente/solicitud-obra-social?estudio=${idEstudio}`)}>
                              Ver solicitud
                            </Button>
                          );
                        case 'rechazada':
                          return (
                            <Button variant="primary" type="button" onClick={() => navigate(`/paciente/reclamo-obra-social/${solicitud.id_solicitud}?estudio=${idEstudio}`)}>
                              Reclamar
                            </Button>
                          );
                        case 'en_reclamo':
                          return (
                            <Button variant="ghost" type="button" onClick={() => navigate(`/paciente/solicitud-obra-social?estudio=${idEstudio}`)}>
                              Ver solicitud
                            </Button>
                          );
                        default:
                          return null;
                      }
                    })()}
                  </div>

                  <p style={{ marginTop: '12px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                    {(() => {
                      const estado: EstadoSolicitud = solicitud.estado;
                      switch (estado) {
                        case 'pendiente':
                          return 'Solicitud pendiente de respuesta de la obra social.';
                        case 'autorizada':
                          return 'Solicitud autorizada.';
                        case 'rechazada':
                          return `Solicitud rechazada. Motivo: ${solicitud.motivo_rechazo || '—'}.`;
                        case 'en_reclamo':
                          return solicitud.demanda_presentada_en
                            ? `Reclamo presentado el ${new Date(solicitud.demanda_presentada_en).toLocaleDateString('es-AR')}.`
                            : 'Reclamo cargado, pendiente de presentación por el administrativo.';
                        case 'desistida':
                          return 'Solicitud desistida.';
                        default:
                          return '';
                      }
                    })()}
                  </p>
                </>
              );
            }

            // solicitud === null → 404 sin solicitud
            if (!tieneAutorizada && !tieneRechazada) {
              // ===== SIN SOLICITUD Y SIN AUTORIZACIÓN VIEJA =====
              return (
                <>
                  {!presupuesto && !cargandoPresupuesto && (
                    <p style={{ margin: '0 0 12px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                      Primero tiene que emitirse el presupuesto para solicitar cobertura.
                    </p>
                  )}
                  <Button
                    variant="primary"
                    type="button"
                    onClick={() => navigate(`/paciente/solicitud-obra-social?estudio=${idEstudio}`)}
                    disabled={cargandoPresupuesto || !presupuesto}
                  >
                    Solicitar cobertura
                  </Button>
                </>
              );
            }

            // ===== FALLBACK: flujo viejo (autorización registrada por admin) =====
            return (
              <>
                <p style={{ margin: '0 0 12px', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                  La autorización se gestiona por fuera del sistema. El administrativo registra la decisión.
                </p>
                {tieneAutorizada ? (
                  <div style={{ padding: '12px', borderRadius: '6px', background: 'var(--color-state-pill-bg)', fontSize: 'var(--text-sm)' }}>
                    <strong style={{ color: 'var(--color-primary-hover)' }}>Autorizada (registrada por el administrativo)</strong>
                    <br />{autorizacion?.fecha_creacion ? new Date(autorizacion.fecha_creacion).toLocaleDateString() : ''} · cargada por administrativo
                  </div>
                ) : tieneRechazada ? (
                  <div style={{ padding: '12px', borderRadius: '6px', background: 'var(--color-danger-bg)', fontSize: 'var(--text-sm)' }}>
                    <strong style={{ color: 'var(--color-error)' }}>Rechazada (registrada por el administrativo)</strong>
                    <br />{autorizacion?.fecha_creacion ? new Date(autorizacion.fecha_creacion).toLocaleDateString() : ''} · cargada por administrativo
                  </div>
                ) : null}
              </>
            );
          })()}
        </Card>
      </div>

      {/* Historial de pagos */}
      <Card>
        <SectionHeader title="Historial de pagos" />
        <div style={{ marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: 'var(--text-sm)' }}>
            <input type="checkbox" checked={mostrarTodosPagos} onChange={e => setMostrarTodosPagos(e.target.checked)} />
            Todos mis estudios
          </label>
          {mostrarTodosPagos && (
            <input
              type="text"
              placeholder="Buscar por #estudio, nombre, pago u origen"
              value={filtroHistorial}
              onChange={e => setFiltroHistorial(e.target.value)}
              style={{ padding: '6px 10px', borderRadius: '6px', border: '1px solid var(--color-border)', fontSize: 'var(--text-sm)', flex: '1 1 240px' }}
            />
          )}
        </div>
        <Table
          columns={[
            { key: 'estudio', header: 'Estudio', render: (item: Pago) => { const est = estudios.find(e => Number(e.id_estudio) === Number(item.id_estudio)); const nombre = est?.patologias?.join(', ') || 'Estudio'; return `#${String(item.id_estudio).padStart(4, '0')} - ${nombre}`; } },
            { key: 'id_pago', header: 'Pago' },
            { key: 'fecha', header: 'Fecha', render: (item: Pago) => new Date(item.fecha_creacion).toLocaleDateString('es-AR') },
            { key: 'importe', header: 'Importe', render: (item: Pago) => `USD ${item.importe}` },
            { key: 'origen', header: 'Origen' },
            { key: 'cuotas', header: 'Cuotas', render: (item: Pago) => {
              const totales = item.cuotas_totales ?? 1;
              return totales > 1 ? `${totales} cuotas · USD ${Number(item.monto_por_cuota ?? item.importe).toFixed(2)}/cuota` : '1 cuota';
            }},
            { key: 'comprobante', header: 'Comprobante ARCA', render: (item: Pago) => {
              const comp = item.comprobante_arca;
              if (!comp) return '—';
              if (comp.estado === 'emitido') {
                const pv = String(comp.punto_venta).padStart(4, '0');
                const nro = comp.numero_comprobante ? String(comp.numero_comprobante).padStart(8, '0') : '';
                const cae = comp.cae;
                const vto = comp.vencimiento_cae ? new Date(comp.vencimiento_cae).toLocaleDateString('es-AR') : '';
                return (
                  <div style={{display:'flex', flexDirection:'column', gap:'2px'}}>
                    <span style={{fontWeight:600}}>Factura C {pv}-{nro}</span>
                    <span style={{fontSize: 'var(--text-xs)'}}>CAE {cae} vto {vto}</span>
                    <button onClick={() => setComprobanteSeleccionado({pago: item})} style={{fontSize: 'var(--text-xs)', color:'var(--color-info-text)', background:'none', border:'none', cursor:'pointer'}}>Ver comprobante</button>
                  </div>
                );
              }
              if (comp.estado === 'pendiente_reintento' || comp.estado === 'rechazado') {
                return <span style={{color:'var(--color-warn-text)'}}>Pendiente</span>;
              }
              return <span style={{color:'var(--color-text-muted)'}}>En proceso</span>;
            }},
            { key: 'importe_neto', header: 'Neto', render: (item: Pago) => item.importe_neto ? `USD ${item.importe_neto}` : '—' },
            { key: 'porcentaje_descuento_aplicado', header: 'Descuento', render: (item: Pago) => item.porcentaje_descuento_aplicado ? `${item.porcentaje_descuento_aplicado}%` : '—' },
            { key: 'id_cupon', header: 'Cupón', render: (item: Pago) => item.id_cupon ? `Cupón ${item.id_cupon}` : '—' },
          ]}
          data={(mostrarTodosPagos ? pagosUnificados : pagos).filter(item => {
            if (!mostrarTodosPagos) return true;
            const q = filtroHistorial.trim().toLowerCase();
            if (!q) return true;
            const est = estudios.find(e => Number(e.id_estudio) === Number(item.id_estudio));
            const nombre = est?.patologias?.join(', ') || '';
            const matchesEstudio = `#${String(item.id_estudio).padStart(4,'0')}`.toLowerCase().includes(q) || nombre.toLowerCase().includes(q);
            const matchesPago = String(item.id_pago).includes(q);
            const matchesOrigen = (item.origen || '').toLowerCase().includes(q);
            return matchesEstudio || matchesPago || matchesOrigen;
          })}
          keyExtractor={(item) => `${item.id_estudio}-${item.id_pago}`}
          emptyMessage="No hay pagos registrados"
        />
      </Card>

      <Card>
        <SectionHeader title="Reclamo ante rechazo de obra social" />
        <p style={{ margin: '0 0 12px', fontSize: 'var(--text-md)', lineHeight: 1.5 }}>
          Si su obra social rechazó la cobertura, usted gestiona el reclamo <strong>directamente ante su obra social</strong>, sin intermediación del laboratorio. Presentar el reclamo no habilita el turno: el turno se habilita cuando el administrativo registra una nueva decisión Autorizada.
        </p>
      </Card>

      {comprobanteSeleccionado && createPortal(
        <div id="comprobante-arca-print-sheet" style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }} onClick={() => setComprobanteSeleccionado(null)}>
          <div id="comprobante-arca-printable" className="tema-claro" style={{ background: 'var(--color-card-bg)', borderRadius: '8px', width: '740px', padding: '24px', boxShadow: '0 8px 32px rgba(0,0,0,0.25)' }} onClick={e => e.stopPropagation()}>
            {(() => {
              const pago = comprobanteSeleccionado.pago;
              const comp = pago.comprobante_arca;
              const pv = String(comp?.punto_venta || '').padStart(4, '0');
              const nro = comp?.numero_comprobante ? String(comp.numero_comprobante).padStart(8, '0') : '';
              const fechaEmision = pago.fecha_creacion ? formatearFechaAR(pago.fecha_creacion) : '';
              const vtoCae = comp?.vencimiento_cae ? formatearFechaAR(comp.vencimiento_cae) : '';
              const importeUsd = Number(comp?.importe_usd ?? pago.importe ?? 0);
              const ctz = Number(comp?.cotizacion_usd ?? 1);
              const importeArs = Number(comp?.importe_ars ?? (importeUsd * ctz));
              const importeArsStr = formatearARS(importeArs);
              const importeUsdStr = formatearUSD(importeUsd);
              const ctzStr = formatearARS(ctz);
              const pacienteNombre = estudio?.paciente_nombre || 'Consumidor Final';
              const qrPayload = armarPayloadQR(comp, fechaEmision);
              const qrSrc = `https://www.afip.gob.ar/fe/qr/?p=${btoa(unescape(encodeURIComponent(qrPayload)))}`;

              return (
                <>
                  {/* Cabecera superior: Emisor | Letra C | FACTURA + datos */}
                  <div className="grid-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '18px' }}>
                    <div style={{ minWidth: '240px' }}>
                      <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: '4px' }}>Emisor</div>
                      <div style={{ fontSize: '0.9375rem', fontWeight: 600 }}><strong>Laboratorio Central - Exoma Clínico</strong></div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)' }}>{DOMICILIO_EMISOR}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)', marginTop: '2px' }}><strong>Condición frente al IVA:</strong> {CONDICION_IVA_EMISOR}</div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', padding: '8px 12px', border: '2px solid var(--color-text)', background: 'var(--color-card-bg)' }}>
                      <div style={{ fontSize: '2.125rem', fontWeight: 600, lineHeight: 1, letterSpacing: '-2px' }}>C</div>
                      <div style={{ fontSize: 'var(--text-2xs)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px' }}>cod. 011</div>
                    </div>

                    <div style={{ minWidth: '260px', textAlign: 'right' }}>
                      <div style={{ fontSize: '0.9375rem', fontWeight: 600, letterSpacing: '2px' }}>FACTURA</div>
                      <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, marginTop: '6px' }}>{pv}-{nro}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)', marginTop: '4px' }}><strong>Punto de Venta:</strong> {pv}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)' }}><strong>Comp. Nro:</strong> {nro}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)', marginTop: '4px' }}><strong>Fecha de Emisión:</strong> {fechaEmision}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)' }}><strong>CUIT:</strong> {comp?.emisor_cuit || CUIT_EMISOR}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)', marginTop: '4px' }}><strong>Ingresos Brutos:</strong> {INGRESOS_BRUTOS}</div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)' }}><strong>Período Facturado:</strong> {PERIODO_DESDE} / {PERIODO_HASTA}</div>
                      <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-text-muted)', marginTop: '6px' }}>Concepto: Servicios</div>
                    </div>
                  </div>

                  <hr style={{ border: 'none', borderTop: '1px solid var(--color-text)', margin: '0 0 14px 0' }} />

                  {/* Bloque Receptor */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px' }}>
                    <div style={{ minWidth: '300px' }}>
                      <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: '4px' }}>Receptor (Paciente)</div>
                      <div style={{ fontSize: 'var(--text-md)', fontWeight: 600 }}>{comp?.receptor_nombre || pacienteNombre}</div>
                      {comp?.receptor_doc_tipo === 'Consumidor Final' ? (
                        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)', marginTop: '4px' }}><strong>DNI / CUIT:</strong> Consumidor Final</div>
                      ) : (
                        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)', marginTop: '4px' }}><strong>{comp?.receptor_doc_tipo}:</strong> {comp?.receptor_doc_nro || '—'}</div>
                      )}
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text)' }}><strong>Condición frente al IVA:</strong> {comp?.receptor_doc_tipo === 'CUIT' ? 'Responsable Inscripto' : 'Consumidor Final'}</div>
                    </div>
                    <div style={{ textAlign: 'right', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
                      <div><strong>Tipo de comprobante:</strong> Factura C</div>
                      <div><strong>Código:</strong> 011</div>
                    </div>
                  </div>

                  <hr style={{ border: 'none', borderTop: '1px solid var(--color-text)', margin: '0 0 14px 0' }} />

                  {/* Detalle de ítems */}
                  <div style={{ fontSize: 'var(--text-xs)' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: '10px' }}>
                      <thead>
                        <tr style={{ borderBottom: '2px solid var(--color-text)', textAlign: 'left' }}>
                          <th style={{ padding: '4px 0', fontSize: 'var(--text-2xs)', fontWeight: 600, color: 'var(--color-text-muted)', paddingRight: '16px' }}>Código</th>
                          <th style={{ padding: '4px 0', fontSize: 'var(--text-2xs)', fontWeight: 600, color: 'var(--color-text-muted)' }}>Descripción</th>
                          <th style={{ padding: '4px 0', fontSize: 'var(--text-2xs)', fontWeight: 600, color: 'var(--color-text-muted)', textAlign: 'center' }}>Cantidad</th>
                          <th style={{ padding: '4px 8px', fontSize: 'var(--text-2xs)', fontWeight: 600, color: 'var(--color-text-muted)', textAlign: 'right' }}>Importe USD</th>
                          <th style={{ padding: '4px 8px', fontSize: 'var(--text-2xs)', fontWeight: 600, color: 'var(--color-text-muted)', textAlign: 'right' }}>Cotización</th>
                          <th style={{ padding: '4px 8px', fontSize: 'var(--text-2xs)', fontWeight: 600, color: 'var(--color-text-muted)', textAlign: 'right' }}>Importe ARS</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
                          <td style={{ padding: '6px 0', fontSize: 'var(--text-xs)', paddingRight: '16px' }}>0001</td>
                          <td style={{ padding: '6px 0', fontSize: 'var(--text-xs)' }}>Servicios de análisis genético clínico - Estudio #{String(pago.id_estudio).padStart(4,'0')}</td>
                          <td style={{ padding: '6px 0', fontSize: 'var(--text-xs)', textAlign: 'center' }}>1</td>
                          <td style={{ padding: '6px 8px', fontSize: 'var(--text-xs)', textAlign: 'right' }}>USD {importeUsdStr}</td>
                          <td style={{ padding: '6px 8px', fontSize: 'var(--text-xs)', textAlign: 'right' }}>1 USD = ARS {ctzStr}</td>
                          <td style={{ padding: '6px 8px', fontSize: 'var(--text-xs)', fontWeight: 600, textAlign: 'right' }}>ARS {importeArsStr}</td>
                        </tr>
                      </tbody>
                    </table>

                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '16px', fontSize: 'var(--text-sm)', fontWeight: 600 }}>
                      <div><strong>Importe Total:</strong> ARS {importeArsStr}</div>
                    </div>
                  </div>

                  <hr style={{ border: 'none', borderTop: '1px solid var(--color-text)', margin: '14px 0 12px 0' }} />

                  {/* Pie fiscal: QR + CAE */}
                  <div className="grid-pie" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
                    <div style={{ textAlign: 'center', minWidth: '160px' }}>
                      <img src={(qr && qr.pago === comprobanteSeleccionado.pago ? qr.url : null) || qrSrc} alt="QR AFIP" style={{ width: '110px', height: '110px', border: '1px solid var(--color-border)', background: 'var(--color-card-bg)' }} />
                      <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-text-muted)', marginTop: '4px' }}>Código QR (RG 4892)</div>
                      <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-text-muted)' }}>https://www.afip.gob.ar/fe/qr/</div>
                    </div>

                    <div style={{ textAlign: 'left' }}>
                      <div style={{ fontSize: '0.9375rem', fontWeight: 600, marginBottom: '4px' }}><strong>CAE N°:</strong> {comp?.cae || '—'}</div>
                      <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text)' }}><strong>Fecha de Vto. de CAE:</strong> {vtoCae || '—'}</div>
                      <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text)', marginTop: '6px' }}><strong>Estado:</strong> {comp?.estado === 'emitido' ? 'Emitido' : comp?.estado || '—'}</div>
                      <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--color-text-muted)', marginTop: '8px' }}>Comprobante generado por ARCA - Factura C Electrónica</div>
                    </div>
                  </div>

                  {/* Botones de acción (no imprimibles) */}
                  <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '20px', borderTop: '1px solid var(--color-border)', paddingTop: '12px' }}>
                    <button className="no-print" onClick={handleImprimirComprobante} style={{ padding: '8px 16px', borderRadius: '6px', border: '1px solid var(--color-text-muted)', background: 'var(--color-card-bg)', cursor: 'pointer', fontSize: 'var(--text-sm)' }}>Imprimir / Guardar PDF</button>
                    <button className="no-print" onClick={() => setComprobanteSeleccionado(null)} style={{ padding: '8px 16px', borderRadius: '6px', border: 'none', background: 'var(--color-text)', color: '#fff', cursor: 'pointer', fontSize: 'var(--text-sm)' }}>Cerrar</button>
                    <button className="no-print" onClick={() => setComprobanteSeleccionado(null)} style={{ border: 'none', background: 'transparent', fontSize: '1.5rem', cursor: 'pointer', padding: '0', lineHeight: 1, marginLeft: 'auto' }}>×</button>
                  </div>
                </>
              );
            })()}
          </div>
        </div>
      , document.body)}
    </div>

    </>
  );
}
