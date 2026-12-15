"""Escenarios de la demo, relativos al «día de la demo» (`Constructor.dia`: hoy, o el próximo día hábil si hoy no lo es).

Cada escenario es un Paciente con nombre propio y su Estudio en la etapa que se quiere mostrar, con la historia
previa completa. Los lotes se completan con Pacientes de relleno (nombres al azar con la semilla). La guía
`docs/demo/GUIA_DEMO.md` dice quién entra, a qué pantalla y qué botón aprieta en cada caso.

No se precargan Cupones asignados ni reclamos de obra social para presentar: los dos dependen de módulos externos que
guardan su propio estado (Grupo 4 y obras sociales), así que en la demo se hacen en vivo.
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from extracciones.models import Muestra
from metricas.demo_historia import nombre_al_azar
from gestion_economica.models import Presupuesto
from pacientes.models import Paciente
from usuarios.models import Persona, Usuario

from .constructor import habil_desde, habiles_atras, momento, momentos_pompe

L = Muestra.EstadoLogistico
# Pacientes con nombre propio del guion: ningún Paciente de relleno ni de la historia se llama igual.
GUION = frozenset({
    ("Valentina", "Ríos"), ("Tomás", "Herrera"), ("Julieta", "Acosta"), ("Ramiro", "Gutiérrez"),
    ("Micaela", "Torres"), ("Agustín", "Molina"), ("Lautaro", "Giménez"), ("Florencia", "Sosa"),
    ("Emiliano", "Vega"), ("Antonella", "Ponce"), ("Paula", "Cabrera"), ("Bruno", "Díaz"),
    ("Rocío", "Martínez"), ("Facundo", "Romero"), ("Isabella", "Correa"), ("Gonzalo", "Aguirre"),
    ("Santiago", "Ortiz"), ("Elena", "Castro"), ("Joaquín", "Silva"), ("Camila", "Fernández"),
})
CARDINAL = {"Fabry": "247398009", "Pompe": "233873004", "Gaucher": "16294009", "Mucopolisacaridosis I": "64634000",
            "ASMD": "36760000"}
SECUNDARIOS = {"Fabry": ("79256006", "45004005"), "Pompe": ("26544005", "409623005"),
               "Gaucher": ("80515008", "12584003"), "Mucopolisacaridosis I": ("396347007", "84445001"),
               "ASMD": ("233703007", "55822004")}


class Escenarios:
    def __init__(self, c, r, *, medicos, bios, centros, transportista_de, resto=(), ventanas=()):
        self.c, self.r = c, r
        self.resto = sorted(resto, key=lambda item: item[0])     # Muestras recibidas de la historia sin lote
        self.ventanas = list(ventanas)                           # (primera, última llegada) de los lotes de la historia
        self.medicos, self.bios = medicos, bios
        self.centros = centros                         # nombre → Centro
        self.transportista_de = transportista_de       # id_provincia → Usuario
        self.estudios = []
        self.resumen = {}
        self.familiograma_pendiente = []

    # ------------------------------------------------------------------ utilidades
    def d(self, n):
        return habiles_atras(self.c.dia, n)

    def t(self, n, hora=10, minuto=0):
        return momento(self.d(n), hora, minuto)

    def centro(self, nombre):
        return self.centros[nombre]

    def transportista(self, centro):
        return self.transportista_de[centro.id_provincia_id]

    def paciente(self, nombre, apellido, patologia, *, medico=0, alta_n=12, edad_anios=None, nacimiento=None,
                 tipo="Clínica", secundarios=True):
        r = self.r
        sintomas = [CARDINAL[patologia]] + (list(SECUNDARIOS[patologia][:1]) if secundarios else [])
        if nacimiento is None:
            edad = edad_anios if edad_anios is not None else r.randint(8, 62)
            nacimiento = (self.c.ahora - timedelta(days=365 * edad + r.randint(0, 300))).date()
        return self.c.paciente(nombre, apellido, nacimiento=nacimiento, medico=self.medicos[medico],
                               patologias=[patologia], sintomas=sintomas, alta=self.t(alta_n, 9), tipo=tipo)

    def estudio(self, paciente, alta_n, *, hallazgos=False):
        estudio = self.c.estudio(paciente, paciente.id_medico_alta, self.t(alta_n, 11), hallazgos=hallazgos)
        self.estudios.append(estudio)
        return estudio

    def anotar(self, clave, estudio):
        usuario = estudio.id_paciente.id_usuario
        persona = usuario.id_persona
        self.resumen[clave] = f"EST-{estudio.pk:04d} · {persona.nombre} {persona.apellido} (usuario {usuario.login})"

    def relleno(self):
        r = self.r
        patologia = r.choice(list(CARDINAL))
        return self.paciente(*nombre_al_azar(r, GUION), patologia, medico=r.randrange(len(self.medicos)),
                             alta_n=80)

    def hasta_recibida(self, paciente, llegada, centro, *, obra_social=None):
        """Circuito completo hasta la llegada al laboratorio central (`llegada`, datetime): Presupuesto, Pago (o
        Autorización con saldo), Turno, aviso del Centro y recogida, en días hábiles anteriores."""
        c = self.c

        def antes(n, hora, minuto=0):
            return momento(habiles_atras(llegada.date(), n), hora, minuto)

        alta_estudio = antes(12, 11)
        alta_paciente = Paciente.objects.filter(pk=paciente.pk).values_list("fecha_creacion", flat=True).first()
        if alta_paciente and alta_paciente > alta_estudio:     # el hueco quedó antes de lo previsto: el alta también
            nueva = alta_estudio - timedelta(days=3)
            usuario = paciente.id_usuario
            for modelo, pk in ((Persona, usuario.id_persona_id), (Usuario, usuario.pk), (Paciente, paciente.pk)):
                modelo.objects.filter(pk=pk).update(fecha_creacion=nueva, fecha_actualizacion=nueva)
        estudio = self.c.estudio(paciente, paciente.id_medico_alta, alta_estudio)
        self.estudios.append(estudio)
        c.presupuesto(estudio, antes(10, 13))
        if obra_social is not None:
            c.obra_social(estudio, antes(9, 9), obra_social, decision="Autorizada", decidida=antes(9, 14))
            presupuesto = Presupuesto.objects.get(id_estudio=estudio)
            porcentaje = c.obras_sociales[obra_social][1]
            saldo = (presupuesto.importe * (100 - porcentaje) / 100).quantize(Decimal("0.01"))
            c.pago(estudio, antes(9, 17), importe=saldo)
        else:
            c.pago(estudio, antes(10, 17), origen=self.r.choice(("mercadopago", "particular_tarjeta")))
        turno = c.turno(estudio, centro, antes(3, self.r.randint(9, 16), self.r.choice((0, 15, 30, 45))),
                        reservado=antes(8, 18))
        muestra = c.muestra(estudio, turno, volumen=f"{self.r.uniform(2.4, 4.8):.2f}",
                            transportista=self.transportista(centro), recogida=antes(1, 13), llegada=llegada)
        return estudio, muestra

    def lote_completo(self, llegada, cantidad=10, *, nombrados=()):
        """`cantidad` Muestras que llegan juntas en `llegada` (las primeras de `nombrados`, el resto de relleno)."""
        items = []
        centros = list(self.centros.values())
        for i in range(cantidad):
            paciente = nombrados[i] if i < len(nombrados) and nombrados[i] is not None else self.relleno()
            obra = self.r.randrange(len(self.c.obras_sociales)) if self.r.random() < 0.3 else None
            items.append(self.hasta_recibida(paciente, llegada, centros[i % len(centros)], obra_social=obra))
        return items

    def hueco(self, n):
        """Momento de llegada cercano a t(n) en el que la historia no tiene ningún lote abierto: entre el cierre de un
        lote y la primera llegada del siguiente. Así 10 Muestras que llegan juntas forman su propio lote, como lo haría
        el armado del core (D-18; P-24, criterio provisorio: se llena primero el lote abierto más antiguo)."""
        objetivo = self.t(n, 10)
        ventanas = sorted(self.ventanas)
        limite = self.resto[0][0] if self.resto else self.c.ahora       # desde ahí queda abierto el `resto`
        # Intervalos sin lotes abiertos: antes del primer lote, entre lotes y entre el último y el `resto`.
        bordes = [None] + [v for ventana in ventanas for v in ventana] + [limite]
        candidatos = []
        for inicio, fin in zip(bordes[::2], bordes[1::2]):
            momento_libre = min(fin - timedelta(minutes=1), objetivo)
            if inicio is None or momento_libre > inicio:
                candidatos.append(momento_libre)
        return max(candidatos) if candidatos else objetivo

    # ------------------------------------------------------------------ escenarios
    def cargar(self):
        self.etapa_economica()
        self.etapa_turnos()
        self.etapa_logistica()
        self.etapa_facility()
        for estudio in self.estudios:
            self.c.guardar(estudio)
        return self.resumen

    def etapa_economica(self):
        c = self
        # Médico: Paciente con Información familiar y Familiograma; Estudio recién creado (Administrativo: presupuesto).
        valentina = c.paciente("Valentina", "Ríos", "Fabry", medico=0, alta_n=3, edad_anios=34)
        self.c.informacion_familiar(valentina, [
            {"codigo_parentesco": 1, "nombre": "Graciela", "apellido": "Ríos", "sexo": "mujer", "edad": 61,
             "diagnosticos": [self.c.patologias["Fabry"].pk]},
            {"codigo_parentesco": 2, "nombre": "Nahuel", "apellido": "Ríos", "sexo": "hombre", "edad": 29},
            {"codigo_parentesco": 3, "nombre": "Irma", "apellido": "Benedetti", "sexo": "mujer", "edad": 84,
             "fallecido": True},
        ])
        self.familiograma_pendiente.append(valentina.pk)
        c.anotar("creado_sin_presupuesto", c.estudio(valentina, 2))

        tomas = c.paciente("Tomás", "Herrera", "Gaucher", medico=1, alta_n=4)
        e = c.estudio(tomas, 2)
        self.c.presupuesto(e, self.c.ahora - timedelta(hours=3))    # vigente 2 días desde la carga, sea el día que sea
        c.anotar("presupuesto_vigente", e)

        julieta = c.paciente("Julieta", "Acosta", "Mucopolisacaridosis I", medico=0, alta_n=8, edad_anios=12)
        e = c.estudio(julieta, 7)
        self.c.presupuesto(e, self.t(6, 12))
        self.c.avisar("plazo-vencido", e)
        c.anotar("plazo_vencido", e)

        ramiro = c.paciente("Ramiro", "Gutiérrez", "ASMD", medico=2, alta_n=12)
        e = c.estudio(ramiro, 11)
        self.c.presupuesto(e, self.t(10, 12), fecha_desistimiento=self.t(4, 17))
        c.anotar("desistido", e)

        micaela = c.paciente("Micaela", "Torres", "Fabry", medico=0, alta_n=5)
        e = c.estudio(micaela, 4)
        self.c.presupuesto(e, self.t(3, 12))
        self.c.obra_social(e, self.t(2, 10), 0)
        c.anotar("obra_social_pendiente", e)

        # Decisiones recientes: el plazo para pagar (D-40) corre desde la decisión, así en la demo sigue vigente.
        agustin = c.paciente("Agustín", "Molina", "Gaucher", medico=1, alta_n=8)
        e = c.estudio(agustin, 7)
        self.c.presupuesto(e, self.t(6, 12))
        self.c.obra_social(e, self.t(5, 10), 2, decision="Rechazada", decidida=self.c.ahora - timedelta(hours=20),
                           motivo="La prestación no está incluida en el plan del afiliado.")
        c.anotar("obra_social_rechazada", e)

        lautaro = c.paciente("Lautaro", "Giménez", "Fabry", medico=0, alta_n=9)
        e = c.estudio(lautaro, 8)
        self.c.presupuesto(e, self.t(7, 12))
        self.c.obra_social(e, self.t(5, 10), 1, decision="Autorizada", decidida=self.c.ahora - timedelta(hours=6),
                           avisar=True)
        c.anotar("cobertura_parcial_con_saldo", e)

        florencia = c.paciente("Florencia", "Sosa", "Gaucher", medico=2, alta_n=6)
        e = c.estudio(florencia, 5)
        self.c.presupuesto(e, self.t(4, 12))
        self.c.pago(e, self.t(4, 17), origen="mercadopago", cuotas=3)
        c.anotar("pagado_sin_turno", e)

    def etapa_turnos(self):
        c, r = self.c, self.r
        la_plata, cordoba = self.centro("Centro de Extracción La Plata Centro"), self.centro(
            "Centro de Extracción Córdoba Nueva Córdoba")

        emiliano = self.paciente("Emiliano", "Vega", "ASMD", medico=1, alta_n=8)
        e = self.estudio(emiliano, 7)
        c.presupuesto(e, self.t(6, 12))
        c.pago(e, self.t(6, 16))
        c.turno(e, self.centro("Centro de Extracción Rosario Centro"),
                momento(habil_desde(c.dia + timedelta(days=4)), 10, 30), reservado=self.t(4, 19))
        self.anotar("turno_futuro", e)

        antonella = self.paciente("Antonella", "Ponce", "Fabry", medico=0, alta_n=16)
        e = self.estudio(antonella, 15)
        c.presupuesto(e, self.t(14, 12))
        c.pago(e, self.t(14, 16))
        turno = c.turno(e, la_plata, self.t(8, 9, 30), reservado=self.t(12, 20))
        # Llega al laboratorio central y no entra en ningún lote (menos de 2 ml, P-37): no queda pendiente de recogida.
        c.muestra(e, turno, volumen="1.40", transportista=self.transportista(la_plata), recogida=self.t(7, 13),
                  llegada=self.t(6, 10))
        c.avisar("remuestreo", e)
        self.anotar("remuestreo_insuficiente", e)

        paula = self.paciente("Paula", "Cabrera", "Pompe", medico=1, alta_n=14, edad_anios=41)
        e = self.estudio(paula, 13)
        c.presupuesto(e, self.t(12, 12))
        c.pago(e, self.t(12, 16))
        c.turno(e, self.centro("Centro de Extracción Quilmes"), self.t(2, 11), reservado=self.t(10, 19))
        self.anotar("turno_vencido_sin_muestra", e)

        bruno = self.paciente("Bruno", "Díaz", "Gaucher", medico=2, alta_n=50)
        e = self.estudio(bruno, 48)
        c.presupuesto(e, self.t(47, 12))
        c.pago(e, self.t(47, 16))
        for n in (40, 32, 24, 16, 8):
            c.turno(e, self.centro("Centro de Extracción Santa Fe Capital"), self.t(n, 10), reservado=self.t(n + 3, 18),
                    inasistencia=True)
        c.turno(e, self.centro("Centro de Extracción Santa Fe Capital"), self.t(1, 10), reservado=self.t(4, 18))
        self.anotar("cinco_inasistencias", e)

        for nombre, apellido, patologia, centro in (("Rocío", "Martínez", "Mucopolisacaridosis I", la_plata),
                                                    ("Facundo", "Romero", "Fabry", cordoba)):
            paciente = self.paciente(nombre, apellido, patologia, medico=r.randrange(3), alta_n=8)
            e = self.estudio(paciente, 7)
            c.presupuesto(e, self.t(6, 12))
            c.pago(e, self.t(6, 16))
            # A las 17:30: «Registrar inasistencias» no los alcanza durante la demo (solo marca turnos ya pasados).
            c.turno(e, centro, momento(c.dia, 17, 30), reservado=self.t(4, 19))
            self.anotar(f"turno_del_dia_sin_aviso_{apellido.lower()}", e)

    def etapa_logistica(self):
        c = self.c
        # Muestras listas en Centros de Buenos Aires: el Transportista las recoge con la Orden del día.
        listas = []
        for nombre_centro in ("Centro de Extracción La Plata Centro", "Centro de Extracción City Bell",
                              "Centro de Extracción Quilmes"):
            paciente = self.relleno()
            e = self.estudio(paciente, 9)
            c.presupuesto(e, self.t(8, 12))
            c.pago(e, self.t(8, 16))
            turno = c.turno(e, self.centro(nombre_centro), self.t(1, 9, 45), reservado=self.t(6, 19))
            listas.append(c.muestra(e, turno, volumen="3.20", transportista=None))
        self.resumen["muestras_listas_para_recoger"] = len(listas)

        # Lotes de 10 en distintas etapas: cada uno llega junto en un momento sin lotes abiertos de la historia.
        self.lotes_por_etapa()

        # Pompe urgente (D-08/E19): la Muestra de una lactante de menos de 4 meses llega y el lote abierto (las Muestras
        # de la historia que no completaron uno) sale tal como está, autorizado y sin sellar. Después de ella, otras
        # llegadas forman el lote incompleto 9/10, que la próxima llegada de Córdoba completa.
        isabella = self.paciente("Isabella", "Correa", "Pompe", medico=1, alta_n=20,
                                 nacimiento=(c.ahora - timedelta(days=75)).date(), tipo="Clínica")
        llegada_pompe, listo_pompe, llegada_incompleto = momentos_pompe(
            self.resto[-1][0] if self.resto else None, c.ahora, pompe=self.t(2, 10), incompleto=self.t(1, 10))
        del_resto = [Muestra.objects.get(pk=id_muestra) for _, id_muestra, _, _ in self.resto[:9]]
        nuevas = [self.hasta_recibida(isabella, llegada_pompe, self.centro("Centro de Extracción La Plata Centro"))]
        nuevas += self.lote_completo(llegada_pompe, max(0, min(2, 9 - len(del_resto))))
        muestras_pompe = del_resto + [m for _, m in nuevas]
        lote = c.lote(muestras_pompe, creado=min(m.fecha_llegada_central for m in muestras_pompe),
                      listo=listo_pompe)
        self.anotar("pompe_urgente", nuevas[0][0])
        self.resumen["lote_pompe_autorizado_sin_sellar"] = f"SS-{lote.pk:04d} ({len(muestras_pompe)} muestras)"

        incompleto = self.lote_completo(llegada_incompleto, 9)
        c.lote([m for _, m in incompleto], creado=llegada_incompleto)
        cordoba = self.centro("Centro de Extracción Córdoba Nueva Córdoba")
        for _ in range(2):
            paciente = self.relleno()
            e = self.estudio(paciente, 9)
            c.presupuesto(e, self.t(8, 12))
            c.pago(e, self.t(8, 16))
            turno = c.turno(e, cordoba, self.t(2, 10), reservado=self.t(6, 19))
            c.muestra(e, turno, volumen="3.60", transportista=self.transportista(cordoba), recogida=self.t(1, 13))
        self.resumen["lote_incompleto"] = "9/10 + 2 en transporte (Córdoba)"

    def lote_lleno(self, n, *, nombrados=()):
        llegada = self.hueco(n)
        items = self.lote_completo(llegada, nombrados=nombrados)
        lote = self.c.lote([m for _, m in items], creado=llegada, listo=llegada + timedelta(minutes=1))
        return lote, items

    def lotes_por_etapa(self):
        c = self.c
        lote, _ = self.lote_lleno(7)
        c.sellar(lote, self.t(5, 12))
        self.resumen["lote_sellado_sin_retiro"] = f"SS-{lote.pk:04d}"

        lote, _ = self.lote_lleno(11)
        c.sellar(lote, self.t(9, 12))
        c.programar_retiro(lote, momento(habil_desde(c.dia + timedelta(days=1)), 11))
        self.resumen["lote_retiro_programado"] = f"SS-{lote.pk:04d}"

        lote, en_viaje = self.lote_lleno(17)
        c.sellar(lote, self.t(15, 12))
        c.programar_retiro(lote, self.t(13, 11))
        c.localizar(lote, [e for e, _ in en_viaje], [m for _, m in en_viaje], L.EN_VIAJE_FACILITY,
                    "En viaje a la Facility de secuenciación", self.t(13, 11))
        self.resumen["lote_en_viaje"] = f"SS-{lote.pk:04d}"

    def etapa_facility(self):
        c = self.c
        gonzalo = self.paciente("Gonzalo", "Aguirre", "Gaucher", medico=2, alta_n=50)
        lote, secuenciacion = self.lote_lleno(24, nombrados=(gonzalo,))
        c.sellar(lote, self.t(22, 12))
        c.programar_retiro(lote, self.t(20, 11))
        estudios, muestras = [e for e, _ in secuenciacion], [m for _, m in secuenciacion]
        c.localizar(lote, estudios, muestras, L.EN_VIAJE_FACILITY, "En viaje a la Facility de secuenciación",
                    self.t(20, 11))
        c.localizar(lote, estudios, muestras, L.PROCESANDO_FACILITY,
                    "Siendo procesado en la Facility de secuenciación", self.t(17, 9))
        # D-46: la Facility informó la Muestra de Gonzalo como inutilizable; el Paciente tiene que reservar de nuevo.
        Muestra.objects.filter(pk=muestras[0].pk).update(fecha_inutilizable=self.t(3, 15))
        c.avisar("inutilizable", estudios[0])
        self.anotar("muestra_inutilizable", estudios[0])
        self.resumen["lote_en_secuenciacion"] = f"SS-{lote.pk:04d}"

        santiago = self.paciente("Santiago", "Ortiz", "Pompe", medico=1, alta_n=80, edad_anios=27)
        elena = self.paciente("Elena", "Castro", "Mucopolisacaridosis I", medico=0, alta_n=80, edad_anios=9)
        joaquin = self.paciente("Joaquín", "Silva", "Fabry", medico=0, alta_n=80, edad_anios=45)
        camila = self.paciente("Camila", "Fernández", "Gaucher", medico=2, alta_n=80, edad_anios=38)
        lote, viejo = self.lote_lleno(45, nombrados=(santiago, None, elena, None, joaquin, camila))
        c.sellar(lote, self.t(43, 12))
        c.programar_retiro(lote, self.t(41, 11))
        estudios, muestras = [e for e, _ in viejo], [m for _, m in viejo]
        c.localizar(lote, estudios, muestras, L.EN_VIAJE_FACILITY, "En viaje a la Facility de secuenciación",
                    self.t(41, 11))
        c.localizar(lote, estudios, muestras, L.PROCESANDO_FACILITY,
                    "Siendo procesado en la Facility de secuenciación", self.t(38, 9))
        paredes, castillo = self.bios
        for i, estudio in enumerate(estudios):
            if i < 2:                                           # datos recibidos: el Bioinformático los toma
                c.datos_crudos(estudio, self.t(4, 10))
                c.avisar("datos-crudos", estudio)
            elif i < 4:                                         # en análisis, con alguna variante cargada
                c.datos_crudos(estudio, self.t(9, 10))
                c.tomar(estudio, paredes, self.t(7, 9))
                c.registrar_variantes(estudio, 1 if i == 2 else 0)
            else:                                               # informados con su PDF
                c.datos_crudos(estudio, self.t(28, 10))
                c.tomar(estudio, paredes if i % 2 else castillo, self.t(26, 9))
                positivo = i in (4, 6)
                c.registrar_variantes(estudio, 2 if positivo else 1)
                c.informar(estudio, self.t(30 - 2 * i, 16), "Positivo" if positivo else "Negativo")
        self.anotar("datos_recibidos", estudios[0])
        self.anotar("en_analisis", estudios[2])
        self.anotar("informado_positivo", estudios[4])
        self.anotar("informado_negativo", estudios[5])
        self.resumen["lote_procesado"] = f"SS-{lote.pk:04d}"

        # Hallazgos secundarios (D-13): un Estudio nuevo de un Paciente ya informado, con el conjunto pedido.
        e = self.estudio(joaquin, 2, hallazgos=True)
        self.anotar("hallazgos_secundarios", e)

    def ordenes_del_dia(self) -> list[str]:
        """Orden del día del día de la demo con el mismo servicio que el armado real (D-51): por Provincia, los
        Centros con Muestras Listo para retirar, en el orden que devuelve la API de Recorridos (origen y destino: el
        laboratorio central). Se llama después del commit de la carga, porque consulta la API fuera de toda
        transacción. Sin Muestras no hay Orden (el Transportista igual registra la llegada de lo que tiene en
        transporte); si la API no responde, esa Provincia queda sin Orden y se informa. Devuelve los avisos."""
        from config.errores import ErrorDeIntegracion, TransicionInvalida
        from logistica.services import generar_orden_del_dia_de_provincia
        avisos = []
        for id_provincia in self.transportista_de:
            try:
                generar_orden_del_dia_de_provincia(id_provincia=id_provincia, fecha=self.c.dia)
            except TransicionInvalida:
                continue                                    # sin Muestras para retirar: no hay Orden
            except ErrorDeIntegracion:
                avisos.append("No se pudo consultar el servicio de recorridos: la Orden del día de una provincia "
                              "quedó sin armar.")
        return avisos
