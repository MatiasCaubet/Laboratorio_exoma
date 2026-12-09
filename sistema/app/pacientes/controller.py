from dataclasses import asdict

from django.http import HttpResponse
from ninja import Router
from ninja.security import django_auth

from . import credenciales, familia, schemas, services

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
    modificarlo (`existente`). 403 si no es Médico tratante; 422 por datos faltantes o inválidos; 400 si el CDSS no
    permite el alta (sin coincidencias o «no compatible», P-19), la patología elegida no fue sugerida o los síntomas no
    cumplen V01 para alguna patología elegida (cardinal o dos secundarios, ESC-37); 409 si el DNI,
    el correo o el login chocan con una persona o cuenta que no es ese Paciente. La contraseña inicial no se
    devuelve: con el 201, el servicio programa su envío por correo después del commit (feature 9, ESC-03 ep. 13,
    P-30); una falla del envío no cambia la respuesta ni revierte el alta. Feature 10 (S04, P-29 provisorio): si el
    Paciente es menor de 18 años, `correo_tutor` es obligatorio (422) y recibe una copia de las credenciales; si es
    mayor, enviarlo da 422. El correo del Tutor no se devuelve.
    """
    resultado = services.dar_alta_paciente(actor=request.user, datos=payload)
    salida = {**_resumen(resultado.paciente), "existente": not resultado.creado,
              "familiograma": asdict(resultado.familiograma) if resultado.familiograma else None}
    return (201 if resultado.creado else 200), salida


@router.post("patologias-sugeridas/", response=schemas.PatologiasSugeridasOut)
def sugerir_patologias(request, payload: schemas.SugerirPatologiasIn):
    """Vista previa de la Patología sospechada para los Síntomas elegidos (D-10, D-23, S22, P-19 provisorio).

    No escribe nada. Devuelve la intersección V01 local ∩ CDSS ∩ D-01 y autoincluye todas sus coincidencias (D-31).
    Solo Médico tratante (403); 422 sin síntomas; 503/502 si el CDSS no responde o rechaza el pedido.
    `puede_continuar` indica si el alta sería posible; el alta recalcula la intersección y consulta Apigen.
    """
    s, resultado_apigen = services.sugerir_patologias_y_genes_paciente(actor=request.user, datos=payload)
    return {
        "estado": s.estado,
        "puede_continuar": s.puede_continuar,
        "patologias": [
            {"id_patologia": p.pk, "nombre": p.nombre,
             "genes_obligatorios": resultado_apigen.genes.get(p.pk, []),
             }
            for p in s.patologias
        ],
        "mensaje": services.MENSAJES_CDSS[s.estado],
        "simulado": s.simulado or resultado_apigen.simulado,
    }

@router.get("/parentescos", response=schemas.ParentescosOut)
def listar_parentescos(request):
    """Catálogo de parentescos del Módulo de familiograma, sin el 0 (paciente). Solo Médico tratante (403).
    503/502 si el módulo no responde (CONTRATO_API.md §4)."""
    parentescos, simulado = familia.listar_parentescos(request.user)
    return {"parentescos": [{"id": p.id, "parentesco": p.parentesco} for p in parentescos], "simulado": simulado}


@router.get("", response=list[schemas.PacienteListOut])
def listar_pacientes(request, buscar: str = None):
    """Pacientes visibles para el actor (Administrativo: todos; Médico: sus altas o con Estudios propios, D-32),
    con búsqueda opcional por DNI, nombre, apellido o nombre y apellido juntos. Otros roles: 403."""
    return [_resumen(p) for p in services.obtener_pacientes(request.user, buscar=buscar)]


@router.get("/{paciente_id}", response=schemas.PacienteOut)
def obtener_paciente_detalle(request, paciente_id: int):
    paciente = services.obtener_paciente(request.user, paciente_id)
    # Reenvío de credenciales desde el detalle (2026-12-09): solo el Médico del alta y antes del primer acceso.
    return {**_resumen(paciente), "alta_propia": paciente.id_medico_alta_id == request.user.pk,
            "credenciales_reenviables": bool(paciente.id_usuario_id and paciente.id_usuario.debe_cambiar_contrasena)}


@router.get("/{paciente_id}/preconfiguracion-estudio", response=schemas.PreconfiguracionEstudioOut)
def preconfiguracion_estudio(request, paciente_id: int):
    """D-30: Patologías y Genes registrados en Alta Paciente para precargar Alta Estudio."""
    return {
        "id_paciente": paciente_id,
        "patologias": services.preconfiguracion_estudio(actor=request.user, paciente_id=paciente_id),
    }


def _informacion_out(datos: dict) -> dict:
    generacion = datos.get("generacion")
    if generacion is not None:
        # La imagen solo viaja en el alta; acá se consulta por GET /{id}/familiograma.
        datos = {**datos, "generacion": {**asdict(generacion), "imagen_base64": None}}
    return datos


@router.get("/{paciente_id}/informacion-familiar", response=schemas.InformacionFamiliarOut)
def obtener_informacion_familiar(request, paciente_id: int):
    """Información familiar (O46) y estado del último Familiograma (actual o no, D-11). Solo Médico tratante (403),
    con el alcance provisorio de P-43 (404 si el Paciente no le corresponde)."""
    return familia.obtener_informacion_familiar(request.user, paciente_id)


@router.put("/{paciente_id}/informacion-familiar", response=schemas.InformacionFamiliarOut)
def guardar_informacion_familiar(request, paciente_id: int, payload: schemas.InformacionFamiliarIn):
    """Reemplaza la Información familiar (ESC-65), desactualiza el Familiograma (D-11) y lo regenera al guardar
    (P-20 a, ESC-66). Si el módulo falla, lo guardado se conserva y `generacion` informa el motivo (CT: ningún escenario
    cubre el módulo caído).
    422 por datos inválidos; 503 si SNOMED no confirma un síntoma nuevo."""
    return _informacion_out(familia.guardar_informacion_familiar(request.user, paciente_id, payload.familiares))


@router.post("/{paciente_id}/familiograma", response=schemas.InformacionFamiliarOut)
def regenerar_familiograma(request, paciente_id: int):
    """Vuelve a pedir el Familiograma con la Información familiar vigente (reintento tras una falla)."""
    return _informacion_out(familia.regenerar_familiograma(request.user, paciente_id))


@router.get("/{paciente_id}/familiograma")
def descargar_familiograma(request, paciente_id: int):
    """SVG del último Familiograma (P-34 a). `X-Familiograma-Actual: false` si la Información familiar cambió después
    (D-11). Sin ruta pública de media (CT de la fase 11); la SPA lo muestra con <img>, nunca como HTML."""
    contenido, tipo, actual = familia.descargar_familiograma(request.user, paciente_id)
    respuesta = HttpResponse(contenido, content_type=tipo)
    respuesta["Content-Disposition"] = f'inline; filename="familiograma-paciente-{paciente_id}.svg"'
    respuesta["X-Content-Type-Options"] = "nosniff"
    respuesta["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    respuesta["Cache-Control"] = "private, no-store"
    respuesta["X-Familiograma-Actual"] = "true" if actual else "false"
    return respuesta

@router.post("/{paciente_id}/credenciales", response=schemas.ReenvioCredencialesOut)
def reenviar_credenciales(request, paciente_id: int):
    """Reenvío de las credenciales iniciales por el Médico que dio el alta, mientras el Paciente no haya cambiado su
    contraseña (plan-reenvio-credenciales.md). Genera una contraseña nueva que reemplaza la anterior. 403 si no es
    Médico tratante; 404 si el Paciente no fue dado de alta por este Médico; 409 si ya cambió su contraseña.
    Con `enviado=false` la contraseña nueva ya rige y conviene reintentar. Si el Paciente sigue siendo menor, el Tutor
    recibe una copia (feature 10)."""
    enviado = credenciales.reenviar_credenciales_iniciales(actor=request.user, paciente_id=paciente_id)
    mensaje = ("Las credenciales se reenviaron al correo del Paciente." if enviado else
               "Se generó una contraseña nueva, pero el módulo de avisos no aceptó el envío. Podés reintentar.")
    return {"enviado": enviado, "mensaje": mensaje}
