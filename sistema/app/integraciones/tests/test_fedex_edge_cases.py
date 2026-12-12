"""Tests edge cases para integración FedEx."""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from httpx import Response, Request
from config.errores import IntegracionNoDisponible, IntegracionRechazada
from integraciones.fedex.cliente_http import ClienteHttpFedex
from integraciones.fedex.protocolo import RetiroProgramado, EstadoRetiro


class TestFedExEdgeCases:
    """Tests edge cases para cliente FedEx HTTP."""

    def test_programar_retiro_url_no_https(self):
        """Verifica rechazo de URL no HTTPS."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"
        cliente.configuracion.extras = {"USER": "u", "PASSWORD": "p"}

        retiro = RetiroProgramado(
            id="R-1",
            lugar="LP",
            fecha_programada=datetime.now(timezone.utc),
            url_seguimiento="http://fedex.invalid/retiros/1",  # HTTP no HTTPS
        )

        with patch.object(cliente, 'solicitar', return_value=MagicMock(json=lambda: {"retiro": {"id": "R-1", "url_seguimiento": "http://fedex.invalid/retiros/1"}})):
            with pytest.raises(Exception) as exc_info:
                cliente.programar_retiro(lugar="LP", fecha_programada=datetime.now(timezone.utc))
            
            assert "inválida" in str(exc_info.value).lower() or "https" in str(exc_info.value).lower()

    def test_consultar_estado_uuid_invalido(self):
        """Verifica rechazo de UUID inválido."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"

        with pytest.raises(Exception) as exc_info:
            cliente.consultar_estado("uuid-invalido")
        
        assert "inválido" in str(exc_info.value).lower()

    def test_consultar_estado_200_ok(self):
        """Verifica respuesta exitosa."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "R-1", "estado": "RETIRADO", "fecha_programada": "2026-12-11T10:00:00"}

        with patch.object(cliente, 'solicitar', return_value=mock_response):
            resultado = cliente.consultar_estado("R-123")
            assert isinstance(resultado, EstadoRetiro)
            assert resultado.estado == "RETIRADO"

    def test_consultar_estado_404(self):
        """Verifica manejo 404."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"

        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch.object(cliente, 'solicitar', return_value=mock_response):
            with pytest.raises(Exception) as exc_info:
                cliente.consultar_estado("R-999")
            assert "no disponible" in str(exc_info.value).lower() or "404" in str(exc_info.value)

    def test_consultar_estado_401_credenciales(self):
        """Verifica manejo 401 credenciales inválidas."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"

        mock_response = MagicMock()
        mock_response.status_code = 401

        with patch.object(cliente, 'solicitar', return_value=mock_response):
            with pytest.raises(Exception) as exc_info:
                cliente.consultar_estado("R-1")
            assert "credenciales" in str(exc_info.value).lower() or "401" in str(exc_info.value)

    def test_programar_retiro_fecha_pasada(self):
        """Verifica rechazo de fecha pasada."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"
        cliente.configuracion.extras = {"USER": "u", "PASSWORD": "p"}

        fecha_pasada = datetime.now(timezone.utc) - timedelta(hours=1)

        with pytest.raises(Exception) as exc_info:
            cliente.programar_retiro(lugar="LP", fecha_programada=datetime.now(timezone.utc) - timedelta(hours=1))
        assert "futura" in str(exc_info.value).lower() or "pasada" in str(exc_info.value).lower()

    def test_programar_retiro_franja_invalida(self):
        """Verifica rechazo fuera de franja 9-18."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"
        cliente.configuracion.extras = {"USER": "u", "PASSWORD": "p"}

        # 20:00 (fuera de 9-18)
        fecha_fuera = datetime.now(timezone.utc).replace(hour=20, minute=0, second=0, microsecond=0)

        with pytest.raises(Exception) as exc_info:
            cliente.programar_retiro(lugar="LP", fecha_programada=fecha_fuera)
        assert "9" in str(exc_info.value) and "18" in str(exc_info.value)

    def test_consultar_estado_uuid_invalido_formato(self):
        """Verifica validación de formato UUID."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"

        with pytest.raises(Exception):
            cliente.consultar_estado("no-es-uuid")

    def test_encabezados_basic_auth(self):
        """Verifica que se envía Basic Auth correctamente."""
        cliente = ClienteHttpFedex(MagicMock())
        cliente.configuracion.url = "https://fedex.test"
        cliente.configuracion.clave = "test"
        cliente.configuracion.extras = {"USER": "grupo04", "PASSWORD": "secret123"}

        headers = cliente.encabezados()
        assert "Authorization" in headers
        assert headers["Authorization"].startswith("Basic ")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])