from ninja import Router
from ninja.security import django_auth
from django.db.models import Q
from . import schemas, services

router = Router(tags=["pacientes"], auth=django_auth)


@router.get("", response=list[schemas.PacienteListOut])
def listar_pacientes(request, buscar: str = None):
    """Lista pacientes con búsqueda opcional por DNI, nombre o apellido."""
    queryset = services.obtener_pacientes(buscar=buscar)
    return [
        {
            "id_paciente": p.id_paciente,
            "dni": p.id_usuario.id_persona.dni if p.id_usuario and p.id_usuario.id_persona else None,
            "nombre": p.id_usuario.id_persona.nombre if p.id_usuario and p.id_usuario.id_persona else None,
            "apellido": p.id_usuario.id_persona.apellido if p.id_usuario and p.id_usuario.id_persona else None,
        }
        for p in queryset
    ]


@router.get("/{paciente_id}", response=schemas.PacienteOut)
def obtener_paciente_detalle(request, paciente_id: int):
    return services.obtener_paciente(paciente_id)
