from ninja import Router
from ninja.security import django_auth
from . import schemas, services

router = Router(tags=["pacientes"], auth=django_auth)


def _resumen(p):
    persona = p.id_usuario.id_persona if p.id_usuario_id else None
    return {
        "id_paciente": p.id_paciente,
        "dni": persona.dni if persona else None,
        "nombre": persona.nombre if persona else None,
        "apellido": persona.apellido if persona else None,
    }


@router.get("", response=list[schemas.PacienteListOut])
def listar_pacientes(request, buscar: str = None):
    """Pacientes visibles para el actor (Administrativo: todos; Médico tratante: los de sus Estudios), con búsqueda
    opcional por DNI, nombre o apellido. Otros roles: 403."""
    return [_resumen(p) for p in services.obtener_pacientes(request.user, buscar=buscar)]


@router.get("/{paciente_id}", response=schemas.PacienteOut)
def obtener_paciente_detalle(request, paciente_id: int):
    return _resumen(services.obtener_paciente(request.user, paciente_id))
