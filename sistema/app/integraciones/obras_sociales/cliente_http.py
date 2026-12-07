"""Cliente HTTP del Módulo de obras sociales (GenLab §10).

Header `x-api-key` (clave del grupo, GenLab §10.1). Operaciones: POST /solicitudes (crear),
POST a URLs de simulación (autorizar/rechazar), POST /solicitudes/{id}/demanda (PDF multipart).
Validar el PDF (hasta 5 MB) antes de enviarlo (GenLab §10.7).
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

import httpx

from config.errores import (ConflictoDeDominio, DatosInvalidos, ErrorDeDominio,
                            IntegracionNoDisponible, RecursoNoEncontrado)
from integraciones.base import ClienteHttpBase

from .protocolo import (POR_PAGINA_MAXIMO, PDF_TAMANIO_MAXIMO, ObraSocialCatalogo,
                        PaginaObrasSociales, ResultadoAutorizacion, ResultadoDemanda,
                        ResultadoRechazo, SolicitudExterna)

ESTADOS_NEGOCIO = (400, 401, 403, 404, 409, 422)


def _decimal(valor) -> Decimal | None:
    try:
        return None if valor is None else Decimal(str(valor))
    except InvalidOperation:
        return None


def _entero(valor) -> int | None:
    return valor if isinstance(valor, int) else None


def _mensaje(respuesta: httpx.Response, por_defecto: str) -> str:
    try:
        cuerpo = respuesta.json()
    except ValueError:
        return por_defecto
    if not isinstance(cuerpo, dict):
        return por_defecto
    base = None
    for clave in ("message", "mensaje", "detail"):
        valor = cuerpo.get(clave)
        if isinstance(valor, str) and valor.strip():
            base = valor.strip()
            break
    error = cuerpo.get("error")
    if base is None:
        if isinstance(error, str) and error.strip():
            base = error.strip()
        elif isinstance(error, dict):
            texto = error.get("mensaje")
            if isinstance(texto, str) and texto.strip():
                base = texto.strip()
    detalle = error.get("detalle") if isinstance(error, dict) else None
    campos = detalle.get("campos") if isinstance(detalle, dict) else None
    partes = []
    if isinstance(campos, list):
        for c in campos:
            if isinstance(c, dict):
                nombre = c.get("campo") or "campo"
                problema = c.get("problema")
                partes.append(f"{nombre}: {problema}" if problema else str(nombre))
    if base and partes:
        return f"{base}: " + "; ".join(partes)
    if partes:
        return "; ".join(partes)
    return base or por_defecto


def _mapear_error(respuesta: httpx.Response, servicio: str) -> ErrorDeDominio:
    """Traduce códigos de negocio del módulo a excepciones del core (config/errores.py)."""
    codigo = respuesta.status_code
    mensaje = _mensaje(respuesta, "El módulo de obras sociales rechazó la operación.")
    if codigo == 400:
        return DatosInvalidos(mensaje)
    if codigo == 404:
        return RecursoNoEncontrado(mensaje)
    if codigo == 409:
        return ConflictoDeDominio(mensaje)
    if codigo == 422:
        return DatosInvalidos(mensaje)
    return ErrorDeDominio(mensaje)


class ClienteHttpObrasSociales(ClienteHttpBase):
    servicio = "Obras sociales"

    def encabezados(self) -> dict[str, str]:
        return {"x-api-key": self.configuracion.clave}

    def _cliente(self) -> httpx.Client:
        """Cliente HTTP sin seguir redirecciones: el x-api-key solo viaja en la request
        original, nunca en una redirección a otro host."""
        return httpx.Client(timeout=self.configuracion.timeout, transport=self._transport,
                            headers=self.encabezados(), follow_redirects=False)

    def _validar_url_mismo_host(self, url: str) -> None:
        """Valida que la URL de simulación pertenezca al mismo host (netloc: esquema+host+puerto)
        que la base_url configurada; de lo contrario no se envía la petición (ni el x-api-key)."""
        netloc_configurado = urlparse(self.configuracion.url).netloc
        netloc_url = urlparse(url).netloc
        if netloc_configurado and netloc_url and netloc_configurado != netloc_url:
            raise IntegracionNoDisponible(
                f"La URL de simulación {url} no pertenece al host configurado {self.configuracion.url}.",
                servicio=self.servicio,
            )

    def listar_obras_sociales(self, *, buscar: str | None = None, pagina: int = 1,
                              por_pagina: int = 20) -> PaginaObrasSociales:
        self.configuracion.requerir("url", "clave")
        params: dict = {"pagina": pagina, "por_pagina": max(1, min(por_pagina, POR_PAGINA_MAXIMO))}
        if buscar:
            params["buscar"] = buscar
        respuesta = self.solicitar("GET", f"{self.configuracion.url}/obras-sociales", lectura=True,
                                   params=params, estados_validos=(200,))
        cuerpo = self.json(respuesta)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        obras = [
            ObraSocialCatalogo(id=str(i["id"]), rnos_codigo=i.get("rnos_codigo"), nombre=str(i["nombre"]),
                               sigla=i.get("sigla"),
                               porcentaje_cobertura_informado=_decimal(i.get("porcentaje_cobertura")))
            for i in (cuerpo.get("datos") or []) if isinstance(i, dict) and i.get("id") and i.get("nombre")
        ]
        return PaginaObrasSociales(
            obras_sociales=obras, pagina=_entero(cuerpo.get("pagina")) or pagina,
            por_pagina=_entero(cuerpo.get("por_pagina")) or params["por_pagina"],
            total=_entero(cuerpo.get("total")), total_paginas=_entero(cuerpo.get("total_paginas")),
        )

    def crear_solicitud(self, *, obra_social_id: str, paciente_nombre: str,
                        fecha: str, referencia_externa: str | None) -> SolicitudExterna:
        self.configuracion.requerir("url", "clave")
        cuerpo = {"obra_social_id": obra_social_id, "paciente_nombre": paciente_nombre,
                  "fecha": fecha, "referencia_externa": referencia_externa}
        respuesta = self.solicitar("POST", f"{self.configuracion.url}/solicitudes",
                                   json=cuerpo, estados_validos=(201, *ESTADOS_NEGOCIO))
        if respuesta.status_code == 201:
            data = self.json(respuesta)
            return self._solicitud_desde_respuesta(data)
        raise _mapear_error(respuesta, self.servicio)

    def autorizar_solicitud(self, *, url_autorizar: str, porcentaje: int | None = None) -> ResultadoAutorizacion:
        self.configuracion.requerir("url", "clave")
        self._validar_url_mismo_host(url_autorizar)
        cuerpo = {"porcentaje": porcentaje} if porcentaje is not None else None
        # La URL de simulación ya es absoluta (devuelta por crear_solicitud).
        respuesta = self.solicitar("POST", url_autorizar, json=cuerpo, estados_validos=(200, *ESTADOS_NEGOCIO))
        if respuesta.status_code == 200:
            data = self.json(respuesta)
            return ResultadoAutorizacion(
                porcentaje_cobertura=_entero(data.get("porcentaje_cobertura")),
                estado=str(data.get("estado", "autorizada")),
            )
        raise _mapear_error(respuesta, self.servicio)

    def rechazar_solicitud(self, *, url_rechazar: str, motivo: str) -> ResultadoRechazo:
        self.configuracion.requerir("url", "clave")
        self._validar_url_mismo_host(url_rechazar)
        respuesta = self.solicitar("POST", url_rechazar, json={"motivo": motivo},
                                   estados_validos=(200, *ESTADOS_NEGOCIO))
        if respuesta.status_code == 200:
            data = self.json(respuesta)
            return ResultadoRechazo(
                motivo=data.get("motivo_rechazo") or motivo,
                estado=str(data.get("estado", "rechazada")),
            )
        raise _mapear_error(respuesta, self.servicio)

    def presentar_demanda_con_pdf(self, *, id_solicitud: str, pdf_bytes: bytes,
                                  nombre_archivo: str) -> ResultadoDemanda:
        self.configuracion.requerir("url", "clave")
        # Validar PDF localmente antes de enviar (GenLab §10.7): tipo y tamaño.
        if not nombre_archivo.lower().endswith(".pdf"):
            raise ErrorDeDominio("El archivo de demanda debe ser un PDF (.pdf).")
        if not pdf_bytes.startswith(b"%PDF-"):
            raise ErrorDeDominio("El contenido no es un PDF válido (debe comenzar con %PDF-).")
        if len(pdf_bytes) > PDF_TAMANIO_MAXIMO:
            raise ErrorDeDominio("El PDF de la demanda supera los 5 MB.")
        archivos = {"archivo": (nombre_archivo, pdf_bytes, "application/pdf")}
        respuesta = self.solicitar("POST", f"{self.configuracion.url}/solicitudes/{id_solicitud}/demanda",
                                   files=archivos, estados_validos=(201, *ESTADOS_NEGOCIO))
        if respuesta.status_code == 201:
            data = self.json(respuesta)
            return ResultadoDemanda(
                id_demanda=data.get("id_demanda") or data.get("id"),
                estado=str(data.get("estado", "demanda_en_curso")),
                demandas_presentadas=_entero(data.get("demandas_presentadas")) or 0,
            )
        raise _mapear_error(respuesta, self.servicio)

    def _solicitud_desde_respuesta(self, data: dict) -> SolicitudExterna:
        urls = data.get("urls_simulacion") or {}
        return SolicitudExterna(
            id=str(data.get("id")),
            estado=str(data.get("estado", "pendiente")),
            urls_simulacion={"autorizar": str(urls.get("autorizar", "")),
                             "rechazar": str(urls.get("rechazar", ""))},
            paciente_nombre=str(data.get("paciente_nombre", "")),
            fecha=str(data.get("fecha", "")),
            referencia_externa=data.get("referencia_externa"),
            obra_social=data.get("obra_social") if isinstance(data.get("obra_social"), dict) else None,
        )
