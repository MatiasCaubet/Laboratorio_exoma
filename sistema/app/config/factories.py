"""Datos mínimos de prueba; no catálogo de producción."""
from datetime import date
from usuarios.models import Persona, Usuario, Rol
from usuarios.roles import MEDICO_TRATANTE, PACIENTE
from pacientes.models import Paciente
from estudios.models import Estudio
from estudios.estados import EstadoEstudio


def usuario(nombre, rol=MEDICO_TRATANTE):
    return Usuario.objects.create_user(login=nombre, password='Segura-Exoma-2026!',
        id_rol=Rol.objects.get_or_create(nombre=rol)[0],
        id_persona=Persona.objects.create(nombre=nombre, apellido='Prueba'))


def estudio(estado=EstadoEstudio.CREADO):
    medico = usuario('medico')
    paciente = Paciente.objects.create(id_usuario=usuario('paciente', PACIENTE),
        fecha_nacimiento=date(2000,1,1), resumen_historia_clinica='', tipo_sospecha='Clínica')
    return Estudio.objects.create(id_usuario=medico, id_paciente=paciente,
        estado=estado, modalidad_economica='Particular')
