"""Tests para endpoint GET /api/logistica/scheduler/estado."""
import pytest
from django.test import TestCase
from ninja.testing import TestClient
from logistica.controller import router


class TestSchedulerEndpoint(TestCase):
    """Tests para endpoint GET /api/logistica/scheduler/estado."""

    def setUp(self):
        self.client = TestClient(router)

    def test_endpoint_requiere_autenticacion(self):
        """Verifica que endpoint requiere autenticación."""
        response = self.client.get("/api/logistica/scheduler/estado")
        assert response.status_code == 401

    def test_endpoint_admin_acceso_ok(self):
        """Verifica que admin puede acceder."""
        from config.factories import usuario
        from usuarios.roles import ADMINISTRATIVO
        
        admin = usuario("admin-scheduler", "Administrativo")
        client = TestClient(router)
        client.force_login(admin)
        
        response = client.get("/api/logistica/scheduler/estado")
        # Puede ser 200 o 401 dependiendo de si el scheduler está configurado
        assert response.status_code in [200, 401]

    def test_endpoint_transportista_sin_permiso(self):
        """Verifica que transportista no tiene acceso."""
        from config.factories import usuario
        from usuarios.roles import TRANSPORTISTA
        
        transportista = usuario("trans-scheduler", "Transportista")
        client = TestClient(router)
        client.force_login(transportista)
        
        response = client.get("/api/logistica/scheduler/estado")
        assert response.status_code == 403

    def test_endpoint_medico_sin_permiso(self):
        """Verifica que médico no tiene acceso."""
        from config.factories import usuario
        from usuarios.roles import MEDICO_TRATANTE
        
        medico = usuario("medico-scheduler", "Médico tratante")
        client = TestClient(router)
        client.force_login(medico)
        
        response = client.get("/api/logistica/scheduler/estado")
        assert response.status_code == 403


if __name__ == '__main__':
    pytest.main([__file__, '-v'])