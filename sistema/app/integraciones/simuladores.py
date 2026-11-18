"""Simuladores internos de sistemas sin módulo de la cátedra (docs/guias/integraciones.md §3).

Cada uno tiene protocolo e implementación simulada; no hay modo http (CT: el sistema real no está
disponible). Ningún simulador inventa rechazos, estados ni eventos que el nivel 0 deja abiertos:
- Ministerio de Salud (S16, V13, ESC-20 ep. 5–9; D-17): CSV del Sample set → Autorización en PDF.
  Rechazo, observaciones o plazos: zona gris 17. Intervención del Administrativo: P-23.
- Facility de secuenciación (S18, V15, R-05): datos crudos individuales por Estudio en texto ACTG.
  No emite la señal de recepción ni de inicio del procesamiento (P-03) ni informa muestras inutilizables (P-17).
- Bot de mensajería del laboratorio (S19, V09 pasos 3–6, ESC-18): transmite el Aviso de extracción.
  Formato, identificación y duplicados: P-16. No transporta mililitros (P-02).
- Pago particular (ESC-12): una única operación simulada, sin pasarela, sin cobertura parcial (P-06),
  sin devolución (D-16, P-10) ni aplicación de Cupón (P-07).
"""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from django.utils import timezone

from config.errores import ErrorDeDominio


# ---------------------------------------------------------------- Ministerio de Salud
@dataclass(frozen=True)
class AutorizacionMinisterio:
    referencia_sample_set: str
    pdf: bytes
    simulado: bool = True


class ClienteMinisterio(Protocol):
    def solicitar_autorizacion(self, *, referencia_sample_set: str, csv: str) -> AutorizacionMinisterio: ...


def _pdf_minimo(lineas: list[str]) -> bytes:
    """PDF 1.4 válido de una página con texto plano (sin dependencias externas)."""
    def esc(texto: str) -> str:
        # Una línea por string PDF; caracteres fuera de WinAnsi se reemplazan por «?» (no lanza 500).
        texto = texto.replace("\r", " ").replace("\n", " ").encode("latin-1", errors="replace").decode("latin-1")
        return texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    contenido = "BT /F1 12 Tf 50 780 Td 16 TL " + " ".join(f"({esc(l)}) '" for l in lineas) + " ET"
    objetos = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(contenido.encode('latin-1'))} >>\nstream\n{contenido}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    salida = b"%PDF-1.4\n"
    posiciones = []
    for numero, objeto in enumerate(objetos, start=1):
        posiciones.append(len(salida))
        salida += f"{numero} 0 obj\n{objeto}\nendobj\n".encode("latin-1")
    inicio_xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode("latin-1")
    salida += "".join(f"{p:010d} 00000 n \n" for p in posiciones).encode("latin-1")
    salida += (f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n"
               ).encode("latin-1")
    return salida


class SimuladorMinisterio:
    def solicitar_autorizacion(self, *, referencia_sample_set: str, csv: str) -> AutorizacionMinisterio:
        if not referencia_sample_set or not csv.strip():
            raise ErrorDeDominio("El Ministerio requiere el CSV del Sample set.")
        huella = hashlib.sha256(csv.encode("utf-8")).hexdigest()[:16]
        pdf = _pdf_minimo([
            "AUTORIZACION DEL MINISTERIO DE SALUD - SIMULADA",
            f"Sample set: {referencia_sample_set}",
            f"Huella del CSV recibido: {huella}",
            f"Emitida: {timezone.now():%Y-%m-%d %H:%M}",
            "Documento generado por un simulador interno; no tiene validez.",
        ])
        return AutorizacionMinisterio(referencia_sample_set=referencia_sample_set, pdf=pdf)


# ---------------------------------------------------------------- Facility de secuenciación
@dataclass(frozen=True)
class DatosCrudos:
    """Datos crudos individuales por Estudio (R-05). Formato final, tamaño y retención: zona gris 19."""

    referencia_estudio: str
    contenido_actg: str
    simulado: bool = True


class ClienteFacility(Protocol):
    def entregar_datos_crudos(self, *, referencia_estudio: str) -> DatosCrudos: ...


class SimuladorFacility:
    largo_secuencia = 240     # CT: tamaño arbitrario de demostración

    def entregar_datos_crudos(self, *, referencia_estudio: str) -> DatosCrudos:
        if not referencia_estudio:
            raise ErrorDeDominio("Falta la referencia del Estudio.")
        bases = "ACTG"
        semilla = hashlib.sha256(f"facility:{referencia_estudio}".encode("utf-8")).digest()
        secuencia = []
        while len(secuencia) < self.largo_secuencia:
            semilla = hashlib.sha256(semilla).digest()
            secuencia.extend(bases[b % 4] for b in semilla)
        texto = "".join(secuencia[:self.largo_secuencia])
        lineas = [texto[i:i + 60] for i in range(0, len(texto), 60)]
        return DatosCrudos(referencia_estudio=referencia_estudio,
                           contenido_actg=f">SIMULADO estudio={referencia_estudio}\n" + "\n".join(lineas) + "\n")


# ---------------------------------------------------------------- Bot de mensajería del laboratorio
@dataclass(frozen=True)
class AvisoExtraccion:
    """Aviso de muestra lista para retirar transmitido por el Bot (V09 pasos 3–4). Formato: P-16."""

    referencia_muestra: str
    recibido_en: str
    simulado: bool = True


class ClienteBotMensajeria(Protocol):
    def transmitir_aviso_extraccion(self, *, referencia_muestra: str) -> AvisoExtraccion: ...


class SimuladorBotMensajeria:
    def transmitir_aviso_extraccion(self, *, referencia_muestra: str) -> AvisoExtraccion:
        if not referencia_muestra:
            raise ErrorDeDominio("Falta la referencia de la Muestra.")
        return AvisoExtraccion(referencia_muestra=referencia_muestra, recibido_en=timezone.now().isoformat())


# ---------------------------------------------------------------- Pago particular simulado
@dataclass(frozen=True)
class OperacionPago:
    """Una sola operación por Pago (ESC-12). El registro financiero lo hace el core (O26)."""

    id_operacion: str
    importe: Decimal
    referencia: str
    simulado: bool = True


class ClientePago(Protocol):
    def registrar_pago(self, *, importe: Decimal, referencia: str) -> OperacionPago: ...


class SimuladorPago:
    def registrar_pago(self, *, importe: Decimal, referencia: str) -> OperacionPago:
        importe = Decimal(importe)
        if importe <= 0:
            raise ErrorDeDominio("El importe del Pago debe ser positivo.")
        if not referencia:
            raise ErrorDeDominio("Falta la referencia del Pago.")
        return OperacionPago(id_operacion=f"PAGO-SIM-{uuid.uuid4()}", importe=importe, referencia=referencia)
