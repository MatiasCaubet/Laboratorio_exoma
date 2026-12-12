class PermisoDenegado(Exception):
    status_code = 403


class TransicionInvalida(Exception):
    status_code = 409


class ErrorDeDominio(Exception):
    status_code = 400


class RecursoNoEncontrado(ErrorDeDominio):
    status_code = 404


class DatosInvalidos(ErrorDeDominio):
    """Entrada estructuralmente inválida detectada en el servicio (mismo código que la validación de Ninja).

    `campos` (opcional) asocia cada campo inválido con su mensaje, para que la SPA lo muestre junto a ese campo
    en vez de un solo mensaje general. El handler lo expone como `errores` junto al `detail` en texto.
    """

    status_code = 422

    def __init__(self, mensaje: str, *, campos: dict[str, str] | None = None):
        super().__init__(mensaje)
        self.campos = campos


class ConflictoDeDominio(ErrorDeDominio):
    """El recurso choca con otro (409). Fase 06: alta de Paciente con un DNI, correo o login que ya pertenece a una
    persona o cuenta que no es ese Paciente.

    El mensaje no debe revelar datos del recurso existente. Lo atiende el handler de ErrorDeDominio.
    """

    status_code = 409


class ErrorDeIntegracion(Exception):
    """Base de los errores de integraciones externas (fase 03; GenLab §5.2).

    `detalle_proveedor` conserva el mensaje del tercero solo para depuración controlada:
    no se devuelve al cliente HTTP porque puede contener datos del pedido.
    """

    status_code = 503
    mensaje_publico = "Servicio externo no disponible."

    def __init__(self, mensaje: str, *, servicio: str = "", http_status: int | None = None,
                 detalle_proveedor: str = ""):
        super().__init__(mensaje)
        self.servicio = servicio
        self.http_status = http_status
        self.detalle_proveedor = detalle_proveedor


class IntegracionNoDisponible(ErrorDeIntegracion):
    """Red, timeout, 5xx, 429, credenciales inválidas o configuración faltante."""

    status_code = 503


class IntegracionRechazada(ErrorDeIntegracion):
    """El proveedor rechazó la solicitud (4xx distinto de 401/403/429)."""

    status_code = 502
    mensaje_publico = "El servicio externo rechazó la solicitud."
