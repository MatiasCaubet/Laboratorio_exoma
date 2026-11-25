import os
import base64
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Protocol
from datetime import datetime, date, timezone, timedelta
from decimal import Decimal
import httpx
from django.db import transaction
from django.conf import settings
from .models import Pago, ComprobanteARCA
from pacientes.models import Paciente
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.serialization import pkcs7

@dataclass
class FacturaResultado:
    cae: str
    vto_cae: str
    numero_comprobante: str
    pdf_base64: str = None

class FacturacionARCA(Protocol):
    def emitir_factura(self, pago, paciente, estudio) -> FacturaResultado: ...

class StubFacturacionARCA:
    def emitir_factura(self, pago, paciente, estudio) -> FacturaResultado:
        return FacturaResultado(cae='12345678901234', vto_cae='2030-01-01', numero_comprobante='0001', pdf_base64=None)

class HttpFacturacionARCA:
    """
    Cliente real para ARCA/AFIP WSAA + WSFEv1 (Homologación).
    - WSAA: LoginCms para obtener Token y Sign (TRA firmado como CMS/PKCS#7)
    - WSFEv1: FECompUltimoAutorizado + FECAESolicitar (Concepto=2 Servicios)
    """
    def __init__(self):
        self.cuit = os.getenv('ARCA_CUIT')
        self.cert_path = os.getenv('ARCA_CERT')
        self.key_path = os.getenv('ARCA_KEY')
        self.punto_venta = int(os.getenv('ARCA_PUNTO_VENTA', '1'))
        self.cbte_tipo = int(os.getenv('ARCA_CBTE_TIPO', '11'))  # 11 = Factura C
        self.url_homologacion = os.getenv('ARCA_HOMOLOGACION_URL', 'https://wswhomo.afip.gov.ar/wsfev1/service.asmx')
        self.wsaa_url = 'https://wswhomo.afip.gov.ar/wsaa/services/LoginCms'
        self._token = None
        self._sign = None
        self._ta_expiration = None

    # ==================== WSAA LoginCms ====================

    def _generar_tra(self, service: str = 'wsfe') -> str:
        """
        Genera el LoginTicketRequest (TRA) XML según especificación ARCA.
        """
        now = datetime.now(timezone.utc)
        unique_id = int(now.timestamp())
        generation_time = (now.replace(microsecond=0)).isoformat().replace('+00:00', '-03:00')
        expiration_time = (now.replace(microsecond=0) + timedelta(hours=1)).isoformat().replace('+00:00', '-03:00')

        tra = ET.Element('loginTicketRequest', version='1.0')
        header = ET.SubElement(tra, 'header')
        ET.SubElement(header, 'uniqueId').text = str(unique_id)
        ET.SubElement(header, 'generationTime').text = generation_time
        ET.SubElement(header, 'expirationTime').text = expiration_time
        ET.SubElement(tra, 'service').text = service

        return ET.tostring(tra, encoding='utf-8', xml_declaration=True).decode('utf-8')

    def _firmar_cms(self, tra_xml: str) -> str:
        """
        Firma el TRA como CMS/PKCS#7 SignedData (detached=False, incluir cert en CMS)
        usando cryptography.hazmat.primitives.serialization.pkcs7.PKCS7SignatureBuilder.
        Retorna el CMS en base64 listo para enviar a WSAA LoginCms.
        """
        from cryptography.hazmat.primitives.serialization import pkcs7

        with open(self.cert_path, 'rb') as f:
            cert = x509.load_pem_x509_certificate(f.read())
        with open(self.key_path, 'rb') as f:
            key = serialization.load_pem_private_key(f.read(), password=None)

        # Construir CMS SignedData usando PKCS7SignatureBuilder
        # - data: TRA XML a firmar
        # - signers: lista con (cert, key, hash_algorithm)
        # - additional_certs: lista de certificados adicionales (None = solo el firmante)
        # - detached: False para incluir el contenido en el CMS
        builder = pkcs7.PKCS7SignatureBuilder().set_data(
            tra_xml.encode('utf-8')
        ).add_signer(cert, key, hashes.SHA1())  # ARCA usa SHA1+RSA para WSAA

        # Firmar y obtener CMS en formato DER
        cms_der = builder.sign(serialization.Encoding.DER)

        # Convertir a base64 (WSAA espera base64 del DER)
        return base64.b64encode(cms_der).decode('ascii')

    def _obtener_token_sign(self) -> tuple[str, str]:
        """
        Obtiene Token y Sign del WSAA usando LoginCms.
        Cachea mientras no expire (expirationTime del TA).
        """
        if self._token and self._sign and self._ta_expiration:
            if datetime.now(timezone.utc) < self._ta_expiration:
                return self._token, self._sign

        tra_xml = self._generar_tra('wsfe')
        cms_b64 = self._firmar_cms(tra_xml)

        # SOAP envelope para LoginCms
        soap_env = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ser="https://wsaa.afip.gov.ar/ws/services/LoginCms">
   <soapenv:Header/>
   <soapenv:Body>
      <ser:loginCms>
         <ser:in0>{cms_b64}</ser:in0>
      </ser:loginCms>
   </soapenv:Body>
</soapenv:Envelope>"""

        headers = {'Content-Type': 'text/xml; charset=utf-8', 'SOAPAction': ''}
        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(self.wsaa_url, content=soap_env, headers=headers)
                resp.raise_for_status()
        except httpx.HTTPError as e:
            raise RuntimeError(f'Error conectando a WSAA: {e}') from e

        # Parsear respuesta SOAP
        root = ET.fromstring(resp.content)
        # Namespace handling
        ns = {'ns': 'https://wsaa.afip.gov.ar/ws/services/LoginCms'}
        login_cms_return = root.find('.//ns:loginCmsReturn', ns) or root.find('.//loginCmsReturn')
        if login_cms_return is None or not login_cms_return.text:
            # Verificar fault
            fault = root.find('.//faultstring') or root.find('.//Fault/faultstring')
            raise RuntimeError(f'WSAA error: {fault.text if fault is not None else "Sin respuesta"}')

        # loginCmsReturn contiene el LoginTicketResponse XML en base64? No, según especificación WSAA
        # el response es XML directo (no base64). Ver manual: loginCms devuelve string con XML.
        ta_xml = login_cms_return.text

        ta_root = ET.fromstring(ta_xml)
        token_elem = ta_root.find('.//token')
        sign_elem = ta_root.find('.//sign')
        expiration_elem = ta_root.find('.//expirationTime')

        if token_elem is None or sign_elem is None:
            raise RuntimeError('WSAA response sin token/sign')

        self._token = token_elem.text
        self._sign = sign_elem.text

        if expiration_elem is not None and expiration_elem.text:
            try:
                # Formato: 2019-09-27T23:22:03.231-03:00
                exp_str = expiration_elem.text.replace('Z', '+00:00')
                self._ta_expiration = datetime.fromisoformat(exp_str)
            except ValueError:
                self._ta_expiration = datetime.now(timezone.utc) + timedelta(hours=10)
        else:
            self._ta_expiration = datetime.now(timezone.utc) + timedelta(hours=10)

        return self._token, self._sign

    # ==================== WSFEv1 SOAP Helpers ====================

    def _soap_call(self, method: str, body_xml: str) -> ET.Element:
        """
        Realiza llamada SOAP a WSFEv1 y retorna el ElementTree de la respuesta.
        """
        token, sign = self._obtener_token_sign()

        soap_env = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ar="http://ar.gov.afip.dif.FEV1/">
   <soapenv:Header/>
   <soapenv:Body>
      <ar:{method}>
         <ar:Auth>
            <ar:Token>{token}</ar:Token>
            <ar:Sign>{sign}</ar:Sign>
            <ar:Cuit>{self.cuit}</ar:Cuit>
         </ar:Auth>
         {body_xml}
      </ar:{method}>
   </soapenv:Body>
</soapenv:Envelope>"""

        headers = {'Content-Type': 'text/xml; charset=utf-8', 'SOAPAction': ''}
        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(self.url_homologacion, content=soap_env, headers=headers)
                resp.raise_for_status()
        except httpx.HTTPError as e:
            raise RuntimeError(f'Error conectando a WSFEv1: {e}') from e

        root = ET.fromstring(resp.content)
        # Verificar SOAP Fault
        fault = root.find('.//faultstring') or root.find('.//Fault/faultstring')
        if fault is not None and fault.text:
            raise RuntimeError(f'WSFEv1 SOAP Fault: {fault.text}')

        return root

    def _get_ultimo_autorizado(self) -> int:
        """
        FECompUltimoAutorizado: obtiene el último comprobante autorizado para el tipo y punto de venta.
        Retorna el número (CbteNro) o 0 si no hay ninguno.
        """
        body = f"""
         <ar:PtoVta>{self.punto_venta}</ar:PtoVta>
         <ar:CbteTipo>{self.cbte_tipo}</ar:CbteTipo>"""
        root = self._soap_call('FECompUltimoAutorizado', body)

        # Respuesta: FECompUltimoAutorizadoResult/CbteNro
        cbte_nro_elem = root.find('.//CbteNro')
        if cbte_nro_elem is not None and cbte_nro_elem.text:
            return int(cbte_nro_elem.text)
        return 0

    def _emitir_factura_wsfev1(self, pago, paciente, estudio, proximo_nro: int) -> dict:
        """
        FECAESolicitar con Concepto=2 (Servicios), CbteTipo=11 (Factura C), MonId=PES, MonCotiz=1.
        Retorna dict con CAE, CAEFchVto, CbteNro, etc.
        """
        # Datos del comprobante
        importe_total = float(pago.importe)
        importe_neto = importe_total  # Factura C: neto = total (sin IVA discriminado en este caso simplificado)
        hoy = date.today()
        fch_serv_desde = hoy.strftime('%Y%m%d')
        fch_serv_hasta = hoy.strftime('%Y%m%d')
        fch_vto_pago = hoy.strftime('%Y%m%d')
        cbte_fch = hoy.strftime('%Y%m%d')

        # DocTipo: 80 = CUIT, 96 = DNI, 99 = Consumidor Final
        # Paciente -> id_usuario (Usuario) -> id_persona (Persona) -> dni
        doc_tipo = 99  # Consumidor Final por defecto
        doc_nro = 0
        if paciente:
            # Intentar obtener documento desde Persona
            try:
                persona = paciente.id_usuario.id_persona
                dni_raw = (getattr(persona, 'dni', None) or '').strip()
                dni_digits = ''.join(c for c in dni_raw if c.isdigit())
                if dni_digits:
                    if len(dni_digits) == 11:
                        doc_tipo = 80  # CUIT
                        doc_nro = int(dni_digits)
                    elif len(dni_digits) == 8:
                        doc_tipo = 96  # DNI
                        doc_nro = int(dni_digits)
                    else:
                        doc_tipo = 99
                        doc_nro = 0
            except Exception:
                pass
        if doc_nro == 0:
            doc_nro = 99999999  # Consumidor final genérico

        body = f"""
         <ar:FeCAEReq>
            <ar:FeCabReq>
               <ar:CantReg>1</ar:CantReg>
               <ar:PtoVta>{self.punto_venta}</ar:PtoVta>
               <ar:CbteTipo>{self.cbte_tipo}</ar:CbteTipo>
            </ar:FeCabReq>
            <ar:FeDetReq>
               <ar:FECAEDetRequest>
                  <ar:Concepto>2</ar:Concepto>
                  <ar:DocTipo>{doc_tipo}</ar:DocTipo>
                  <ar:DocNro>{doc_nro}</ar:DocNro>
                  <ar:CbteDesde>{proximo_nro}</ar:CbteDesde>
                  <ar:CbteHasta>{proximo_nro}</ar:CbteHasta>
                  <ar:CbteFch>{cbte_fch}</ar:CbteFch>
                  <ar:ImpTotal>{importe_total:.2f}</ar:ImpTotal>
                  <ar:ImpTotConc>0</ar:ImpTotConc>
                  <ar:ImpNeto>{importe_neto:.2f}</ar:ImpNeto>
                  <ar:ImpOpEx>0</ar:ImpOpEx>
                  <ar:ImpTrib>0</ar:ImpTrib>
                  <ar:ImpIVA>0</ar:ImpIVA>
                  <ar:FchServDesde>{fch_serv_desde}</ar:FchServDesde>
                  <ar:FchServHasta>{fch_serv_hasta}</ar:FchServHasta>
                  <ar:FchVtoPago>{fch_vto_pago}</ar:FchVtoPago>
                  <ar:MonId>PES</ar:MonId>
                  <ar:MonCotiz>1</ar:MonCotiz>
               </ar:FECAEDetRequest>
            </ar:FeDetReq>
         </ar:FeCAEReq>"""

        root = self._soap_call('FECAESolicitar', body)

        # Parsear respuesta
        # FECAESolicitarResult/FeDetResp/FECAEDetResponse
        det_resp = root.find('.//FECAEDetResponse')
        if det_resp is None:
            # Verificar errores/observaciones en FeCabResp
            resultado = root.find('.//Resultado')
            if resultado is not None and resultado.text == 'R':
                obs = root.find('.//Observaciones')
                msg = obs.find('.//Msg').text if obs is not None else 'Rechazado por ARCA'
                raise RuntimeError(f'ARCA rechazó la factura: {msg}')
            raise RuntimeError('Respuesta ARCA sin detalle de comprobante')

        cae = det_resp.find('CAE')
        cae_fch_vto = det_resp.find('CAEFchVto')
        cbte_nro = det_resp.find('CbteDesde')  # En response es CbteDesde/CbteHasta
        resultado = det_resp.find('Resultado')
        observaciones = det_resp.find('.//Observaciones')

        if cae is None or not cae.text:
            msg = observaciones.find('.//Msg').text if observaciones is not None else 'Sin CAE en respuesta'
            raise RuntimeError(f'ARCA no asignó CAE: {msg}')

        if resultado is not None and resultado.text == 'R':
            msg = observaciones.find('.//Msg').text if observaciones is not None else 'Rechazado'
            raise RuntimeError(f'ARCA rechazó: {msg}')

        return {
            'cae': cae.text,
            'vto_cae': cae_fch_vto.text if cae_fch_vto is not None else '',
            'numero_comprobante': cbte_nro.text if cbte_nro is not None else str(proximo_nro),
        }

    # ==================== API Principal ====================

    def emitir_factura(self, pago, paciente, estudio) -> FacturaResultado:
        """
        Flujo completo:
        1. WSAA LoginCms -> Token, Sign
        2. FECompUltimoAutorizado -> próximo número
        3. FECAESolicitar Concepto=2, CbteTipo, DocTipo, FchServDesde/Hasta, FchVtoPago, MonId=PES
        4. Retorna FacturaResultado con CAE, vencimiento, número
        """
        # 1. Token/Sign (cacheado)
        self._obtener_token_sign()

        # 2. Último autorizado
        ultimo = self._get_ultimo_autorizado()
        proximo = ultimo + 1

        # 3. Emitir factura
        resultado = self._emitir_factura_wsfev1(pago, paciente, estudio, proximo)

        # 4. Convertir vto_cae string (YYYYMMDD) a string YYYY-MM-DD para FacturaResultado
        vto_str = resultado['vto_cae']
        if len(vto_str) == 8:
            vto_formatted = f"{vto_str[:4]}-{vto_str[4:6]}-{vto_str[6:8]}"
        else:
            vto_formatted = vto_str

        return FacturaResultado(
            cae=resultado['cae'],
            vto_cae=vto_formatted,
            numero_comprobante=resultado['numero_comprobante'],
            pdf_base64=None
        )


def importe_cobrado_usd(pago: Pago) -> Decimal:
    """Importe efectivamente cobrado: el bruto del Pago menos el descuento del Cupón aplicado (ESC-60)."""
    importe = Decimal(pago.importe)
    if pago.id_cupon_id:
        porcentaje = Decimal(pago.id_cupon.porcentaje_descuento)
        importe = (importe * (Decimal("1") - porcentaje / Decimal("100"))).quantize(Decimal("0.01"))
    return importe


def obtener_facturador_arca():
    modo = os.getenv('ARCA_MODO', 'stub')
    if modo == 'homologacion':
        return HttpFacturacionARCA()
    return StubFacturacionARCA()


def emitir_comprobante_pago(pago: Pago) -> ComprobanteARCA:
    from django.utils import timezone
    with transaction.atomic():
        pago_locked = Pago.objects.select_for_update().get(pk=pago.pk)
        estudio = pago_locked.id_estudio
        # Idempotencia
        existing = ComprobanteARCA.objects.filter(pago=pago_locked).first()
        if existing and existing.estado == 'emitido':
            return existing

        # Calcular cotizacion
        try:
            tasa = Decimal(getattr(settings, 'MERCADOPAGO_USD_ARS_RATE', 1000))
        except Exception:
            tasa = Decimal('1000')
        if tasa <= 0:
            tasa = Decimal('1000')
        importe_cobrado = importe_cobrado_usd(pago_locked)
        importe_ars = (importe_cobrado * tasa).quantize(Decimal('0.01'))

        paciente = None
        try:
            paciente = Paciente.objects.select_related('id_usuario__id_persona').get(id_usuario=estudio.id_paciente.id_usuario)
        except Exception:
            pass

        # Fallback a stub si no hay certificados
        cert_path = os.getenv('ARCA_CERT')
        key_path = os.getenv('ARCA_KEY')
        modo = os.getenv('ARCA_MODO', 'stub')
        use_stub = (modo != 'homologacion') or not cert_path or not key_path or not os.path.exists(cert_path) or not os.path.exists(key_path)

        factura = None
        error_msg = ''
        estado = 'pendiente'
        numero_comprobante = None
        cae = ''
        vencimiento_cae = None

        try:
            facturador = obtener_facturador_arca()
            # Si usamos stub pero queremos mock correlativo
            if use_stub:
                # stub mock con correlativo
                # generar numero correlativo simple basado en max existente
                last = ComprobanteARCA.objects.filter(punto_venta=1).order_by('-numero_comprobante').first()
                next_num = (last.numero_comprobante or 0) + 1 if last and last.numero_comprobante else 1
                # retornar FacturaResultado mock
                class MockRes:
                    cae = f'{10000000000000 + next_num:014d}'
                    vto_cae = '2030-01-01'
                    numero_comprobante = str(next_num)
                factura = MockRes()
                numero_comprobante = int(factura.numero_comprobante)
                cae = factura.cae
                vencimiento_cae = date.fromisoformat(factura.vto_cae)
                estado = 'emitido'
            else:
                factura_res = facturador.emitir_factura(pago_locked, paciente, estudio)
                numero_comprobante = int(factura_res.numero_comprobante)
                cae = factura_res.cae
                vencimiento_cae = None
                try:
                    vencimiento_cae = date.fromisoformat(factura_res.vto_cae)
                except Exception:
                    vencimiento_cae = None
                estado = 'emitido'
        except Exception as e:
            error_msg = str(e)
            estado = 'pendiente_reintento'

        if existing:
            existing.estado = estado
            existing.importe_usd = importe_cobrado
            existing.cotizacion_usd = tasa
            existing.importe_ars = importe_ars
            existing.intento_enviado = timezone.now()
            existing.respuesta_raw = error_msg
            if estado == 'emitido':
                existing.numero_comprobante = numero_comprobante
                existing.cae = cae
                existing.vencimiento_cae = vencimiento_cae
            existing.save()
            return existing

        comprobante, created = ComprobanteARCA.objects.get_or_create(
            pago=pago_locked,
            defaults={
                'estudio': estudio,
                'tipo_comprobante': 11,
                'punto_venta': 1,
                'numero_comprobante': numero_comprobante,
                'cae': cae,
                'vencimiento_cae': vencimiento_cae,
                'importe_usd': importe_cobrado,
                'cotizacion_usd': tasa,
                'importe_ars': importe_ars,
                'estado': estado,
                'respuesta_raw': error_msg,
                'intento_enviado': timezone.now(),
            }
        )
        if not created and estado == 'emitido':
            comprobante.numero_comprobante = numero_comprobante
            comprobante.cae = cae
            comprobante.vencimiento_cae = vencimiento_cae
            comprobante.estado = estado
            comprobante.save()
        return comprobante

