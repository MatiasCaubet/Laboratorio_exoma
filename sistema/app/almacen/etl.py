"""ETL del almacén de datos (D-41; CT del 2026-12-06): extrae de la base operativa, transforma a las dimensiones y
hechos del esquema estrella y carga reemplazando todas las tablas `dw_*` en una sola transacción.

CT: carga completa con reemplazo. Así una corrección o un borrado en la base operativa se refleja en la carga
siguiente y no quedan filas huérfanas. Las condiciones derivadas («próxima acción», antigüedad, Pompe urgente de hoy)
se calculan respecto del momento de la carga, que queda registrado en `Carga`. Nada de esto escribe en la base
operativa. Retención de las cargas y uso secundario de los datos: zona 23, pendiente.
"""
from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db import connections, transaction
from django.db.models import Count, Max, Min
from django.utils import timezone

from estudios.estados import EstadoEstudio
from estudios.models import (
    CambioDeEstado, DiagnosticoPresuntivo, Estudio, Investiga, Patologia, Presentar, SeAsocia, SeCaracteriza,
    SeRegistran,
)
from estudios.reglas import es_pompe_urgente
from extracciones import calendario
from extracciones.models import CentroDeExtraccion, Muestra, Provincia, Turno
from gestion_economica.models import Autorizacion, Cupon, Pago, Presupuesto
from logistica.models import CAPACIDAD_LOTE, CambioEstadoSampleSet, OrdenDelDia, Recorre, SampleSet
from . import extraccion as q
from notificaciones.models import Aviso
from notificaciones.queries import resumen_bandeja
from pacientes.models import Paciente
from resultados.models import Informe
from usuarios.models import Declara, Usuario
from usuarios.roles import PACIENTE

from . import jerarquias as j
from . import models as m
from metricas.catalogo import PERIODO_MAXIMO_DIAS

from .proxima_accion import armar_contexto, proxima_accion
from .router import alias_almacen

logger = logging.getLogger("almacen")
E = EstadoEstudio
L = Muestra.EstadoLogistico
DIAS_FUTUROS = 180

ETAPAS = j.ETAPA_Y_FASE         # estado → (etapa, fase, orden)

# Orden de vaciado: primero lo que referencia, después las dimensiones.
TABLAS = (
    m.AgregadoTurnosDia, m.AgregadoMuestrasDia, m.AgregadoIngresosDia, m.AgregadoEstudiosDia,
    m.HechoBandeja, m.HechoCatalogo, m.HechoCupon, m.HechoUsuario, m.HechoAviso, m.HechoVariante, m.HechoOrden,
    m.HechoLote, m.HechoMuestra, m.HechoTurno, m.HechoAutorizacion, m.HechoPago, m.HechoPresupuesto,
    m.HechoSintoma, m.HechoPresuntivo, m.HechoPaciente, m.HechoTramo, m.PuenteEstudioPatologia, m.HechoEstudio,
    m.PuenteMedicoEspecialidad, m.DimPersonal, m.DimRol, m.DimEdad, m.DimEstado, m.DimCentro, m.DimPatologia,
    m.DimFecha,
)


# ------------------------------------------------------------------ utilidades de transformación
def id_fecha(valor) -> int | None:
    if valor is None:
        return None
    dia = timezone.localtime(valor).date() if isinstance(valor, datetime) else valor
    return dia.year * 10000 + dia.month * 100 + dia.day


def nombre_centro(ubicacion: str) -> str:
    """Nombre corto del Centro: sin el prefijo genérico ni la dirección entre paréntesis."""
    corto = re.sub(r"\s*\(.*\)\s*$", "", ubicacion or "").strip()
    return re.sub(r"^Centro de extracci[oó]n\s+", "", corto, flags=re.IGNORECASE) or ubicacion


def neto(importe: Decimal, origen: str, porcentaje) -> Decimal:
    """El Pago de Mercado Pago ya guarda el neto; el particular con cupón guarda el bruto y se le descuenta el
    porcentaje del cupón. Moneda: USD, la del Presupuesto."""
    if porcentaje is None or origen == "mercadopago":
        return Decimal(importe)
    return (Decimal(importe) * (1 - Decimal(porcentaje) / 100)).quantize(Decimal("0.01"))


medio_de_pago = j.medio_de_pago


class Cargador:
    """Arma todas las filas en memoria y las inserta con `bulk_create` (el volumen de un laboratorio es chico)."""

    def __init__(self, ahora: datetime):
        self.ahora = ahora
        self.hoy = timezone.localdate(ahora)
        self.filas: dict[str, int] = {}
        self.alias = alias_almacen()

    def guardar(self, modelo, objetos):
        objetos = list(objetos)
        modelo.objects.using(self.alias).bulk_create(objetos, batch_size=1000)
        self.filas[modelo._meta.db_table] = len(objetos)
        return objetos

    # ------------------------------------------------------------- dimensiones
    def fechas(self):
        """Cubre todas las fechas que usan los hechos (mínimo y máximo de cada una), además de todo el período elegible
        hacia atrás y 180 días hacia adelante. Una fecha fuera de la dimensión haría fallar la carga por la FK."""
        fuentes = (
            (Estudio, "fecha_creacion"), (Estudio, "fecha_recepcion_datos_crudos"), (Usuario, "fecha_creacion"),
            (Paciente, "fecha_creacion"), (Presupuesto, "fecha_creacion"), (Pago, "fecha_creacion"),
            (Autorizacion, "fecha_creacion"), (Turno, "fecha_hora"), (Turno, "fecha_creacion"),
            (Muestra, "fecha_creacion"), (Muestra, "fecha_recogida"), (Muestra, "fecha_llegada_central"),
            (SampleSet, "fecha_creacion"), (SampleSet, "fecha_listo_envio"), (Informe, "fecha_publicacion"),
            (CambioDeEstado, "fecha_creacion"), (CambioEstadoSampleSet, "fecha_creacion"), (OrdenDelDia, "fecha"),
            (Aviso, "fecha_envio"), (Cupon, "fecha_creacion"),
        )
        dias = []
        for modelo, campo in fuentes:
            extremos = modelo.objects.aggregate(minimo=Min(campo), maximo=Max(campo))
            dias += [timezone.localtime(v).date() if isinstance(v, datetime) else v
                     for v in extremos.values() if v is not None]
        inicio = min(dias + [self.hoy - timedelta(days=PERIODO_MAXIMO_DIAS)])   # todo el período elegible
        fin = max(dias + [self.hoy + timedelta(days=DIAS_FUTUROS)])
        # Copia local preparada antes de la transacción (cargar); una sola lectura para todo el rango.
        feriados = {d for d, _ in calendario.feriados_entre(inicio, fin, consultar=False)}
        filas, dia = [], inicio
        while dia <= fin:
            feriado = dia in feriados
            filas.append(m.DimFecha(
                id_fecha=id_fecha(dia), fecha=dia, anio=dia.year, semestre=1 if dia.month <= 6 else 2,
                trimestre=(dia.month - 1) // 3 + 1, mes=dia.month,
                clave_semestre=f"{dia.year}-S{1 if dia.month <= 6 else 2}",
                clave_trimestre=f"{dia.year}-T{(dia.month - 1) // 3 + 1}", clave_mes=f"{dia.year}-{dia.month:02d}",
                semana_inicio=dia - timedelta(days=dia.weekday()), dia_semana=dia.weekday(),
                es_habil=dia.weekday() < 5 and not feriado, es_feriado=feriado))
            dia += timedelta(days=1)
        self.guardar(m.DimFecha, filas)

    def dimensiones(self):
        self.guardar(m.DimPatologia, (m.DimPatologia(id_patologia=p, nombre=n, grupo=j.grupo_y_familia(n)[0],
                                                     familia=j.grupo_y_familia(n)[1])
                                      for p, n in Patologia.objects.values_list("id_patologia", "nombre")))
        self.guardar(m.DimCentro, (
            # D-45: el Centro tiene nombre propio; los cargados antes solo tienen la ubicación.
            m.DimCentro(id_centro=c, nombre=nombre_centro(n or u), provincia=p or "Sin provincia",
                        region=j.region_de(p))
            for c, n, u, p in CentroDeExtraccion.objects.values_list("id_centro", "nombre", "ubicacion",
                                                                     "id_provincia__nombre")))
        self.guardar(m.DimEstado, (m.DimEstado(estado=e.value, etapa=ETAPAS[e][0], fase=ETAPAS[e][1],
                                               orden=ETAPAS[e][2]) for e in E))
        self.guardar(m.DimEdad, [m.DimEdad(rango=r, grupo=g, orden=o) for r, g, o in (*j.RANGOS_EDAD, j.SIN_EDAD)])
        from usuarios.roles import ROLES
        roles = set(ROLES) | set(Usuario.objects.values_list("id_rol__nombre", flat=True).distinct())
        self.guardar(m.DimRol, [m.DimRol(rol=r, tipo=j.tipo_de_rol(r)) for r in sorted(r for r in roles if r)]
                     + [m.DimRol(rol="Sin rol", tipo=j.SIN_CLASIFICAR)])
        especialidades = defaultdict(list)
        for id_u, esp in Declara.objects.order_by("id_especialidad__nombre").values_list(
                "id_usuario", "id_especialidad__nombre"):
            especialidades[id_u].append(esp)
        provincia_cubierta = {}
        for id_u, prov in Provincia.objects.filter(
                id_usuario__isnull=False).values_list("id_usuario", "nombre"):
            provincia_cubierta.setdefault(id_u, prov)          # S07: un Transportista por Provincia
        personal = []
        for pk, nom, ape, rol, alta in (Usuario.objects.exclude(id_rol__nombre=PACIENTE).values_list(
                "pk", "id_persona__nombre", "id_persona__apellido", "id_rol__nombre", "fecha_creacion")):
            prov = provincia_cubierta.get(pk, "")
            personal.append(m.DimPersonal(id_personal=pk, nombre=f"{ape}, {nom}", rol=rol,
                                          especialidad=(especialidades.get(pk) or [""])[0],
                                          provincia=prov, region=j.region_de(prov) if prov else "",
                                          fecha_alta_id=id_fecha(alta)))
        self.guardar(m.DimPersonal, personal)
        self.personal = {p.id_personal for p in personal}
        self.guardar(m.PuenteMedicoEspecialidad, (
            m.PuenteMedicoEspecialidad(personal_id=pk, especialidad=esp)
            for pk, lista in especialidades.items() if pk in self.personal for esp in lista))

    def _personal(self, pk):
        return pk if pk in self.personal else None

    # ------------------------------------------------------------- estudios y tramos
    def estudios(self):
        estudios = list(Estudio.objects.select_related("id_paciente").prefetch_related("investiga_set__id_patologia"))
        ids = [e.id_estudio for e in estudios]
        presupuesto = dict(Presupuesto.objects.values("id_estudio").annotate(f=Min("fecha_creacion"))
                           .values_list("id_estudio", "f"))
        primer_turno = dict(Turno.objects.filter(cancelado=False).values("id_estudio")
                            .annotate(f=Min("fecha_creacion")).values_list("id_estudio", "f"))
        primera_muestra = dict(Muestra.objects.values("id_turno__id_estudio").annotate(f=Min("fecha_creacion"))
                               .values_list("id_turno__id_estudio", "f"))
        muestras_por_estudio = Counter(Muestra.objects.values_list("id_turno__id_estudio", flat=True))
        envio = q.primer_cambio_por_estudio(E.EN_VIAJE)
        toma = q.primer_cambio_por_estudio(E.EN_ANALISIS)
        informe = dict(Informe.objects.values("id_estudio").annotate(f=Min("fecha_publicacion"))
                       .values_list("id_estudio", "f"))
        # Retorno a pago (D-16): un cambio a Por pagar POSTERIOR a un Turno sacado del mismo Estudio. El historial
        # del core no registra Creado → Por pagar, así que no se resta un «primer» cambio (CT).
        retornos, con_turno = Counter(), set()
        for id_e, estado in (CambioDeEstado.objects.filter(estado__in=(E.TURNO_SACADO, E.POR_PAGAR))
                             .order_by("fecha_creacion", "pk").values_list("id_estudio", "estado")):
            if estado == E.TURNO_SACADO:
                con_turno.add(id_e)
            elif id_e in con_turno:
                retornos[id_e] += 1
        # Centro del Estudio: el de su último turno no cancelado. Para la ubicación del Paciente, el del primero.
        centro, primer_centro = {}, {}
        for id_e, id_c, hora in (Turno.objects.filter(cancelado=False).order_by("fecha_hora", "pk")
                                 .values_list("id_estudio", "id_centro_de_extraccion", "fecha_hora")):
            centro[id_e] = id_c
            primer_centro.setdefault(id_e, (hora, id_c))
        activos = [e for e in estudios if e.estado != E.INFORMADO]
        desde = q.desde_cuando_en_estado(estudios)
        ctx = armar_contexto([e.id_estudio for e in activos], ahora=self.ahora)

        def pompe(estudio, dia):
            try:
                return es_pompe_urgente(estudio, fecha_referencia=dia)
            except ValueError:
                return False

        hechos = []
        for e in estudios:
            i = e.id_estudio
            accion, responsable = proxima_accion(e, ctx) if e.estado != E.INFORMADO else ("", "")
            hechos.append(m.HechoEstudio(
                fecha_alta_id=id_fecha(e.fecha_creacion),
                fecha_presupuesto_id=id_fecha(presupuesto.get(i)), fecha_primer_turno_id=id_fecha(primer_turno.get(i)),
                fecha_muestra_id=id_fecha(primera_muestra.get(i)), fecha_envio_facility_id=id_fecha(envio.get(i)),
                fecha_datos_crudos_id=id_fecha(e.fecha_recepcion_datos_crudos), fecha_toma_id=id_fecha(toma.get(i)),
                fecha_informe_id=id_fecha(informe.get(i)), estado_id=e.estado,
                medico_id=self._personal(e.id_usuario_id), bioinformatico_id=self._personal(e.id_bioinformatico_id),
                centro_id=centro.get(i), resultado=e.resultado or "", modalidad=e.modalidad_economica or "",
                edad_id=j.rango_etario(e.id_paciente.fecha_nacimiento, timezone.localtime(e.fecha_creacion).date()),
                tipo_sospecha=e.id_paciente.tipo_sospecha or "",
                pompe_urgente_alta=pompe(e, timezone.localtime(e.fecha_creacion).date()),
                pompe_urgente_hoy=e.estado != E.INFORMADO and pompe(e, self.hoy),
                dias_alta_turno=q.dias_entre(e.fecha_creacion, primer_turno.get(i)),
                dias_alta_informe=q.dias_entre(e.fecha_creacion, informe.get(i)),
                dias_envio_datos=q.dias_entre(envio.get(i), e.fecha_recepcion_datos_crudos),
                dias_datos_toma=q.dias_entre(e.fecha_recepcion_datos_crudos, toma.get(i)),
                dias_toma_informe=q.dias_entre(toma.get(i), informe.get(i)),
                dias_en_estado=q.dias_entre(desde.get(i), self.ahora) if e.estado != E.INFORMADO else None,
                retornos_a_pago=retornos.get(i, 0),
                remuestreos=max(0, muestras_por_estudio.get(i, 0) - 1),
                accion=accion, responsable=responsable))
        guardados = self.guardar(m.HechoEstudio, hechos)
        # bulk_create devuelve las PK en PostgreSQL y SQLite: el puente se arma en memoria, sin clave natural.
        por_origen = {e.id_estudio: h.pk for e, h in zip(estudios, guardados)}
        self.guardar(m.PuenteEstudioPatologia, (
            m.PuenteEstudioPatologia(estudio_id=por_origen[i], patologia_id=p)
            for i, p in Investiga.objects.filter(id_estudio__in=ids).values_list("id_estudio", "id_patologia")))
        self.informe = informe
        self.toma = toma
        self.envio = envio
        self.primer_turno = primer_turno
        self.centro_paciente = {}
        turnos_iniciales = sorted((primer_centro[e.id_estudio], e.id_paciente_id)
                                  for e in estudios if e.id_estudio in primer_centro)
        for (_, id_centro), id_paciente in turnos_iniciales:
            self.centro_paciente.setdefault(id_paciente, id_centro)

    def tramos(self):
        """Propuesta §3.1.2: tramos medibles con fechas propias de cada entidad (no los administrativos ni E13→E14)."""
        filas = []

        def agregar(orden, nombre, pares):
            for inicio, fin in pares:
                dias = q.dias_entre(inicio, fin)
                if dias is not None:
                    filas.append(m.HechoTramo(tramo=nombre, orden=orden, fase=j.FASE_TRAMO[orden],
                                              fecha_fin_id=id_fecha(fin), dias=dias))

        alta = dict(Estudio.objects.values_list("id_estudio", "fecha_creacion"))
        agregar(1, "Alta → Turno reservado", [(alta.get(i), f) for i, f in self.primer_turno.items()])
        muestras = list(Muestra.objects.values_list("id_turno__fecha_hora", "fecha_creacion", "fecha_recogida",
                                                    "fecha_llegada_central", "id_sample_set__fecha_listo_envio"))
        agregar(2, "Turno → Muestra lista para retirar", [(t, c) for t, c, *_ in muestras])
        agregar(3, "Recogida → Llegada al central", [(r, ll) for _, _, r, ll, _ in muestras])
        agregar(4, "Llegada → Lote listo para envío", [(ll, s) for _, _, _, ll, s in muestras])
        lotes = list(SampleSet.objects.values_list("pk", "fecha_listo_envio", "fecha_autorizacion_ministerio"))
        agregar(5, "Lote listo → Autorización del Ministerio", [(s, a) for _, s, a in lotes])
        sellado = dict(CambioEstadoSampleSet.objects.filter(sellado=True).values("sample_set")
                       .annotate(f=Min("fecha_creacion")).values_list("sample_set", "f"))
        agregar(6, "Autorización → Sellado", [(a, sellado.get(pk)) for pk, _, a in lotes])
        estudios_lote = defaultdict(list)
        for id_lote, id_e in Muestra.objects.filter(id_sample_set__isnull=False).values_list(
                "id_sample_set", "id_turno__id_estudio"):
            estudios_lote[id_lote].append(self.envio.get(id_e))
        agregar(7, "Sellado → Retiro de FedEx",
                [(sellado.get(pk), min((f for f in estudios_lote[pk] if f), default=None)) for pk, _, _ in lotes])
        recepcion = dict(Estudio.objects.filter(fecha_recepcion_datos_crudos__isnull=False)
                         .values_list("id_estudio", "fecha_recepcion_datos_crudos"))
        agregar(8, "En viaje → Datos crudos recibidos", [(self.envio.get(i), f) for i, f in recepcion.items()])
        agregar(9, "Datos crudos → Toma", [(f, self.toma.get(i)) for i, f in recepcion.items()])
        agregar(10, "Toma → Informado", [(f, self.informe.get(i)) for i, f in self.toma.items()])
        self.guardar(m.HechoTramo, filas)

    # ------------------------------------------------------------- pacientes y clínica
    def pacientes(self):
        pacientes = list(Paciente.objects.values_list("pk", "fecha_creacion", "id_medico_alta", "tipo_sospecha",
                                                      "fecha_nacimiento"))
        alta = {pk: id_fecha(f) for pk, f, *_ in pacientes}
        self.guardar(m.HechoPaciente, (
            m.HechoPaciente(fecha_alta_id=alta[pk], medico_alta_id=self._personal(med),
                            edad_id=j.rango_etario(nac, timezone.localtime(f).date()),
                            centro_id=self.centro_paciente.get(pk), tipo_sospecha=tipo or "")
            for pk, f, med, tipo, nac in pacientes))
        self.guardar(m.HechoPresuntivo, (
            m.HechoPresuntivo(fecha_alta_id=alta[p], patologia_id=pat)
            for p, pat in DiagnosticoPresuntivo.objects.values_list("id_paciente", "id_patologia") if p in alta))
        tipos = defaultdict(set)
        for sintoma, tipo in SeCaracteriza.objects.values_list("id_sintoma", "tipo"):
            tipos[sintoma].add(tipo)

        def tipo_catalogo(sintoma):
            if "Cardinal" in tipos.get(sintoma, ()):
                return "Cardinal de alguna patología"
            return "Solo secundario" if tipos.get(sintoma) else "Fuera del catálogo"
        self.guardar(m.HechoSintoma, (
            m.HechoSintoma(fecha_alta_id=alta[p], sintoma=s, tipo_catalogo=tipo_catalogo(id_s))
            for p, id_s, s in Presentar.objects.values_list("id_paciente", "id_sintoma", "id_sintoma__termino_preferido")
            if p in alta))
        variantes = []
        for e, c in SeRegistran.objects.values_list("id_estudio", "clasificacion"):
            etiqueta, grupo = j.clasificacion_acmg(c)
            variantes.append(m.HechoVariante(fecha_id=id_fecha(self.informe.get(e)), clasificacion=etiqueta,
                                             grupo=grupo))
        self.guardar(m.HechoVariante, variantes)
        cardinales = q.conteo_por(SeCaracteriza.objects.filter(tipo="Cardinal"), "id_patologia")
        secundarios = q.conteo_por(SeCaracteriza.objects.filter(tipo="Secundario"), "id_patologia")
        genes = q.conteo_por(SeAsocia.objects.all(), "id_patologia")
        self.guardar(m.HechoCatalogo, (
            m.HechoCatalogo(patologia_id=p, cardinales=cardinales.get(p, 0), secundarios=secundarios.get(p, 0),
                            genes=genes.get(p, 0))
            for p in Patologia.objects.values_list("id_patologia", flat=True)))

    # ------------------------------------------------------------- economía
    def economia(self):
        estudio = dict(Estudio.objects.values_list("id_estudio", "estado"))
        medico = dict(Estudio.objects.values_list("id_estudio", "id_usuario"))
        retornos = q.ultimo_cambio_por_estudio(E.POR_PAGAR)
        pagos = list(Pago.objects.values_list("id_estudio", "fecha_creacion", "importe", "origen",
                                              "id_cupon__porcentaje_descuento", "cuotas_totales", "id_cupon"))
        filas_pago = []
        for e, f, imp, o, pct, c, cup in pagos:
            etiqueta, plazo, modalidad = j.plazo_y_modalidad(c or 1)
            filas_pago.append(m.HechoPago(
                fecha_id=id_fecha(f), medico_id=self._personal(medico.get(e)), medio=medio_de_pago(o),
                via=j.VIA_PARTICULAR, importe_neto=neto(imp, o, pct), cuotas=c or 1, cuotas_etiqueta=etiqueta,
                plazo=plazo, modalidad=modalidad, con_cupon=cup is not None))
        self.guardar(m.HechoPago, filas_pago)
        decisiones = defaultdict(list)
        for e, f, r in Autorizacion.objects.order_by("fecha_creacion", "pk").values_list(
                "id_estudio", "fecha_creacion", "resultado"):
            decisiones[e].append((f, r))
        autorizaciones = []
        for e, lista in decisiones.items():
            for n, (f, r) in enumerate(lista):
                autorizaciones.append(m.HechoAutorizacion(fecha_id=id_fecha(f), resultado=r, es_ultima=n == len(lista) - 1))
        self.guardar(m.HechoAutorizacion, autorizaciones)
        pagos_por_estudio = defaultdict(list)
        for e, f, *_ in pagos:
            pagos_por_estudio[e].append(f)
        presupuestos = []
        for e, f, imp in Presupuesto.objects.values_list("id_estudio", "fecha_creacion", "importe"):
            autorizada = [d for d, r in decisiones.get(e, []) if r == Autorizacion.Resultado.AUTORIZADA]
            habilitaciones = sorted(pagos_por_estudio.get(e, []) + autorizada)
            corte = retornos.get(e)
            pago_vigente = any(corte is None or p > corte for p in pagos_por_estudio.get(e, []))
            presupuestos.append(m.HechoPresupuesto(
                fecha_id=id_fecha(f), importe=imp, habilitado=bool(habilitaciones),
                dias_hasta_habilitacion=q.dias_entre(f, habilitaciones[0]) if habilitaciones else None,
                en_pipeline=(estudio.get(e) in (E.CREADO, E.POR_PAGAR) and e not in decisiones and not pago_vigente)))
        self.guardar(m.HechoPresupuesto, presupuestos)
        cupones = []
        for est, med, venc, pct, creado in Cupon.objects.values_list(
                "estado", "id_medico", "fecha_vencimiento", "porcentaje_descuento", "fecha_creacion"):
            vencido = bool(venc and venc < self.ahora)
            cupones.append(m.HechoCupon(
                fecha_creacion_id=id_fecha(creado), estado=j.ESTADOS_CUPON.get(est, est),
                situacion=j.situacion_cupon(est, vencido), medico_id=self._personal(med), vencido=vencido,
                porcentaje=pct or 0, banda=j.banda_descuento(pct)))
        self.guardar(m.HechoCupon, cupones)

    # ------------------------------------------------------------- extracciones y logística
    def extracciones(self):
        turnos = list(Turno.objects.values_list("fecha_hora", "fecha_creacion", "id_centro_de_extraccion",
                                                "cancelado", "inasistencia"))
        self.guardar(m.HechoTurno, (
            m.HechoTurno(fecha_id=id_fecha(f), fecha_reserva_id=id_fecha(r), centro_id=c,
                         hora=timezone.localtime(f).hour, franja=j.franja_horaria(timezone.localtime(f).hour),
                         cancelado=can, inasistencia=ina,
                         dias_espera=q.dias_entre(r, f))
            for f, r, c, can, ina in turnos))
        muestras = list(Muestra.objects.values_list(
            "fecha_creacion", "fecha_llegada_central", "fecha_recogida", "id_turno__fecha_hora",
            "id_turno__id_centro_de_extraccion", "id_transportista", "estado_logistico", "volumen_ml"))
        self.guardar(m.HechoMuestra, (
            m.HechoMuestra(fecha_toma_id=id_fecha(c), fecha_llegada_id=id_fecha(ll), centro_id=cen,
                           transportista_id=self._personal(tr), estado_logistico=est,
                           ubicacion=j.ubicacion_muestra(est)[0], orden_estado=j.ubicacion_muestra(est)[1],
                           volumen_ml=vol,
                           insuficiente=None if vol is None else vol < 2, dias_traslado=q.dias_entre(rec, ll),
                           dias_turno_recogida=q.dias_entre(t, rec))
            for c, ll, rec, t, cen, tr, est, vol in muestras))
        lotes = []
        for lote in SampleSet.objects.annotate(n=Count("muestras")):
            etapa = self._etapa_lote(lote)
            lotes.append(m.HechoLote(
                fecha_creacion_id=id_fecha(lote.fecha_creacion), fecha_listo_id=id_fecha(lote.fecha_listo_envio),
                cantidad=lote.n, abierto=lote.fecha_listo_envio is None, completo=lote.n >= CAPACIDAD_LOTE,
                etapa=etapa, fase=j.FASE_LOTE.get(etapa, j.SIN_CLASIFICAR),
                dias_abierto=q.dias_entre(lote.fecha_creacion, self.ahora) if lote.fecha_listo_envio is None else None,
                conciliar_fedex=lote.fecha_hora_retiro_fedex is not None and lote.id_retiro_fedex is None,
                conciliar_ministerio=lote.fecha_autorizacion_ministerio is None and bool(lote.archivo_csv)))
        self.guardar(m.HechoLote, lotes)
        recogidas = defaultdict(list)
        for tr, rec, cen, ll in Muestra.objects.filter(fecha_recogida__isnull=False).values_list(
                "id_transportista", "fecha_recogida", "id_turno__id_centro_de_extraccion", "fecha_llegada_central"):
            recogidas[(tr, cen)].append((rec, ll is not None))
        centros_orden = defaultdict(list)
        for orden, centro in Recorre.objects.values_list("id_orden_del_dia", "id_centro_de_extraccion"):
            centros_orden[orden].append(centro)
        ordenes = []
        for orden in OrdenDelDia.objects.all():
            if orden.cancelada:
                continue
            centros = centros_orden.get(orden.pk, [])
            # D-53: como `logistica.queries.recogidas_de_orden`, desde la fecha de la Orden hasta su cierre.
            del_recorrido = [llego for c in centros for rec, llego in recogidas.get((orden.id_usuario_id, c), ())
                             if timezone.localtime(rec).date() >= orden.fecha
                             and (orden.cerrado_en is None or rec <= orden.cerrado_en)]
            ordenes.append(m.HechoOrden(
                fecha_id=id_fecha(orden.fecha), fecha_cierre_id=id_fecha(orden.cerrado_en),
                transportista_id=self._personal(orden.id_usuario_id), centros=len(centros),
                recogidas=len(del_recorrido), entregadas=sum(del_recorrido)))
        self.guardar(m.HechoOrden, ordenes)

    @staticmethod
    def _etapa_lote(lote) -> str:
        if lote.fecha_listo_envio is None:
            return "Abierto (llenándose)"
        if lote.fecha_autorizacion_ministerio is None:
            return "Sin autorización del Ministerio"
        if not lote.sellado:
            return "Autorizado sin sellar"
        if lote.id_retiro_fedex is None:
            return "Sellado sin retiro"
        if lote.localizacion == L.EN_VIAJE_FACILITY:
            return "En viaje a la Facility"
        return "Retiro programado"

    # ------------------------------------------------------------- sistema
    def sistema(self):
        self.guardar(m.HechoAviso, (
            m.HechoAviso(fecha_id=id_fecha(f), evento=ev, proceso=j.PROCESO_AVISO.get(ev, "Otros"), canal=can,
                         rol_id=rol or "Sin rol")
            # Solo los aceptados por el módulo de avisos (CT 2026-12-09): un fallido se reintenta y no se cuenta dos veces.
            for f, ev, can, rol in Aviso.objects.filter(estado=Aviso.Estado.ENVIADO)
            .values_list("fecha_envio", "evento", "canal", "id_usuario__id_rol__nombre")))
        self.guardar(m.HechoUsuario, (
            m.HechoUsuario(rol_id=rol or "Sin rol", fecha_alta_id=id_fecha(alta), dias_desde_ultimo_acceso=q.dias_entre(ultimo, self.ahora),
                           sin_primer_acceso=debe)
            for rol, alta, ultimo, debe in Usuario.objects.values_list(
                "id_rol__nombre", "fecha_creacion", "last_login", "debe_cambiar_contrasena")))
        self.guardar(m.HechoBandeja, (m.HechoBandeja(grupo=g["nombre"], area=j.AREA_BANDEJA.get(g["nombre"], "Otros"),
                                                     cantidad=g["cantidad"])
                                      for g in resumen_bandeja()))

    # ------------------------------------------------------------- agregados diarios
    def agregados(self):
        alias = self.alias
        estudios = defaultdict(lambda: [0, 0, 0])
        for alta, inf, crudos in m.HechoEstudio.objects.using(alias).values_list(
                "fecha_alta_id", "fecha_informe_id", "fecha_datos_crudos_id"):
            estudios[alta][0] += 1
            if inf:
                estudios[inf][1] += 1
            if crudos:
                estudios[crudos][2] += 1
        self.guardar(m.AgregadoEstudiosDia, (
            m.AgregadoEstudiosDia(fecha_id=f, solicitados=a, informados=i, datos_crudos=c)
            for f, (a, i, c) in estudios.items()))
        ingresos = defaultdict(lambda: [0, Decimal(0)])
        for f, medio, via, imp in m.HechoPago.objects.using(alias).values_list("fecha_id", "medio", "via",
                                                                               "importe_neto"):
            ingresos[(f, medio, via)][0] += 1
            ingresos[(f, medio, via)][1] += imp
        self.guardar(m.AgregadoIngresosDia, (
            m.AgregadoIngresosDia(fecha_id=f, medio=medio, via=via, pagos=n, monto=monto)
            for (f, medio, via), (n, monto) in ingresos.items()))
        muestras = defaultdict(lambda: [0, 0, 0])
        for f, c, ins in m.HechoMuestra.objects.using(alias).values_list("fecha_toma_id", "centro_id", "insuficiente"):
            muestras[(f, c)][0] += 1
            muestras[(f, c)][1] += ins is not None
            muestras[(f, c)][2] += ins is True
        self.guardar(m.AgregadoMuestrasDia, (
            m.AgregadoMuestrasDia(fecha_id=f, centro_id=c, muestras=a, con_volumen=b, insuficientes=d)
            for (f, c), (a, b, d) in muestras.items()))
        turnos = defaultdict(lambda: [0, 0, 0])
        for f, c, can, ina in m.HechoTurno.objects.using(alias).values_list(
                "fecha_id", "centro_id", "cancelado", "inasistencia"):
            turnos[(f, c)][0] += not can
            turnos[(f, c)][1] += can
            turnos[(f, c)][2] += ina
        self.guardar(m.AgregadoTurnosDia, (
            m.AgregadoTurnosDia(fecha_id=f, centro_id=c, turnos=a, cancelados=b, inasistencias=d)
            for (f, c), (a, b, d) in turnos.items()))


# Clave del bloqueo de PostgreSQL que serializa las cargas (cualquier entero fijo y propio de esta app).
CLAVE_BLOQUEO = 33_2026_12


def _bloquear(alias: str) -> None:
    """Serializa las cargas: dos a la vez (primer uso con varias pestañas, botón y tarea programada) fallarían por
    unicidad o por PROTECT. En PostgreSQL toma un advisory lock de la transacción; SQLite ya serializa escrituras."""
    conexion = connections[alias]
    if conexion.vendor == "postgresql":
        with conexion.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [CLAVE_BLOQUEO])


def cargar(ahora: datetime | None = None, *, solo_si_vacio: bool = False) -> m.Carga:
    """Reemplaza el contenido del almacén en una transacción, con las cargas serializadas.

    Con `solo_si_vacio` (primer uso), si al tomar el bloqueo ya hay una carga exitosa la devuelve sin repetirla: las
    consultas que llegan juntas esperan a la primera y reutilizan su resultado. Una carga fallida queda registrada
    y el almacén queda como estaba."""
    alias = alias_almacen()
    inicio = ahora or timezone.now()
    # Calendario oficial de feriados (D-42) fuera de la transacción: todos los años del período del tablero.
    hoy = timezone.localtime(inicio).date()
    primero, ultimo = (hoy - timedelta(days=PERIODO_MAXIMO_DIAS)).year, (hoy + timedelta(days=DIAS_FUTUROS)).year
    calendario.preparar(*(date(a, 1, 1) for a in range(primero, ultimo + 1)), todos_los_anios=True)
    try:
        with transaction.atomic(using=alias):
            _bloquear(alias)
            if solo_si_vacio:
                existente = ultima_carga()
                if existente is not None:
                    return existente
            cargador = Cargador(ahora or timezone.now())
            for tabla in TABLAS:
                tabla.objects.using(alias).all().delete()
            cargador.fechas()
            cargador.dimensiones()
            cargador.estudios()
            cargador.tramos()
            cargador.pacientes()
            cargador.economia()
            cargador.extracciones()
            cargador.sistema()
            cargador.agregados()
            return m.Carga.objects.using(alias).create(inicio=cargador.ahora, fin=timezone.now(), exitosa=True,
                                                       filas=cargador.filas)
    except Exception:
        logger.exception("Falló la carga del almacén de datos.")
        m.Carga.objects.using(alias).create(inicio=inicio, fin=timezone.now(),
                                            error="La carga falló; ver el registro del servidor.")
        raise


def ultima_carga() -> m.Carga | None:
    return m.Carga.objects.using(alias_almacen()).filter(exitosa=True).order_by("-inicio").first()

