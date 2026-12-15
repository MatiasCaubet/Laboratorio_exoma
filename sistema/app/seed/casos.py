"""Casos del seed (E01 a E46 de `docs/seed-laboratorio-genetica.md`), relativos al «día del seed» (`Constructor.dia`:
hoy, o el próximo día hábil si hoy no lo es).

Cada caso es un Estudio en el punto del ciclo que describe el documento, con su historia previa completa y coherente.
Los Pacientes se llaman `paciente-NN` con NN igual al número del caso (E46 es el Paciente de E17). Los Pacientes de relleno (`paciente-47` en adelante) solo completan los lotes de 10 Muestras: no son casos.

Este módulo escribe la primera fase (dentro de la transacción): personas, circuito económico histórico, turnos, Muestras,
lotes y resultados. Lo que pasa por los módulos externos o por los servicios del core (solicitudes de obra social,
cupones, Órdenes del día, retiro de FedEx, avisos) lo hace `seed/flujos.py` después del commit.

Los casos son alcanzables por el sistema: ningún estado exige algo que las reglas del core impidan (un único lote
abierto, que se llena en orden de llegada; una Muestra nunca llega antes de su turno; un bebé con Pompe que llegó siendo
menor de 4 meses no queda en un lote sin salir).
"""
from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta

from extracciones.models import Muestra
from pacientes.models import Paciente
from usuarios.models import Persona, Usuario

from . import datos
from .constructor import habil_desde, habiles_atras, momento

L = Muestra.EstadoLogistico
CARDINAL = {"Fabry": "247398009", "Pompe": "233873004", "Gaucher": "16294009", "Mucopolisacaridosis I": "64634000",
            "ASMD": "36760000"}
SECUNDARIOS = {"Fabry": ("79256006", "45004005"), "Pompe": ("26544005", "409623005"),
               "Gaucher": ("80515008", "12584003"), "Mucopolisacaridosis I": ("396347007", "84445001"),
               "ASMD": ("233703007", "55822004")}
PATOLOGIAS_RELLENO = ("Fabry", "Gaucher", "Mucopolisacaridosis I", "ASMD")      # sin Pompe: no hay urgentes de relleno

# (nombre, apellido) de cada caso, por número de caso. Ficticios.
NOMBRES = {
    1: ("Valentina", "Ríos"), 2: ("Tomás", "Herrera"), 3: ("Julieta", "Acosta"), 4: ("Ramiro", "Gutiérrez"),
    5: ("Micaela", "Torres"), 6: ("Agustín", "Molina"), 7: ("Lautaro", "Giménez"), 8: ("Florencia", "Sosa"),
    9: ("Emiliano", "Vega"), 10: ("Antonella", "Ponce"), 11: ("Paula", "Cabrera"), 12: ("Bruno", "Díaz"),
    13: ("Rocío", "Martínez"), 14: ("Facundo", "Romero"), 15: ("Isabella", "Correa"), 16: ("Gonzalo", "Aguirre"),
    17: ("Santiago", "Ortiz"), 18: ("Elena", "Castro"), 19: ("Joaquín", "Silva"), 20: ("Camila", "Fernández"),
    21: ("Matías", "Barrios"), 22: ("Daniela", "Cáceres"), 23: ("Sebastián", "Lucero"), 24: ("Noelia", "Páez"),
    25: ("Cristian", "Villalba"), 26: ("Marina", "Ledesma"), 27: ("Pablo", "Escalante"), 28: ("Gisela", "Montes"),
    29: ("Federico", "Arce"), 30: ("Natalia", "Funes"), 31: ("Ariel", "Britos"), 32: ("Lorena", "Bustos"),
    33: ("Iván", "Carrizo"), 34: ("Mía", "Quinteros"), 35: ("Bautista", "Sandoval"), 36: ("Alma", "Roldán"),
    37: ("Esteban", "Medina"), 38: ("Zoe", "Palacios"), 39: ("Karina", "Soria"), 40: ("Hugo", "Villarreal"),
    41: ("Patricia", "Dávila"), 42: ("Marcos", "Ferreyra"), 43: ("Andrea", "Lemos"), 44: ("Rodrigo", "Cuello"),
    45: ("Silvana", "Peralta"), 46: ("Mariana", "Olmos"),
}


def hace_meses(fecha: date, meses: int) -> date:
    """La fecha de `meses` meses antes, con el mismo día del mes (o el último si el mes no lo tiene)."""
    total = fecha.year * 12 + fecha.month - 1 - meses
    anio, mes = divmod(total, 12)
    return date(anio, mes + 1, min(fecha.day, monthrange(anio, mes + 1)[1]))


class Casos:
    def __init__(self, c, r, *, medicos, bio, centros, transportista_de, adicionales):
        self.c, self.r = c, r
        self.medicos, self.bio = medicos, bio
        self.centros = centros                         # clave → Centro
        self.transportista_de = transportista_de       # id_provincia → Usuario
        self.adicionales = list(adicionales)           # símbolos de Genes para los «adicionales» (Apigen)
        self.estudios = []
        self.mapa = {}                                 # "E01" → Estudio
        self.pacientes = {}                            # "E01" → Paciente
        self.familiograma_pendiente = []
        self.resumen = {}
        self._relleno = 46
        self._nombres_usados = set(NOMBRES.values())

    # ------------------------------------------------------------------ utilidades
    def d(self, n):
        return habiles_atras(self.c.dia, n)

    def t(self, n, hora=10, minuto=0):
        return momento(self.d(n), hora, minuto)

    def transportista(self, centro):
        return self.transportista_de[centro.id_provincia_id]

    def paciente(self, numero, patologia, *, medico=0, alta_n=14, edad_anios=None, nacimiento=None, nombre=None,
                 tipo="Clínica"):
        nombre, apellido = nombre or NOMBRES[numero]
        sintomas = [CARDINAL[patologia], SECUNDARIOS[patologia][0]]
        if nacimiento is None:
            edad = edad_anios if edad_anios is not None else 20 + (numero * 7) % 40
            nacimiento = (self.c.ahora - timedelta(days=365 * edad + 40 * (numero % 7))).date()
        return self.c.paciente(numero, nombre, apellido, nacimiento=nacimiento, medico=self.medicos[medico],
                               patologias=[patologia], sintomas=sintomas, alta=self.t(alta_n, 9), tipo=tipo)

    def caso(self, clave, paciente, estudio):
        self.mapa[clave] = estudio
        self.pacientes[clave] = paciente
        return estudio

    def estudio(self, paciente, alta_n, **kw):
        estudio = self.c.estudio(paciente, paciente.id_medico_alta, self.t(alta_n, 11), **kw)
        self.estudios.append(estudio)
        return estudio

    def relleno(self, patologia=None):
        """Paciente de relleno: adulto, sin Pompe, con nombre que no repite el de ningún caso."""
        self._relleno += 1
        i = self._relleno
        while True:
            nombre = (datos.NOMBRES_RELLENO[i % len(datos.NOMBRES_RELLENO)],
                      datos.APELLIDOS_RELLENO[(i * 7 + 3) % len(datos.APELLIDOS_RELLENO)])
            if nombre not in self._nombres_usados:
                break
            i += 1
        self._nombres_usados.add(nombre)
        return self.paciente(self._relleno, patologia or PATOLOGIAS_RELLENO[self._relleno % 4], nombre=nombre,
                             medico=self._relleno % len(self.medicos), alta_n=30)

    # ------------------------------------------------------------------ circuito
    def pagado(self, estudio, n_presupuesto=10, n_pago=None, origen="particular_tarjeta"):
        self.c.presupuesto(estudio, self.t(n_presupuesto, 13))
        self.c.pago(estudio, self.t(n_pago or n_presupuesto, 17), origen=origen)

    def con_turno(self, estudio, centro, cuando, *, reservado):
        self.pagado(estudio, 10)
        return self.c.turno(estudio, centro, cuando, reservado=reservado)

    def hasta_recibida(self, paciente, llegada, centro, *, volumen=None):
        """Circuito completo hasta la llegada al laboratorio central (`llegada`): Presupuesto, Pago, Turno,
        extracción y recogida, en días hábiles anteriores. Devuelve (Estudio, Muestra)."""
        c, r = self.c, self.r

        def antes(n, hora, minuto=0):
            return momento(habiles_atras(llegada.date(), n), hora, minuto)

        alta_estudio = antes(12, 11)
        alta_paciente = Paciente.objects.filter(pk=paciente.pk).values_list("fecha_creacion", flat=True).first()
        if alta_paciente and alta_paciente > alta_estudio:     # el alta del Paciente no puede ser posterior
            nueva = alta_estudio - timedelta(days=3)
            usuario = paciente.id_usuario
            for modelo, pk in ((Persona, usuario.id_persona_id), (Usuario, usuario.pk), (Paciente, paciente.pk)):
                modelo.objects.filter(pk=pk).update(fecha_creacion=nueva, fecha_actualizacion=nueva)
        estudio = c.estudio(paciente, paciente.id_medico_alta, alta_estudio)
        self.estudios.append(estudio)
        c.presupuesto(estudio, antes(10, 13))
        c.pago(estudio, antes(10, 17), origen=r.choice(("mercadopago", "particular_tarjeta")))
        turno = c.turno(estudio, centro, antes(3, r.randint(9, 19), r.choice((0, 15, 30, 45))), reservado=antes(8, 18))
        if volumen is None:
            volumen = f"{r.uniform(2.6, 4.8):.2f}"
        muestra = c.muestra(estudio, turno, volumen=volumen, transportista=self.transportista(centro),
                            recogida=antes(1, 13), llegada=llegada)
        return estudio, muestra

    def listo_para_retirar(self, paciente, centro, *, dia_turno=1, hora=(9, 45)):
        """Estudio pagado, con turno ya cumplido en `centro` y la Muestra extraída esperando al Transportista."""
        c = self.c
        estudio = c.estudio(paciente, paciente.id_medico_alta, self.t(9, 11))
        self.estudios.append(estudio)
        self.pagado(estudio, 8)
        turno = c.turno(estudio, centro, self.t(dia_turno, *hora), reservado=self.t(6, 19))
        muestra = c.muestra(estudio, turno, volumen="3.40", transportista=None)
        return estudio, muestra

    def llegan(self, pacientes, llegada, centros, *, paso=15):
        """Muestras de `pacientes` que llegan al central desde `llegada`, cada `paso` minutos."""
        items = []
        for i, paciente in enumerate(pacientes):
            items.append(self.hasta_recibida(paciente, llegada + timedelta(minutes=paso * i),
                                             centros[i % len(centros)]))
        return items

    def centros_de(self, *claves):
        return [self.centros[k] for k in claves]

    # ------------------------------------------------------------------ casos
    def cargar(self):
        self.presupuesto_y_genes()           # A: E01–E04
        self.obra_social_y_pagos()           # B y C: E05–E18 (la parte de cada módulo la completa `flujos`)
        self.plazo_de_pago()                 # D: E19–E22
        self.turnos()                        # E: E23–E25
        self.orden_del_dia()                 # F: E26–E31
        self.sample_sets()                   # G y H: E32–E40
        self.fedex_y_resultados()            # I y J: E41–E46
        for estudio in self.estudios:
            self.c.guardar(estudio)
        return self.resumen

    def con_presupuesto(self, clave, numero, patologia, *, medico=0, alta_n=6, presupuesto_hace=None, adicionales=(),
                        **presupuesto):
        """Paciente y Estudio en Creado con el Presupuesto ya emitido (por defecto, hace 3 horas). `adicionales` son
        los Genes que agregó el Médico; el resto de los argumentos va al Presupuesto."""
        paciente = self.paciente(numero, patologia, medico=medico, alta_n=alta_n + 4)
        estudio = self.caso(clave, paciente, self.estudio(paciente, alta_n, adicionales=adicionales))
        self.c.presupuesto(estudio, presupuesto_hace or self.c.ahora - timedelta(hours=3), **presupuesto)
        return estudio

    def presupuesto_y_genes(self):
        # E01: Estudio recién dado de alta, sin Presupuesto; el Paciente tiene Información familiar (Familiograma).
        valentina = self.paciente(1, "Fabry", medico=0, alta_n=3, edad_anios=34)
        self.c.informacion_familiar(valentina, [
            {"codigo_parentesco": 1, "nombre": "Graciela", "apellido": "Ríos", "sexo": "mujer", "edad": 61,
             "diagnosticos": [self.c.patologias["Fabry"].pk]},
            {"codigo_parentesco": 2, "nombre": "Nahuel", "apellido": "Ríos", "sexo": "hombre", "edad": 29},
            {"codigo_parentesco": 3, "nombre": "Irma", "apellido": "Benedetti", "sexo": "mujer", "edad": 84,
             "fallecido": True},
        ])
        self.familiograma_pendiente.append(valentina.pk)
        self.caso("E01", valentina, self.estudio(valentina, 1))
        # E02–E04: 5, 6 y 8 Genes (el Gen obligatorio de la Patología más los que agregó el Médico). Hasta 5 Genes no
        # hay recargo; cada Gen adicional suma USD 30 (`emitir_presupuesto`).
        self.con_presupuesto("E02", 2, "Gaucher", adicionales=self.adicionales[:4])
        self.con_presupuesto("E03", 3, "Fabry", medico=1, adicionales=self.adicionales[:5])
        self.con_presupuesto("E04", 4, "Mucopolisacaridosis I", adicionales=self.adicionales[:7])

    def obra_social_y_pagos(self):
        """Estudios con el Presupuesto emitido y nada más: la Solicitud de obra social (E05–E12) y el Cupón (E15–E18)
        los crea `flujos` con los servicios del core. E13 y E14 se pagan en vivo (tarjeta y Mercado Pago)."""
        patologias = ("Fabry", "Gaucher", "ASMD", "Mucopolisacaridosis I")
        for numero in range(5, 19):
            self.con_presupuesto(f"E{numero:02d}", numero, patologias[numero % 4], medico=0)
        self.resumen["obra_social"] = "E05–E12 (la Solicitud y su decisión se crean contra el módulo)"

    def plazo_de_pago(self):
        """Plazo de 2 días calendario desde la emisión (D-40) y un plazo nuevo de 2 días, una sola vez (D-43)."""
        ahora = self.c.ahora
        # E19: emitido ayer, en plazo (vence mañana a las 23:59).
        self.con_presupuesto("E19", 19, "Fabry", presupuesto_hace=ahora - timedelta(days=1, hours=2))
        # E20: emitido hace 3 días: venció ayer; puede pedir el plazo nuevo o desistir.
        e = self.con_presupuesto("E20", 20, "Gaucher", presupuesto_hace=ahora - timedelta(days=3, hours=2))
        self.c.avisar("plazo-vencido", e)
        # E21: plazo nuevo pedido hace 3 horas (vence en 2 días).
        self.con_presupuesto("E21", 21, "ASMD", presupuesto_hace=ahora - timedelta(days=3, hours=6),
                             fecha_renovacion_plazo=ahora - timedelta(hours=3))
        # E22: plazo nuevo ya usado y vencido: no puede pagar ni avanzar (solo desistir).
        e = self.con_presupuesto("E22", 22, "Mucopolisacaridosis I", medico=1,
                                 presupuesto_hace=ahora - timedelta(days=9, hours=2),
                                 fecha_renovacion_plazo=ahora - timedelta(days=5, hours=2))
        self.c.avisar("plazo-vencido", e)

    def turnos(self):
        c = self.c
        # E23: pagado, todavía sin turno.
        p = self.paciente(23, "Fabry", alta_n=9)
        e = self.caso("E23", p, self.estudio(p, 8))
        self.pagado(e, 7, origen="mercadopago")
        # E24 y E25: turno futuro en un centro de Córdoba y en uno de Buenos Aires.
        # El turno de E25 es de noche (19:30): la agenda llega hasta las 20:00.
        for numero, centro, dias, hora, minuto in ((24, "cordoba", 2, 10, 30), (25, "laferrere", 3, 19, 30)):
            p = self.paciente(numero, "Gaucher" if numero == 24 else "ASMD", alta_n=9, medico=numero % 2)
            e = self.caso(f"E{numero}", p, self.estudio(p, 8))
            self.pagado(e, 7)
            c.turno(e, self.centros[centro], momento(habil_desde(c.dia + timedelta(days=dias)), hora, minuto),
                    reservado=self.t(1, 18))

    def orden_del_dia(self):
        """Muestras extraídas esperando a los Transportistas (hoy). Las Órdenes del día las arma `flujos` con la API
        de Recorridos: Córdoba con E26, E29 y E31 (la Orden de transp-cba, que transp-bsas no ve), Buenos Aires con E27 y
        E30. E28 tuvo su turno ayer después de armarlas: su
        Muestra se crea cuando las Órdenes ya están armadas y por eso queda fuera de la de hoy (se arma para el próximo
        día hábil)."""
        for numero, patologia, centro in ((26, "Fabry", "cordoba"), (29, "Gaucher", "villa_maria"),
                                          (31, "ASMD", "cordoba"), (27, "ASMD", "munro"),
                                          (30, "Mucopolisacaridosis I", "berisso")):
            p = self.paciente(numero, patologia, alta_n=10, medico=numero % 2)
            e, _ = self.listo_para_retirar(p, self.centros[centro])
            self.caso(f"E{numero}", p, e)
        # E28: turno ayer a las 16:00 en Mar del Plata, después de que se armaron las Órdenes de hoy (ayer a las 15:00).
        # La Muestra y el pase a «Listo para retirar» los crea `flujos` una vez armadas las Órdenes.
        p = self.paciente(28, "Gaucher", alta_n=10)
        e = self.caso("E28", p, self.estudio(p, 9))
        self.pagado(e, 8)
        self.c.turno(e, self.centros["mar_del_plata"], self.t(1, 16), reservado=self.t(3, 18))

    def sample_sets(self):
        """Lote abierto con 9 Muestras (el único: se llena en orden de llegada, sin importar la Provincia), con los
        casos de Pompe que no son urgentes, y la Muestra insuficiente que queda afuera (E39).

        La décima la trae E30 cuando transp-bsas registre la llegada (E33): el lote se completa y queda para
        empaquetar. Ninguna de las 9 llegó siendo urgente: si lo hubiera sido, el lote ya habría salido."""
        r = self.r
        c = self.c
        centros = self.centros_de("cordoba", "munro", "villa_maria", "berisso", "laferrere")
        # Fecha de llegada de cada Muestra: la edad de los bebés se mide a esa fecha.
        l32, l35, l36, l38, l37, l40 = (self.t(2, 10), self.t(2, 11), self.t(2, 12), self.t(1, 10), self.t(1, 11),
                                        self.t(1, 12))
        # E32: llegada a la central en Córdoba. E35: 5 meses con Pompe. E36: 3 meses sin Pompe. E37: adulto con Pompe.
        # E38: 4 meses exactos con Pompe (borde: menor de 4 meses es estricto). E40: 2 ml exactos (se acepta).
        p32 = self.paciente(32, "Fabry", alta_n=14, edad_anios=41)
        p35 = self.paciente(35, "Pompe", alta_n=14, nacimiento=hace_meses(l35.date(), 5), medico=1)
        p36 = self.paciente(36, "Mucopolisacaridosis I", alta_n=14, nacimiento=hace_meses(l36.date(), 3), medico=1)
        p37 = self.paciente(37, "Pompe", alta_n=14, edad_anios=36)
        p38 = self.paciente(38, "Pompe", alta_n=14, nacimiento=hace_meses(l38.date(), 4), medico=1)
        p40 = self.paciente(40, "Gaucher", alta_n=14, edad_anios=52)
        llegadas = [("E32", p32, l32, "cordoba", None), ("E35", p35, l35, "munro", None),
                    ("E36", p36, l36, "villa_maria", None), ("E38", p38, l38, "berisso", None),
                    ("E37", p37, l37, "laferrere", None), ("E40", p40, l40, "cordoba", "2.00")]
        items = []
        for clave, paciente, llegada, centro, volumen in llegadas:
            estudio, muestra = self.hasta_recibida(paciente, llegada, self.centros[centro], volumen=volumen)
            self.caso(clave, paciente, estudio)
            items.append((estudio, muestra))
        # Tres Pacientes de relleno completan las 9 Muestras (todos adultos, sin Pompe).
        for i in range(3):
            items.append(self.hasta_recibida(self.relleno(), self.t(1, 13 + i), centros[(i + 2) % len(centros)]))
        lote = c.lote([m for _, m in items], creado=min(m.fecha_llegada_central for _, m in items))
        self.resumen["lote_abierto"] = f"SS-{lote.pk:04d}: 9 de 10 Muestras (E32, E35–E38, E40 y 3 más)"
        # E39: Muestra de 1,5 ml (menos de 2 ml): no entra en ningún lote y habilita el remuestreo sin nuevo cobro.
        p39 = self.paciente(39, "Gaucher", alta_n=14, medico=0)
        e39, _ = self.hasta_recibida(p39, self.t(3, 10), self.centros["laferrere"], volumen="1.50")
        self.caso("E39", p39, e39)
        c.avisar("remuestreo", e39)

    def lote_completo(self, llegada, pacientes_nombrados, centros):
        """10 Muestras que llegan juntas en `llegada`: las primeras de los Pacientes nombrados y el resto de relleno."""
        pacientes = list(pacientes_nombrados) + [self.relleno() for _ in range(10 - len(pacientes_nombrados))]
        return self.llegan(pacientes, llegada, centros, paso=20)

    def fedex_y_resultados(self):
        c = self.c
        centros = self.centros_de("cordoba", "munro", "berisso", "villa_maria", "laferrere", "mar_del_plata")
        # --- Lote Pompe urgente (E34) con el envío programado (E41): 2 Muestras y la de una lactante de 3 meses.
        llegada_p = self.t(6, 9)
        p41 = self.paciente(41, "ASMD", alta_n=20, edad_anios=33)
        p34 = self.paciente(34, "Pompe", alta_n=20, nacimiento=hace_meses(llegada_p.date(), 3), medico=1)
        items = self.llegan([p41, self.relleno()], llegada_p, centros)
        baby = self.hasta_recibida(p34, llegada_p + timedelta(hours=1), self.centros["munro"])
        self.caso("E41", p41, items[0][0])
        self.caso("E34", p34, baby[0])
        todas = items + [baby]
        listo = baby[1].fecha_llegada_central + timedelta(minutes=1)
        lote = c.lote([m for _, m in todas], creado=min(m.fecha_llegada_central for _, m in todas), listo=listo)
        c.sellar(lote, self.t(5, 12))
        c.programar_retiro(lote, momento(habil_desde(c.dia + timedelta(days=1)), 11))      # E41: queda programado
        self.resumen["lote_pompe_urgente_programado"] = f"SS-{lote.pk:04d} (E34, E41)"

        # --- Lote lleno con el retiro de FedEx ya cumplido (E42): en viaje a la Facility.
        p42 = self.paciente(42, "Gaucher", alta_n=30)
        items = self.lote_completo(self.t(14, 10), [p42], centros)
        self.caso("E42", p42, items[0][0])
        lote = c.lote([m for _, m in items], creado=items[0][1].fecha_llegada_central,
                      listo=items[-1][1].fecha_llegada_central + timedelta(minutes=1))
        c.sellar(lote, self.t(13, 12))
        c.programar_retiro(lote, self.t(11, 11))
        c.localizar(lote, [e for e, _ in items], [m for _, m in items], L.EN_VIAJE_FACILITY,
                    "En viaje a la Facility de secuenciación", self.t(11, 11))
        self.resumen["lote_en_viaje"] = f"SS-{lote.pk:04d} (E42)"

        # --- Lote que llegó a Corea (E43) y sus etapas posteriores (E44–E46).
        # E46 es el Paciente de E17: ya fue informado y pagó con el cupón que después intenta reutilizar.
        pacientes = [self.paciente(n, p, alta_n=40, medico=n % 2, edad_anios=30 + n)
                     for n, p in ((43, "Fabry"), (44, "Gaucher"), (45, "ASMD"))] + [self.pacientes["E17"]]
        items = self.lote_completo(self.t(26, 10), pacientes, centros)
        for clave, (estudio, _) in zip(("E43", "E44", "E45", "E46"), items):
            self.caso(clave, pacientes[int(clave[1:]) - 43], estudio)
        lote = c.lote([m for _, m in items], creado=items[0][1].fecha_llegada_central,
                      listo=items[-1][1].fecha_llegada_central + timedelta(minutes=1))
        c.sellar(lote, self.t(25, 12))
        c.programar_retiro(lote, self.t(23, 11))
        estudios, muestras = [e for e, _ in items], [m for _, m in items]
        c.localizar(lote, estudios, muestras, L.EN_VIAJE_FACILITY, "En viaje a la Facility de secuenciación",
                    self.t(23, 11))
        c.localizar(lote, estudios, muestras, L.PROCESANDO_FACILITY,
                    "Siendo procesado en la Facility de secuenciación", self.t(20, 9))
        # E43 y el 5.º siguen en la Facility. El resto ya tiene los datos crudos y avanzó distinto.
        etapas = {1: "datos", 2: "analisis", 3: "informado+", 5: "datos", 6: "analisis0", 7: "informado-",
                  8: "informado+", 9: "datos"}
        for i, estudio in enumerate(estudios):
            etapa = etapas.get(i)
            if etapa is None:
                continue
            c.datos_crudos(estudio, self.t(10 - i % 3, 10))
            if etapa == "datos":
                if i == 1:
                    c.avisar("datos-crudos", estudio)        # E44: el Bioinformático recibe el aviso
                continue
            c.tomar(estudio, self.bio, self.t(8, 9))
            c.registrar_variantes(estudio, 0 if etapa == "analisis0" else 1 if etapa == "analisis" else 2)
            if etapa.startswith("informado"):
                c.informar(estudio, self.t(4 + i % 3, 16), "Positivo" if etapa == "informado+" else "Negativo",
                           avisar=(i == 3))                  # E46: aviso de informe disponible
        self.resumen["lote_en_la_facility"] = f"SS-{lote.pk:04d} (E43–E46)"
