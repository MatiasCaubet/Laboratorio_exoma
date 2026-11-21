import os
from dataclasses import dataclass
from typing import Protocol
import httpx
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes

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
    def __init__(self):
        self.cuit = os.getenv('ARCA_CUIT')
        self.cert_path = os.getenv('ARCA_CERT')
        self.key_path = os.getenv('ARCA_KEY')
        self.url_homologacion = os.getenv('ARCA_HOMOLOGACION_URL', 'https://wswhomo.afip.gov.ar/wsfev1/service.asmx')
        self.wsaa_url = 'https://wswhomo.afip.gov.ar/wsaa/services/LoginCms'

    def _obtener_tra_ta(self):
        # WSAA LoginCms: genera TRA firmado con cert y clave, consulta TA
        # Implementación completa requiere construcción de CMS/PKCS7; aquí stub de estructura
        with open(self.cert_path, 'rb') as f:
            cert = x509.load_pem_x509_certificate(f.read())
        with open(self.key_path, 'rb') as f:
            key = serialization.load_pem_private_key(f.read(), password=None)
        # En producción: crear TRA XML, firmar con key, enviar a WSAA vía httpx.post
        # Respuesta contiene Token y Sign
        raise NotImplementedError('WSAA real requiere construcción CMS; usar stub en tests')

    def emitir_factura(self, pago, paciente, estudio) -> FacturaResultado:
        # Flujo real:
        # 1. WSAA LoginCms -> Token, Sign
        # 2. FECompUltimoAutorizado para obtener próximo número
        # 3. FECAESolicitar con Concepto=2, CbteTipo=11, DocTipo=96/80, FchServDesde/Hasta, FchVtoPago
        # 4. Persistir FacturaEmitida
        token = self._obtener_tra_ta()
        # Llamar WSFEv1 via httpx POST SOAP
        # Simplificado:
        raise NotImplementedError('Cliente ARCA real no implementado en entorno de desarrollo')

def obtener_facturador_arca():
    modo = os.getenv('ARCA_MODO', 'stub')
    if modo == 'homologacion':
        return HttpFacturacionARCA()
    return StubFacturacionARCA()
