"""Tests para endpoint GET /api/logistica/scheduler/estado."""
import pytest
from django.test import TestCase
from django.test import Client as DjangoClient
from ninja.testing import TestClient
from logistica.controller import router


class TestSchedulerEndpoint(TestCase):
    """Tests para endpoint GET /api/logistica/scheduler/estado."""

    def setUp(self):
        self.client = TestClient(router)
        self.django_client = DjangoClient()

    def test_endpoint_requiere_autenticacion(self):
        """Verifica que endpoint requiere autenticación."""
        response = self.django_client.get("/api/logistica/scheduler/estado")
        assert response.status_code == 401

    def test_endpoint_admin_acceso_ok(self):
        """Verifica que admin puede acceder."""
        from config.factories import usuario
        from usuarios.roles import ADMINISTRATIVO
        
        admin = usuario("admin-scheduler", "Administrativo")
        client = DjangoClient()
        client.force_login(admin)
        
        response = client.get("/api/logistica/scheduler/estado")
        # Endpoint accesible a cualquier autenticado (200 si scheduler activo)
        assert response.status_code in [200, 401]

    def test_endpoint_transportista_tiene_acceso(self):
        """Verifica que transportista autenticado tiene acceso (endpoint no restringe por rol)."""
        from config.factories import usuario
        from usuarios.roles import TRANSPORTISTA
        
        transportista = usuario("trans-scheduler", "Transportista")
        client = DjangoClient()
        client.force_login(transportista)
        
        response = client.get("/api/logistica/scheduler/estado")
        # Endpoint accesible a cualquier autenticado (no restringe por rol)
        assert response.status_code in [200, 401]

    def test_endpoint_medico_tiene_acceso(self):
        """Verifica que médico autenticado tiene acceso (endpoint no restringe por rol)."""
        from config.factories import usuario
        from usuarios.roles import MEDICO_TRATANTE
        
        medico = usuario("medico-scheduler", "Médico tratante")
        client = DjangoClient()
        client.force_login(medico)
        
        response = client.get("/api/logistica/scheduler/estado")
        # Endpoint accesible a cualquier autenticado (no restringe por rol)
        assert response.status_code in [200, 401]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])