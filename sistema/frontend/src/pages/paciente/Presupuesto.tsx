import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { createPortal } from 'react-dom';
import QRCode from 'qrcode';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { CreditCard, FileText } from 'lucide-react';
import {
  Alert, Button, Card, Checkbox, Input, Modal, PageHeader, SectionHeader, SegmentedControl, Select, Skeleton, Table, useConfirmar,
} from '@/components/ui';
import { useGestionEconomica } from '@/hooks/useGestionEconomica';
import { useAuth } from '@/hooks/useAuth';
import { extraccionesService } from '@/services/extracciones';
import { desistirEstudio, obtenerSolicitudEstudio, renovarPlazoPago } from '@/services/gestionEconomica';
import { avisarExito } from '@/lib/toast';
import { ApiError } from '@/services/api';
import { codigoEstudio, fecha, moneda } from '@/lib/formato';
import { LARGO, soloDigitos, soloNombre } from '@/lib/validaciones';
import { etiquetaEstado, OPCIONES_FILTRO_ECONOMICO } from '@/lib/estados';
import type { Presupuesto, Autorizacion, CuponAsignadoOut, Pago, EstudioTurno, PagoPayload, ComprobanteARCAOut, SolicitudOutPaciente, EstadoSolicitud } from '@/types';

// Presupuesto y pago del Paciente (ESC-11 a ESC-13). Una sola forma de elegir el estudio, resumen y confirmación antes
// de ir a Mercado Pago, errores visibles, diálogo de tarjeta accesible y el médico real del estudio (antes figuraba
// un nombre de ejemplo). La factura imprimible conserva su maquetación para la impresión.

interface EstudioInfo {
  id_estudio: number;
}

// Medio de pago en lenguaje de uso (el backend guarda el origen técnico).
const MEDIO_PAGO: Record<string, string> = {
  particular_tarjeta: 'Tarjeta',
  particular_mercadopago: 'Mercado Pago',
  mercadopago: 'Mercado Pago',
  particular: 'Pago particular',
};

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
  const [estudio, setEstudio] = useState<EstudioInfo>({ id_estudio: estudioQuery || 0 });
  const [errorPago, setErrorPago] = useState<string | null>(null);
  const [redirigiendoMP, setRedirigiendoMP] = useState(false);
  const confirmar = useConfirmar();
  const { user } = useAuth();
  const [filtroEstudios, setFiltroEstudios] = useState<'todos' | 'pendientes' | 'autorizados_os'>('pendientes');
  const [presupuesto, setPresupuesto] = useState<Presupuesto | null>(null);
  const [accionPlazo, setAccionPlazo] = useState<'renovar' | 'desistir' | null>(null);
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
    if (!estudioId) return;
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
      // La carga es asíncrona: setEstudios se llama después del await, no dentro del cuerpo del efecto.
      // eslint-disable-next-line react-hooks/set-state-in-effect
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
      estudio_desistido: 'Desististe de este estudio, así que el cobro de Mercado Pago no lo habilita. Comunicate con el laboratorio por ese cobro.',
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
      setErrorPago(err instanceof Error ? err.message : 'No se pudo registrar el pago. No se hizo ningún cobro; probá de nuevo.');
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
  const bloqueaPago = isPagoRegistrado || presupuesto?.habilitacion_completa === true || presupuesto?.vencido === true || presupuesto?.desistido === true || solicitudBloqueante;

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
    document.title = `Laboratorio Exoma - Factura C - Estudio ${codigoEstudio(idEstudio)}`;
    window.print();
    window.addEventListener('afterprint', () => {
      document.title = tituloOriginal;
    }, { once: true });
  }

  // D-43: con el plazo vencido, plazo nuevo (una vez) o desistir del estudio.
  const handleRenovarPlazo = async () => {
    const ok = await confirmar({
      titulo: 'Pedir 2 días más para pagar',
      descripcion: `Vas a tener 2 días más para pagar el estudio ${codigoEstudio(estudio.id_estudio)}. Solo podés pedirlo una vez.`,
      confirmar: 'Pedir 2 días más',
    });
    if (!ok) return;
    setErrorPago(null);
    setAccionPlazo('renovar');
    try {
      const actualizado = await renovarPlazoPago(estudio.id_estudio);
      setPresupuesto(actualizado);
      avisarExito(actualizado.vence_en ? `Tenés tiempo para pagar hasta el ${formatearVencimiento(actualizado.vence_en)}.` : 'Listo, tenés 2 días más para pagar.');
    } catch (err) {
      setErrorPago(err instanceof Error ? err.message : 'No se pudo pedir el plazo nuevo.');
    } finally {
      setAccionPlazo(null);
    }
  };

  const handleDesistir = async () => {
    const ok = await confirmar({
      titulo: 'Desistir del estudio',
      descripcion: `El estudio ${codigoEstudio(estudio.id_estudio)} queda sin efecto: ya no vas a poder pagarlo ni pedir cobertura, y no se puede deshacer. Si más adelante querés hacerte el estudio, hablalo con tu médico: tiene que solicitar uno nuevo.`,
      confirmar: 'Desistir del estudio',
      peligro: true,
    });
    if (!ok) return;
    setErrorPago(null);
    setAccionPlazo('desistir');
    try {
      setPresupuesto(await desistirEstudio(estudio.id_estudio));
      avisarExito('Desististe del estudio.');
    } catch (err) {
      setErrorPago(err instanceof Error ? err.message : 'No se pudo desistir del estudio.');
    } finally {
      setAccionPlazo(null);
    }
  };

  const handlePagarMP = async () => {
    if (bloqueaPago) return;
    clearError();
    const subtotal = Number(presupuesto?.total_usd) || 0;
    const descuento = aplicarCupon && cuponAsignado ? subtotal * (Number(cuponAsignado.porcentaje) / 100) : 0;
    const ok = await confirmar({
      titulo: 'Vas a pagar con Mercado Pago',
      descripcion: `Estudio ${codigoEstudio(estudio.id_estudio)} · ${moneda(subtotal - descuento, 'USD')}${descuento ? ' con tu cupón' : ''}. Te llevamos al sitio de Mercado Pago y, al terminar, volvés acá.`,
      confirmar: 'Ir a Mercado Pago',
    });
    if (!ok) return;
    setErrorPago(null);
    setRedirigiendoMP(true);
    setLoading(true);
    try {
      const res = await crearPreferenciaMP({ id_estudio: estudio.id_estudio, cupon_codigo: aplicarCupon && cuponAsignado ? cuponAsignado.codigo : undefined, cuotas: 1 });
      if (res?.init_point) {
        window.location.href = res.init_point;
        return;
      }
      setErrorPago('No se pudo iniciar el pago con Mercado Pago. Probá de nuevo en unos minutos.');
    } catch (err) {
      setErrorPago(err instanceof Error ? err.message : 'No se pudo iniciar el pago con Mercado Pago.');
    } finally {
      setLoading(false);
      setRedirigiendoMP(false);
    }
  };

  const tieneAutorizada = autorizacion?.resultado === 'Autorizada';
  const tieneRechazada = autorizacion?.resultado === 'Rechazada' && !tieneAutorizada;

  // Para la lista de estudios: solo distinguir entre habilitado/no habilitado
  // El detalle (estudio actual) usa la lógica completa con autorizacion/presupuesto
  const getEstadoEconomicoLista = (e: EstudioTurno) => {
    const tienePago = pagosUnificados.some(p => Number(p.id_estudio) === Number(e.id_estudio));
    const habilitada = e.habilitacion_economica || tienePago;
    if (habilitada) {
      return tienePago 
        ? { label: 'Pagado', variant: 'default' as const, modalidad: 'particular' as const }
        : { label: 'Habilitado', variant: 'default' as const, modalidad: 'obra_social' as const };
    }
    return { label: 'Pendiente de pago', variant: 'pend' as const, modalidad: null };
  };

  // Estado del estudio actual para usar en etiquetaEstado
  const estudioActual = estudios.find(e => e.id_estudio === estudio.id_estudio);
  const estadoEstudioActual = estudioActual?.estado ?? '';

  // Para el estudio actual (detalle): lógica completa con datos de autorización/presupuesto
  const getEstadoEconomicoActual = () => {
    const tienePago = pagosUnificados.some(p => Number(p.id_estudio) === Number(estudio.id_estudio));
    const habilitada = presupuesto?.habilitacion_completa === true || tienePago;
    if (habilitada) {
      const esObraSocial = !tienePago && 
        autorizacion?.resultado === 'Autorizada' && 
        (presupuesto?.porcentaje_cobertura != null && Number(presupuesto.porcentaje_cobertura) >= 100);
      return tienePago 
        ? { label: 'Pagado', variant: 'default' as const, modalidad: 'particular' as const }
        : { label: esObraSocial ? 'Autorizado por OS' : 'Habilitación económica completa', variant: 'default' as const, modalidad: esObraSocial ? 'obra_social' as const : 'particular' as const };
    }
    return { label: 'Pendiente de pago', variant: 'pend' as const, modalidad: null };
  };

  const estudiosVisibles = estudios.filter((e) => {
    const estadoEcon = getEstadoEconomicoLista(e);
    if (filtroEstudios === 'todos') return true;
    if (filtroEstudios === 'pendientes') return estadoEcon.label === 'Pendiente de pago' || e.id_estudio === estudio.id_estudio;
    if (filtroEstudios === 'autorizados_os') return estadoEcon.label === 'Habilitado' || e.id_estudio === estudio.id_estudio;
    return true;
  });

  const medicosPorEstudio = useMemo<Record<number, string>>(() => {
    const mapa: Record<number, string> = {};
    for (const e of estudios) {
      const nombre = e.medico_tratante;
      if (nombre) mapa[e.id_estudio] = nombre;
    }
    return mapa;
  }, [estudios]);

  const medicoDelEstudio = medicosPorEstudio[estudio.id_estudio];

  const handleChangeEstudio = (id: number) => {
    clearError();
    setErrorPago(null);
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
        <div className="mb-4">
          <Alert variant="success">
            <strong>Pago registrado.</strong> Importe: {moneda(pagoConfirmado.importe_neto, 'USD')}. Tu factura ya está disponible.
            <span className="mt-2 flex flex-wrap gap-2">
              <Button size="sm" variant="primary" onClick={() => {
                const pagoReciente = pagos.find(p => p.id_pago === pagoConfirmado.id_pago);
                if (pagoReciente) setComprobanteSeleccionado({ pago: pagoReciente });
              }}>Ver factura</Button>
              <Button size="sm" variant="ghost" onClick={() => setPagoConfirmado(null)}>Cerrar</Button>
            </span>
          </Alert>
        </div>
      )}
      {/* Pago con tarjeta simulada (Feature 6): diálogo accesible (foco atrapado, Esc cierra). */}
      <Modal isOpen={mostrarModalTarjeta} onClose={() => setMostrarModalTarjeta(false)} title="Pago con tarjeta"
        description={`Estudio ${codigoEstudio(estudio.id_estudio)} · ${moneda(importeTotal, 'USD')}. Es un pago simulado: la tarjeta no se envía a ningún banco.`}>
        <form className="flex flex-col gap-4" noValidate onSubmit={(e) => { e.preventDefault(); void handlePagarTarjeta(); }}>
          <Input label="Número de tarjeta" inputMode="numeric" autoComplete="cc-number" placeholder="4532 0151 1234 5678" maxLength={19}
            value={tarjetaNumero} error={erroresTarjeta.numero}
            onChange={(e) => { setTarjetaNumero(soloDigitos(e.target.value, 16).replace(/(\d{4})(?=\d)/g, '$1 ')); setErroresTarjeta((p) => ({ ...p, numero: undefined as unknown as string })); }} />
          <Input label="Titular" autoComplete="cc-name" placeholder="Como figura en la tarjeta" value={tarjetaTitular} error={erroresTarjeta.titular}
            maxLength={LARGO.nombre} onChange={(e) => { setTarjetaTitular(soloNombre(e.target.value).toUpperCase()); setErroresTarjeta((p) => ({ ...p, titular: undefined as unknown as string })); }} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Vencimiento (MM/AA)" autoComplete="cc-exp" placeholder="12/30" maxLength={5} value={tarjetaVencimiento} error={erroresTarjeta.vencimiento}
              onChange={(e) => { const d = soloDigitos(e.target.value, 4); setTarjetaVencimiento(d.length > 2 ? `${d.slice(0, 2)}/${d.slice(2)}` : d); setErroresTarjeta((p) => ({ ...p, vencimiento: undefined as unknown as string })); }} />
            <Input label="Código de seguridad" autoComplete="cc-csc" inputMode="numeric" placeholder="123" maxLength={4} value={tarjetaCVV} error={erroresTarjeta.cvv}
              onChange={(e) => { setTarjetaCVV(soloDigitos(e.target.value, 4)); setErroresTarjeta((p) => ({ ...p, cvv: undefined as unknown as string })); }} />
          </div>
          <Button variant="ghost" size="sm" onClick={autocompletarTarjetaPrueba} className="self-start">Usar una tarjeta de prueba</Button>
          <div className="flex flex-col gap-2 rounded-lg border border-border bg-muted p-3">
            <span className="text-sm font-medium">Cuotas</span>
            <SegmentedControl ariaLabel="Cantidad de cuotas" value={String(cuotasSeleccionadas) as '1' | '3' | '6' | '12'}
              options={[{ value: '1', label: '1' }, { value: '3', label: '3' }, { value: '6', label: '6' }, { value: '12', label: '12' }]}
              onChange={(v) => setCuotasSeleccionadas(Number(v) as 1 | 3 | 6 | 12)} />
            <div className="flex justify-between text-sm"><span>Total</span><span className="tabular-nums">{moneda(importeTotal, 'USD')}</span></div>
            <div className="flex justify-between text-sm"><span>Por cuota</span><span className="tabular-nums">{moneda(importeTotal / cuotasSeleccionadas, 'USD')}</span></div>
          </div>
          {(errorPago || error) && <Alert variant="danger">{errorPago || error}</Alert>}
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setMostrarModalTarjeta(false)} disabled={procesandoTarjeta}>Cancelar</Button>
            <Button variant="primary" type="submit" isLoading={procesandoTarjeta} disabled={cargandoPresupuesto || !presupuesto}>
              Pagar {moneda(importeTotal, 'USD')}
            </Button>
          </div>
        </form>
      </Modal>

    <div className="flex flex-col gap-4">
      <PageHeader
        title="Presupuesto y pago"
        description={`El turno de extracción se habilita después del pago o de la autorización de tu obra social.${medicoDelEstudio ? ` Estudio solicitado por ${medicoDelEstudio}.` : ''}`}
      />

      {/* Un error de una acción se muestra arriba sin reemplazar la pantalla: se puede reintentar o cambiar de estudio. */}
      {error && (
        <Alert variant="danger">
          <span className="flex flex-wrap items-center justify-between gap-2">
            <span>{error}</span>
            <Button size="sm" variant="ghost" onClick={clearError}>Cerrar</Button>
          </span>
        </Alert>
      )}
      {errorPago && <Alert variant="danger">{errorPago}</Alert>}

      {estudios.length > 0 && (
        <Card>
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-full sm:w-96">
              <Select
                label="Estudio"
                value={String(estudio.id_estudio)}
                onValueChange={(v) => handleChangeEstudio(Number(v))}
                options={estudiosVisibles.map((e) => ({
                  value: String(e.id_estudio),
                  label: `${codigoEstudio(e.id_estudio)} · ${e.patologias?.join(', ') || 'Estudio'} · ${getEstadoEconomicoLista(e).label}`,
                }))}
              />
            </div>
            <SegmentedControl ariaLabel="Qué estudios mostrar" value={filtroEstudios}
              options={OPCIONES_FILTRO_ECONOMICO}
              onChange={(v) => setFiltroEstudios(v as 'todos' | 'pendientes' | 'autorizados_os')} />
            <span className="text-sm text-muted-foreground">{estudiosVisibles.length} de {estudios.length} estudios</span>
          </div>
        </Card>
      )}

      {confirmandoPago && (mpStatus === 'success' || mpStatus === 'approved') && (
        <Alert variant="info">Verificando el pago con Mercado Pago…</Alert>
      )}
      {resultadoMP && <Alert variant={resultadoMP.ok ? 'success' : 'danger'}>{resultadoMP.mensaje}</Alert>}
      {mpStatus === 'failure' && (
        <Alert variant="danger"><strong>No se completó el pago con Mercado Pago.</strong> Podés intentarlo de nuevo.</Alert>
      )}

      {presupuesto?.habilitacion_completa === true && (
        <Alert variant="info" style={{ marginBottom: '16px' }}>
          <strong>{etiquetaEstado(estadoEstudioActual, true, isPagoRegistrado ? 'particular' : 'obra_social')}</strong>
          <br />
          {isPagoRegistrado
            ? 'El estudio ya cuenta con un pago registrado. No se pueden registrar nuevos pagos. Consultá el historial de pagos a continuación.'
            : 'Tu obra social autorizó el estudio con cobertura total y no necesitás pagar.'}
        </Alert>
      )}

      {presupuesto?.desistido === true && (
        <Alert variant="warn" style={{ marginBottom: '16px' }}>
          <strong>Desististe de este estudio</strong>
          <br />
          {presupuesto.fecha_desistimiento ? `Lo hiciste el ${formatearVencimiento(presupuesto.fecha_desistimiento)}. ` : ''}
          Ya no se puede pagar ni pedir cobertura. Si más adelante querés hacerte el estudio, hablalo con tu médico: tiene que solicitar uno nuevo.
        </Alert>
      )}
      {presupuesto?.vencido === true && (
        <Alert variant="danger" style={{ marginBottom: '16px' }}>
          <strong>El plazo para pagar venció</strong>
          <br />
          {presupuesto?.vence_en != null ? `Venció el ${formatearVencimiento(presupuesto.vence_en)}. ` : ''}
          {presupuesto.puede_renovar_plazo
            ? 'Podés pedir 2 días más para pagar, una sola vez, o desistir del estudio.'
            : 'Ya usaste el plazo adicional. Si no vas a pagar, podés desistir del estudio.'}
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '12px' }}>
            {presupuesto.puede_renovar_plazo && (
              <Button variant="primary" onClick={() => void handleRenovarPlazo()} isLoading={accionPlazo === 'renovar'}
                disabled={accionPlazo !== null}>
                Pedir 2 días más
              </Button>
            )}
            <Button variant="ghost" onClick={() => void handleDesistir()} isLoading={accionPlazo === 'desistir'}
              disabled={accionPlazo !== null}>
              Desistir del estudio
            </Button>
          </div>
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
        <SectionHeader title={`Presupuesto · ${codigoEstudio(estudio.id_estudio)}`} />
        {cargandoPresupuesto ? (
          <Skeleton etiqueta="Cargando presupuesto" />
        ) : presupuesto ? (
          <dl className="m-0 flex flex-col text-sm">
            <div className="flex justify-between border-b border-[var(--color-divider)] py-2"><dt>Estudio base (hasta 5 genes)</dt><dd className="m-0 tabular-nums">{moneda(presupuesto.estudio_base_usd, 'USD')}</dd></div>
            <div className="flex justify-between border-b border-[var(--color-divider)] py-2">
              <dt>Genes adicionales: {presupuesto.cantidad_genes_adicionales} × {moneda(presupuesto.genes_adicionales_usd, 'USD')}</dt>
              <dd className="m-0 tabular-nums">{moneda(presupuesto.cantidad_genes_adicionales * Number(presupuesto.genes_adicionales_usd), 'USD')}</dd>
            </div>
            <div className="flex justify-between border-b border-[var(--color-divider)] py-2"><dt>Hallazgos secundarios</dt><dd className="m-0">{presupuesto.hallazgos_secundarios_registrados ? 'Incluidos' : 'No solicitados'}</dd></div>
            <div className="flex justify-between py-2 text-base font-semibold"><dt>Total</dt><dd className="m-0 tabular-nums">{moneda(presupuesto.total_usd, 'USD')}</dd></div>
            {presupuesto.saldo_a_pagar != null && Number(presupuesto.saldo_a_pagar) < presupuesto.total_usd ? (
              <>
                <div className="flex justify-between border-b border-[var(--color-divider)] py-2"><dt>Cobertura obra social</dt><dd className="m-0 tabular-nums">{moneda(presupuesto.total_usd - Number(presupuesto.saldo_a_pagar), 'USD')}{presupuesto.porcentaje_cobertura != null ? ` · ${Number(presupuesto.porcentaje_cobertura)}%` : ''}</dd></div>
                <div className="flex justify-between py-2 text-base font-semibold"><dt>Saldo a pagar</dt><dd className="m-0 tabular-nums">{moneda(Number(presupuesto.saldo_a_pagar), 'USD')}</dd></div>
              </>
            ) : null}
          </dl>
        ) : (
          <p className="m-0 text-sm text-muted-foreground">Todavía no hay presupuesto para este estudio. El laboratorio lo emite y te avisamos.</p>
        )}
      </Card>

      {presupuesto && !isPagoRegistrado && (
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <SectionHeader title="Opción A · Pago particular" subtitle="Pagás el estudio en una sola operación." />
          {cuponAsignado ? (
            <Checkbox checked={aplicarCupon} onChange={setAplicarCupon} disabled={isPagoRegistrado}
              label={`Usar mi cupón ${cuponAsignado.codigo} (${cuponAsignado.porcentaje}% de descuento)`}
              description={`Te lo asignó tu médico. Vence el ${fecha(cuponAsignado.fecha_vencimiento)}.`} />
          ) : (
            <p className="m-0 text-sm text-muted-foreground">No tenés cupones de descuento activos.</p>
          )}
          {aplicarCupon && cuponAsignado && (() => {
            const subtotal = Number(presupuesto?.saldo_a_pagar ?? presupuesto?.total_usd) || 0;
            const porcentajeDescuento = Number(cuponAsignado.porcentaje);
            const montoDescuento = subtotal * (porcentajeDescuento / 100);
            return (
              <dl className="m-0 mt-3 flex flex-col rounded-lg bg-muted p-3 text-sm">
                <div className="flex justify-between"><dt>Subtotal</dt><dd className="m-0 tabular-nums">{moneda(subtotal, 'USD')}</dd></div>
                <div className="flex justify-between text-[var(--color-nav-active-text)]"><dt>Descuento ({porcentajeDescuento}%)</dt><dd className="m-0 tabular-nums">− {moneda(montoDescuento, 'USD')}</dd></div>
                <div className="mt-1 flex justify-between text-base font-semibold"><dt>A pagar</dt><dd className="m-0 tabular-nums">{moneda(subtotal - montoDescuento, 'USD')}</dd></div>
              </dl>
            );
          })()}
          <div className="mt-4 flex flex-col gap-2">
            <Button variant="primary" block onClick={() => setMostrarModalTarjeta(true)} disabled={cargandoPresupuesto || confirmandoPago || bloqueaPago}>
              <CreditCard aria-hidden="true" /> Pagar con tarjeta
            </Button>
            <Button block onClick={() => void handlePagarMP()} isLoading={redirigiendoMP} disabled={cargandoPresupuesto || confirmandoPago || bloqueaPago}>
              {confirmandoPago ? 'Confirmando el pago con Mercado Pago…' : 'Pagar con Mercado Pago'}
            </Button>
          </div>
        </Card>

        {/* Nueva tarjeta: Solicitud de obra social (flujo nuevo) + fallback a autorización vieja */}
        <Card>
          <SectionHeader title="Opción B · Obra social" subtitle="Tu obra social decide la cobertura; el laboratorio registra la respuesta." />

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
                          // D-43: un estudio desistido no admite reclamo.
                          if (presupuesto?.desistido === true) return null;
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
                    disabled={cargandoPresupuesto || !presupuesto || presupuesto.desistido === true || presupuesto.habilitacion_completa === true || solicitudBloqueante}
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
      )}

      {/* Historial de pagos */}
      <Card className="p-0">
        <div className="flex flex-col gap-3 px-4 pt-4">
          <SectionHeader title="Historial de pagos" />
          <div className="flex flex-wrap items-end gap-3">
            <Checkbox checked={mostrarTodosPagos} onChange={setMostrarTodosPagos} label="De todos mis estudios" />
            {mostrarTodosPagos && (
              <div className="min-w-60 flex-1">
                <Input type="search" aria-label="Buscar pagos" placeholder="Buscar por estudio o patología" maxLength={LARGO.busqueda} value={filtroHistorial}
                  onChange={(e) => setFiltroHistorial(e.target.value)} />
              </div>
            )}
          </div>
        </div>
        <Table
          columns={[
            { key: 'estudio', header: 'Estudio', render: (item: Pago) => { const est = estudios.find(e => Number(e.id_estudio) === Number(item.id_estudio)); return `${codigoEstudio(item.id_estudio)} · ${est?.patologias?.join(', ') || 'Estudio'}`; } },
            { key: 'fecha', header: 'Fecha', render: (item: Pago) => fecha(item.fecha_creacion) },
            { key: 'importe', header: 'Importe', render: (item: Pago) => moneda(item.importe_neto ?? item.importe, 'USD') },
            { key: 'descuento', header: 'Descuento', render: (item: Pago) => item.porcentaje_descuento_aplicado ? `${item.porcentaje_descuento_aplicado}% con cupón` : '—' },
            { key: 'medio', header: 'Medio', render: (item: Pago) => MEDIO_PAGO[item.origen ?? ''] ?? 'Pago particular' },
            { key: 'cuotas', header: 'Cuotas', render: (item: Pago) => {
              const totales = item.cuotas_totales ?? 1;
              return totales > 1 ? `${totales} de ${moneda(item.monto_por_cuota ?? item.importe, 'USD')}` : 'Una cuota';
            }},
            { key: 'comprobante', header: 'Factura', render: (item: Pago) => {
              const comp = item.comprobante_arca;
              if (!comp) return '—';
              if (comp.estado === 'emitido') {
                const pv = String(comp.punto_venta).padStart(4, '0');
                const nro = comp.numero_comprobante ? String(comp.numero_comprobante).padStart(8, '0') : '';
                return (
                  <Button size="sm" variant="ghost" onClick={() => setComprobanteSeleccionado({ pago: item })}>
                    <FileText aria-hidden="true" /> Factura C {pv}-{nro}
                  </Button>
                );
              }
              return <span className="text-muted-foreground">En proceso</span>;
            }},
          ]}
          data={(mostrarTodosPagos ? pagosUnificados : pagos).filter(item => {
            if (!mostrarTodosPagos) return true;
            const q = filtroHistorial.trim().toLowerCase();
            if (!q) return true;
            const est = estudios.find(e => Number(e.id_estudio) === Number(item.id_estudio));
            const nombre = est?.patologias?.join(', ') || '';
            return codigoEstudio(item.id_estudio).toLowerCase().includes(q) || nombre.toLowerCase().includes(q);
          })}
          keyExtractor={(item) => `${item.id_estudio}-${item.id_pago}`}
          emptyMessage="Todavía no hay pagos registrados"
        />
      </Card>

      <Card>
        <SectionHeader title="Si tu obra social rechaza la cobertura" />
        <p className="m-0 text-sm leading-relaxed">
          El reclamo lo hacés <strong>directamente ante tu obra social</strong>, sin intermediación del laboratorio. El turno se habilita
          recién cuando el laboratorio registre una nueva respuesta autorizada, o si pagás como particular.
        </p>
      </Card>

      {comprobanteSeleccionado && createPortal(
        <div id="comprobante-arca-print-sheet" style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }} onClick={() => setComprobanteSeleccionado(null)}>
          <div id="comprobante-arca-printable" role="dialog" aria-modal="true" aria-label="Factura C" className="tema-claro" style={{ background: 'var(--color-card-bg)', borderRadius: '8px', width: 'min(740px, 100%)', maxHeight: '92vh', overflowY: 'auto', padding: '24px', boxShadow: '0 8px 32px rgba(0,0,0,0.25)' }} onClick={e => e.stopPropagation()}>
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
              const pacienteNombre = comp?.receptor_nombre || user?.nombre_completo || 'Consumidor Final';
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
                          <td style={{ padding: '6px 0', fontSize: 'var(--text-xs)' }}>Servicios de análisis genético clínico - Estudio {codigoEstudio(pago.id_estudio)}</td>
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
                    <Button className="no-print" onClick={handleImprimirComprobante}>Imprimir o guardar PDF</Button>
                    <Button className="no-print" variant="primary" onClick={() => setComprobanteSeleccionado(null)}>Cerrar</Button>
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