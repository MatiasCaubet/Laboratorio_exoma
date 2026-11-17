import django
django.setup()
from usuarios.models import Rol, Persona, Usuario
from usuarios.roles import ROLES

# Ver roles cargados
roles = Rol.objects.all()
print('Roles en BD:')
for r in roles:
    print('  -', r.nombre)

# Usar el valor exacto de ROLES[0]
rol_valor = ROLES[0]
print('ROLES[0]:', repr(rol_valor))

# Obtener el rol médico
rol_medico = Rol.objects.get(nombre=ROLES[0])
print('Rol médico obtenido:', rol_medico.nombre)

# Crear persona (usar DNI diferente si ya existe)
persona, created = Persona.objects.get_or_create(
    dni='12345679',
    defaults={
        'nombre': 'Médico',
        'apellido': 'Test',
        'correo': 'medico_test@test.com',
        'telefono': '123456789'
    }
)
print(f'Persona: {persona}, created: {created}')

# Crear usuario
usuario, created = Usuario.objects.get_or_create(
    login='medico_test',
    defaults={
        'password': '',
        'id_rol': rol_medico,
        'id_persona': persona,
        'matricula': 'MAT12345',
        'debe_cambiar_contrasena': False
    }
)
if created:
    usuario.set_password('medico1234')
    usuario.save()
    print(f'Usuario creado: {usuario.login}')
else:
    usuario.set_password('medico1234')
    usuario.debe_cambiar_contrasena = False
    usuario.save()
    print(f'Usuario actualizado: {usuario.login}')

print(f'Usuario: {usuario.login}, Rol: {usuario.id_rol.nombre}, Debe cambiar: {usuario.debe_cambiar_contrasena}')