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


@router.post("", response={200: schemas.AltaPacienteOut, 201: schemas.AltaPacienteOut})
def dar_alta_paciente(request, payload: schemas.AltaPacienteIn):
    """Alta de Paciente por el Médico tratante (V01 p.1–2, S02 I1, ESC-03, ESC-36).

    201 si crea al Paciente; 200 si el DNI ya corresponde a un Paciente y se lo selecciona sin duplicarlo ni
    modificarlo (`existente`). 403 si no es Médico tratante; 422 por datos faltantes o inválidos; 409 si el DNI,
    el correo o el login chocan con una persona o cuenta que no es ese Paciente. La contraseña inicial no se
    devuelve.
    """
    resultado = services.dar_alta_paciente(actor=request.user, datos=payload)
    salida = {**_resumen(resultado.paciente), "existente": not resultado.creado}
    return (201 if resultado.creado else 200), salida


@router.get("", response=list[schemas.PacienteListOut])
def listar_pacientes(request, buscar: str = None):
    """Pacientes visibles para el actor (Administrativo: todos; Médico tratante: los de sus Estudios), con búsqueda
    opcional por DNI, nombre o apellido. Otros roles: 403."""
    return [_resumen(p) for p in services.obtener_pacientes(request.user, buscar=buscar)]


@router.get("/{paciente_id}", response=schemas.PacienteOut)
def obtener_paciente_detalle(request, paciente_id: int):
    return _resumen(services.obtener_paciente(request.user, paciente_id))
