"""Jerarquías de categorías del tablero (roll-up y drill-down; CT del 2026-12-10, decisión del usuario).

Una jerarquía es una lista de niveles **de lo más agregado a lo más detallado**; el primero siempre es «Total».
- Roll-up (▲ «Agrupar más»): pasar al nivel anterior de la lista.
- Drill-down (▼ «Ver más detalle»): pasar al siguiente. Con un clic en una categoría además se filtra por ella
  (p. ej. clic en «Patagonia» muestra solo sus provincias). Los filtros del drill-down no se guardan.
Cada nivel indica la columna de la dimensión (o del hecho, si es degenerada) relativa a la raíz de la jerarquía. Un
gráfico declara qué jerarquías admite con `Eje(jerarquia, prefijo)`, donde `prefijo` es el camino del ORM desde el
hecho hasta la dimensión (vacío si las columnas están en el hecho). Los niveles de tiempo siguen siendo los de
`almacen/consultas.py` (día → … → año → todo el período).

Regla de cálculo: un nivel superior **se recalcula desde el hecho** agrupando por su columna; nunca se suman valores
ya publicados. Así las medianas, los porcentajes y la supresión de valores chicos son correctos en cada nivel.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from django.db.models import Q

from config.errores import DatosInvalidos


@dataclass(frozen=True)
class Nivel:
    clave: str
    etiqueta: str
    campo: str | None          # columna relativa a la raíz; None en «Total»


@dataclass(frozen=True)
class Jerarquia:
    clave: str
    etiqueta: str
    niveles: tuple[Nivel, ...]   # de lo más agregado (Total) a lo más detallado

    def indice(self, clave_nivel: str) -> int:
        for i, n in enumerate(self.niveles):
            if n.clave == clave_nivel:
                return i
        raise DatosInvalidos("Ese nivel no existe en la jerarquía elegida.")


TOTAL = Nivel("total", "Total", None)


def _j(clave, etiqueta, *niveles):
    return Jerarquia(clave, etiqueta, (TOTAL, *(Nivel(*n) for n in niveles)))


JERARQUIAS: dict[str, Jerarquia] = {j.clave: j for j in (
    _j("geografia", "Geografía", ("region", "Región", "region"), ("provincia", "Provincia", "provincia"),
       ("centro", "Centro", "nombre")),
    _j("patologia", "Patología", ("familia", "Familia", "familia"), ("grupo", "Grupo bioquímico", "grupo"),
       ("patologia", "Patología", "nombre")),
    _j("presuntivo", "Patología sospechada", ("familia", "Familia", "familia"), ("grupo", "Grupo bioquímico", "grupo"),
       ("patologia", "Patología", "nombre")),
    _j("circuito", "Circuito del estudio", ("fase", "Fase", "fase"), ("etapa", "Etapa", "etapa"),
       ("estado", "Estado", "estado")),
    _j("medico", "Médico tratante", ("especialidad", "Especialidad", "especialidad"), ("medico", "Médico", "nombre")),
    _j("transportista", "Transportista", ("region", "Región", "region"), ("provincia", "Provincia", "provincia"),
       ("transportista", "Transportista", "nombre")),
    _j("bioinformatico", "Bioinformático", ("bioinformatico", "Bioinformático", "nombre")),
    _j("edad", "Edad del paciente", ("grupo", "Grupo etario", "grupo"), ("rango", "Rango etario", "rango")),
    _j("rol", "Usuarios", ("tipo", "Tipo de usuario", "tipo"), ("rol", "Rol", "rol")),
    _j("medio", "Forma de pago", ("via", "Vía", "via"), ("medio", "Medio de pago", "medio")),
    _j("cuotas", "Cuotas", ("modalidad", "Modalidad", "modalidad"), ("plazo", "Plazo", "plazo"),
       ("cuotas", "Cuotas", "cuotas_etiqueta")),
    _j("variante", "Clasificación de variantes", ("grupo", "Grupo", "grupo"),
       ("clasificacion", "Clasificación", "clasificacion")),
    _j("muestra", "Situación de la muestra", ("ubicacion", "Ubicación", "ubicacion"),
       ("estado", "Estado logístico", "estado_logistico")),
    _j("lote", "Etapa del lote", ("fase", "Fase del envío", "fase"), ("etapa", "Etapa", "etapa")),
    _j("hora", "Horario", ("franja", "Franja", "franja"), ("hora", "Hora", "hora")),
    _j("accion", "Próxima acción", ("responsable", "Responsable", "responsable"), ("accion", "Acción", "accion")),
    _j("tramo", "Tramo del circuito", ("fase", "Fase", "fase"), ("tramo", "Tramo", "tramo")),
    _j("bandeja", "Bandeja", ("area", "Área", "area"), ("grupo", "Grupo", "grupo")),
    _j("aviso", "Avisos", ("proceso", "Proceso", "proceso"), ("evento", "Evento", "evento")),
    _j("canal", "Canal", ("canal", "Canal", "canal")),
    _j("cupon", "Situación del cupón", ("situacion", "Situación", "situacion"), ("estado", "Estado", "estado")),
    _j("descuento", "Descuento del cupón", ("banda", "Banda de descuento", "banda")),
    _j("sospecha", "Tipo de sospecha", ("tipo", "Tipo de sospecha", "tipo_sospecha")),
    _j("sintoma", "Síntoma", ("tipo", "Rol en el catálogo", "tipo_catalogo"), ("sintoma", "Síntoma", "sintoma")),
    _j("resultado", "Resultado", ("resultado", "Resultado", "resultado")),
    _j("decision", "Decisión", ("decision", "Decisión", "resultado")),
    _j("completitud", "Completitud del lote", ("tipo", "Completitud", "completo")),
    _j("antiguedad", "Antigüedad", ("umbral", "Respecto del umbral", None), ("rango", "Rango de días", None)),
    _j("lote_abierto", "Lote abierto", ("lote", "Lote", None)),
    _j("presupuesto", "Presupuesto", ("situacion", "Situación", "habilitado")),
    # Tiempo para las tarjetas: los niveles se arman con DimFecha (`almacen/consultas.py`), no con una columna.
    _j("tiempo", "Tiempo", ("anio", "Año", "anio"), ("semestre", "Semestre", "clave_semestre"),
       ("trimestre", "Trimestre", "clave_trimestre"), ("mes", "Mes", "clave_mes")),
)}


@dataclass(frozen=True)
class Eje:
    """Jerarquía que admite un gráfico o un indicador y cómo se llega a ella desde el hecho."""
    jerarquia: str
    prefijo: str = ""
    defecto: str | None = None     # nivel inicial (sin él, el más detallado)

    @property
    def def_jerarquia(self) -> Jerarquia:
        return JERARQUIAS[self.jerarquia]

    def camino(self, nivel: Nivel) -> str | None:
        if nivel.campo is None:
            return None
        return f"{self.prefijo}__{nivel.campo}" if self.prefijo else nivel.campo


@dataclass
class Seleccion:
    """Nivel elegido de una jerarquía y los miembros fijados con clic (drill-down filtrado)."""
    eje: Eje
    indice: int
    filtros: list[tuple[str, str]] = field(default_factory=list)

    @property
    def jerarquia(self) -> Jerarquia:
        return self.eje.def_jerarquia

    @property
    def nivel(self) -> Nivel:
        return self.jerarquia.niveles[self.indice]

    @property
    def es_total(self) -> bool:
        return self.nivel.campo is None and self.indice == 0

    @property
    def campo(self) -> str | None:
        return self.eje.camino(self.nivel)

    def q(self) -> Q:
        """Filtro de los miembros elegidos; los niveles sin columna (calculados en Python) no filtran por ORM."""
        filtro = Q()
        for clave, valor in self.filtros:
            nivel = self.jerarquia.niveles[self.jerarquia.indice(clave)]
            camino = self.eje.camino(nivel)
            if camino:
                filtro &= _condicion(camino, nivel, valor)
        return filtro

    def campo_con(self, prefijo: str) -> str | None:
        """Columna del nivel desde otro hecho (gráficos que combinan varios hechos con la misma dimensión)."""
        return Eje(self.eje.jerarquia, prefijo).camino(self.nivel)

    def q_con(self, prefijo: str) -> Q:
        return Seleccion(Eje(self.eje.jerarquia, prefijo), self.indice, self.filtros).q()

    def filtro_de(self, clave: str) -> str | None:
        return next((v for k, v in self.filtros if k == clave), None)

    def salida(self) -> dict:
        niveles = self.jerarquia.niveles
        return {
            "jerarquia": self.jerarquia.clave,
            "etiqueta": self.jerarquia.etiqueta,
            "niveles": [{"clave": n.clave, "etiqueta": n.etiqueta} for n in niveles],
            "nivel": self.nivel.clave,
            "ruta": [{"nivel": k, "etiqueta": niveles[self.jerarquia.indice(k)].etiqueta, "valor": v}
                     for k, v in self.filtros],
            "puede_subir": self.indice > 0,
            "puede_bajar": self.indice < len(niveles) - 1,
        }


MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def texto_tiempo(campo: str, clave) -> str:
    """Clave de tiempo del almacén («2026-S1», «2026-T2», «2026-03», 2026) → etiqueta visible."""
    if campo == "clave_semestre":
        anio, resto = str(clave).split("-")
        return f"{resto} {anio}"
    if campo == "clave_trimestre":
        anio, resto = str(clave).split("-")
        return f"{resto} {anio}"
    if campo == "clave_mes":
        anio, mes = str(clave).split("-")
        return f"{MESES[int(mes) - 1]} {anio}"
    return str(clave)


def clave_tiempo(campo: str, texto: str):
    """Inversa de `texto_tiempo` (la etiqueta es lo que vuelve en un clic de drill-down)."""
    try:
        if campo == "clave_mes":
            mes, anio = str(texto).split(" ")
            return f"{int(anio)}-{MESES.index(mes) + 1:02d}"
        if campo in ("clave_semestre", "clave_trimestre"):
            parte, anio = str(texto).split(" ")
            return f"{int(anio)}-{parte}"
        return int(texto)
    except ValueError as error:
        raise DatosInvalidos("Ese período no es válido.") from error


CAMPOS_TIEMPO = ("anio", "clave_semestre", "clave_trimestre", "clave_mes")


# Etiquetas con las que se muestra un valor vacío (`pestanas.texto_miembro`): al volver en un clic se traducen.
SIN_VALOR = {"Sin dato": None, "Sin especialidad declarada": "especialidad"}


def _condicion(camino: str, nivel: Nivel, valor: str) -> Q:
    if valor in SIN_VALOR and SIN_VALOR[valor] in (None, nivel.campo) and nivel.campo not in CAMPOS_TIEMPO:
        return Q(**{f"{camino}__isnull": True}) | Q(**{camino: ""})
    return Q(**{camino: _valor_orm(nivel, valor)})


def _valor_orm(nivel: Nivel, valor: str):
    if nivel.campo == "hora":
        try:
            return int(str(valor).split(":")[0])
        except ValueError as error:
            raise DatosInvalidos("Esa hora no es válida.") from error
    if nivel.campo == "completo":
        return str(valor).lower().startswith("complet")
    if nivel.campo == "habilitado":
        return str(valor).lower().startswith("pagad")
    if nivel.campo in CAMPOS_TIEMPO:
        return clave_tiempo(nivel.campo, valor)
    return valor


def seleccion(ejes: tuple[Eje, ...], jerarquia: str | None, nivel: str | None,
              filtros: list[tuple[str, str]] | None = None, *, estricto: bool = False) -> Seleccion | None:
    """Arma la selección pedida. Sin jerarquía pedida (o con una que el gráfico no admite) usa la primera; sin nivel,
    el nivel por defecto del eje. `estricto`: un valor inválido es un 422 (pedido explícito del usuario)."""
    if not ejes:
        return None
    eje = next((e for e in ejes if e.jerarquia == jerarquia), None)
    if eje is None:
        if estricto and jerarquia:
            raise DatosInvalidos("Esa forma de agrupar no está disponible para esta métrica.")
        eje = ejes[0]
    niveles = eje.def_jerarquia.niveles
    claves = [n.clave for n in niveles]
    if nivel in claves:
        indice = claves.index(nivel)
    elif estricto and nivel:
        raise DatosInvalidos("Ese nivel no existe en la jerarquía elegida.")
    else:
        indice = claves.index(eje.defecto) if eje.defecto in claves else len(niveles) - 1
    validos = []
    for clave, valor in filtros or []:
        if clave not in claves or claves.index(clave) >= indice:
            if estricto:
                raise DatosInvalidos("El filtro tiene que ser de un nivel más agregado que el elegido.")
            continue
        validos.append((clave, valor))
    return Seleccion(eje, indice, validos)


def parsear_filtros(crudos: list[str] | None) -> list[tuple[str, str]]:
    """`nivel:valor` (el valor puede tener «:»)."""
    salida = []
    for texto in crudos or []:
        clave, _, valor = (texto or "").partition(":")
        if not clave or not valor:
            raise DatosInvalidos("Cada filtro va como nivel:valor.")
        salida.append((clave.strip(), valor.strip()))
    return salida
