# Plantilla de Test para Router Django Ninja (Proyecto Exoma)

**NO usar pytest.** Usar `django.test.TestCase` + `ninja.testing.TestClient`.
Comando: `poetry run python manage.py test --settings=config.test_settings`

```python
from django.test import TestCase
from ninja.testing import TestClient
from estudios.controller import router
from usuarios.roles import MEDICO_TRATANTE, PACIENTE
from usuarios.models import Usuario, Rol


def crear_usuario(rol: str) -> Usuario:
    rol_obj = Rol.objects.get(nombre=rol)
    return Usuario.objects.create_user(
        login=f"test_{rol.lower()}",
        password="testpass123",
        id_rol=rol_obj,
        # ... campos requeridos
    )


class EstudiosServiciosTests(TestCase):
    """Tests de reglas de negocio (servicios) — ESC-xx, R-xx, D-xx."""

    def test_esc03_medico_da_de_alta_estudio_caso_feliz(self):
        # given
        medico = crear_usuario(MEDICO_TRATANTE)
        # when
        # resultado = services.dar_alta_estudio(actor=medico, datos=...)
        # then
        # self.assertEqual(resultado.estado, EstadoEstudio.CREADO)
        pass

    def test_r01_paciente_no_puede_dar_de_alta_estudio(self):
        # given
        paciente = crear_usuario(PACIENTE)
        # when/then
        # with self.assertRaises(PermisoDenegado):
        #     services.dar_alta_estudio(actor=paciente, datos=...)
        pass

    def test_escXX_excepcion_documentada(self):
        # given/when/then según ESC-xx / D-xx
        pass


class EstudiosApiTests(TestCase):
    """Tests de contrato HTTP (endpoints) — 200/201, 401, 403, 404, 422, 409."""

    def setUp(self):
        self.client = TestClient(router)
        self.medico = crear_usuario(MEDICO_TRATANTE)
        self.paciente = crear_usuario(PACIENTE)

    def test_201_alta_estudio_caso_feliz(self):
        payload = {
            "id_paciente": 1,
            "sintomas_sctid": ["123456"],
            "genes_adicionales": [],
            "solicita_hallazgos_secundarios": False,
        }
        response = self.client.post("/", json=payload, user=self.medico)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn("id_estudio", data)
        self.assertEqual(data["estado"], "CREADO")

    def test_403_rol_no_permitido_paciente(self):
        payload = {
            "id_paciente": 1,
            "sintomas_sctid": ["123456"],
            "genes_adicionales": [],
            "solicita_hallazgos_secundarios": False,
        }
        response = self.client.post("/", json=payload, user=self.paciente)
        self.assertEqual(response.status_code, 403)

    def test_401_sin_autenticacion(self):
        payload = {
            "id_paciente": 1,
            "sintomas_sctid": ["123456"],
            "genes_adicionales": [],
            "solicita_hallazgos_secundarios": False,
        }
        response = self.client.post("/", json=payload)  # sin user=
        self.assertEqual(response.status_code, 401)

    def test_422_payload_invalido(self):
        response = self.client.post("/", json={}, user=self.medico)
        self.assertEqual(response.status_code, 422)

    def test_404_recurso_inexistente(self):
        response = self.client.get("/999999", user=self.medico)
        self.assertEqual(response.status_code, 404)

    def test_409_transicion_invalida(self):
        # given: estudio en estado que no permite la operación
        # when: intentar transición inválida
        # then: 409
        pass
```

## Convenciones de nombres de tests

| Prefijo | Qué verifica | Ejemplo |
|---|---|---|
| `test_escXX_` | Escenario de Leite (ESC-xx) | `test_esc03_medico_da_de_alta_estudio_caso_feliz` |
| `test_rXX_` | Regla de dominio (R-xx) | `test_r01_paciente_no_puede_dar_de_alta_estudio` |
| `test_dXX_` | Decisión técnica (D-xx) | `test_d22_roles_valores_persistidos` |
| `test_ctXX_` | Criterio técnico derivado (CT-xx) | `test_ct04_concurrencia_select_for_update` |

## Notas clave

- `TestClient` **no** ejecuta middleware (`DebeCambiarContrasenaMiddleware` no corre). Para probar middleware usar `django.test.Client` contra `/api/...`.
- `TestClient` **desactiva CSRF**. Para probar CSRF real usar `django.test.Client`.
- `user=` en `TestClient` asigna `request.user`; `request.auth` lo completa `django_auth` del router.
- Tests de rol con `user=` **solo valen** si el router tiene `auth=django_auth`.
- Base de datos de tests: SQLite en memoria (`config/test_settings.py`).