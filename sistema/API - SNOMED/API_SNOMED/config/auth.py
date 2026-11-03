import hmac

from django.conf import settings
from ninja.security import APIKeyHeader


class ApiKeyAuth(APIKeyHeader):
    param_name = "X-API-Key"

    def authenticate(self, request, key):
        if not key:  # sin encabezado: 401, no un error al codificar None
            return None
        recibida = key.encode()
        cliente = None
        for nombre, clave in settings.SNOMED_API_KEYS.items():
            # Comparación en tiempo constante; se recorren todas para no filtrar información.
            if hmac.compare_digest(recibida, clave.encode()):
                cliente = nombre
        if cliente:
            request.cliente_api = cliente  # sirve para registrar quién consulta, sin guardar la clave
        return cliente