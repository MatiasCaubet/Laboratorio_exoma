"""Datos mínimos de prueba; no catálogo de producción."""
from datetime import date
from usuarios.models import Persona, Usuario, Rol
from usuarios.roles import MEDICO_TRATANTE, PACIENTE
from pacientes.models import Paciente
from estudios.models import Estudio
from estudios.estados import EstadoEstudio


def usuario(nombre, rol=MEDICO_TRATANTE, correo=None):
    correo = correo or f"{nombre.lower().replace(' ', '.')}@test.com"
    return Usuario.objects.create_user(login=nombre, password='Segura-Exoma-2026!',
        id_rol=Rol.objects.get_or_create(nombre=rol)[0],
        id_persona=Persona.objects.create(nombre=nombre, apellido='Prueba', correo=correo))


def estudio(estado=EstadoEstudio.CREADO, *, medico=None, paciente_usuario=None,
            nacimiento=date(2000, 1, 1)):
    """Sin argumentos conserva el comportamiento original (logins 'medico' y 'paciente')."""
    medico = medico or usuario('medico')
    paciente = Paciente.objects.create(id_usuario=paciente_usuario or usuario('paciente', PACIENTE),
        fecha_nacimiento=nacimiento, resumen_historia_clinica='', tipo_sospecha='Clínica')
    return Estudio.objects.create(id_usuario=medico, id_paciente=paciente,
        estado=estado, modalidad_economica='Particular')
