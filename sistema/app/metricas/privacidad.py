"""Supresión de valores chicos del tablero (CT de la propuesta v1.1, principio 1; D-26, zonas 23 y 25).

Se aplica en el servidor, antes de responder o exportar, a los conteos de Estudios o Pacientes que se cruzan con un
atributo clínico, demográfico o con el médico. Un valor de 1 a 4 se oculta (None) y `proteger_jerarquia` oculta además
los valores que hagan falta para que no se pueda despejar restando entre niveles, períodos o vistas. Si no hay con qué
complementar, se retiene todo, ceros incluidos. Los conteos logísticos (lotes, órdenes, turnos por centro) no pasan por
acá.
"""
from __future__ import annotations

from fractions import Fraction

MINIMO = 5


def suprimir(valor: int | None) -> int | None:
    if valor is None:
        return None
    return None if 0 < valor < MINIMO else valor


def porcentaje_protegido(numerador: int, denominador: int) -> float | None:
    """Un porcentaje sobre menos de MINIMO casos permite deducir personas: se oculta."""
    if denominador < MINIMO:
        return None
    return round(100 * numerador / denominador, 1)


def tasa_clinica_protegida(numerador: int, denominador: int) -> float | None:
    """Tasa de un resultado clínico: también se oculta si el numerador o su complemento tiene de 1 a 4 casos,
    porque junto con el total visible permitiría despejar el conteo oculto."""
    complemento = denominador - numerador
    if denominador < MINIMO or 0 < numerador < MINIMO or 0 < complemento < MINIMO:
        return None
    return round(100 * numerador / denominador, 1)


def proteger_jerarquia(nodos: dict[tuple, list[int]]) -> tuple[dict[tuple, list[bool]], bool]:
    """Supresión de una jerarquía completa (y de sus períodos) de una sola vez, para que **ninguna combinación de
    niveles ni de vistas** permita restar y despejar un valor oculto. Cada vista (un nivel, un miembro elegido con
    clic o una serie) es un recorte de este mismo resultado.

    `nodos`: {camino: [conteo por período]}, con un camino por cada miembro de cada nivel (sin el total), p. ej.
    («Pampeana»,) y («Pampeana», «Buenos Aires»). Devuelve ({camino: [oculto por período]}, retener_todo).

    Se oculta todo valor de 1 a 4; si bajo un padre visible queda un solo hijo oculto, se oculta el hermano visible
    menor (o el padre, si no hay hermano); un padre oculto tiene al menos un hijo oculto. Con varios períodos, los
    totales del rango se protegen primero y solos (son los de la vista sin tiempo, que no depende del nivel de
    tiempo) y después se ocultan celdas de la tabla hasta que ni los períodos ni esos totales se puedan despejar.
    Si no hay con qué complementar, no se publica ningún valor (`retener_todo`)."""
    if len(next(iter(nodos.values()), [])) < 2:
        return _proteger_columna(nodos)
    return _proteger_periodos(nodos)


def _hijos(nodos) -> dict[tuple, list[tuple]]:
    hijos: dict[tuple, list[tuple]] = {}
    for camino in nodos:
        hijos.setdefault(camino[:-1], []).append(camino)
    return hijos


def _proteger_columna(nodos: dict[tuple, list[int]]) -> tuple[dict[tuple, list[bool]], bool]:
    """Un solo período (o los totales del rango). Devuelve listas de un elemento."""
    hijos = _hijos(nodos)
    ocultas = {camino: [0 < v < MINIMO for v in fila] for camino, fila in nodos.items()}

    def menor(caminos):
        return min(caminos, key=lambda h: (nodos[h][0], h))

    cambio = True
    while cambio:
        cambio = False
        for padre, grupo in hijos.items():
            con_casos = [h for h in grupo if nodos[h][0] > 0]
            tapados = [h for h in con_casos if ocultas[h][0]]
            if padre and ocultas[padre][0]:
                if con_casos and not tapados:
                    ocultas[menor(con_casos)][0] = cambio = True
                continue
            if len(tapados) != 1:
                continue
            visibles = [h for h in con_casos if not ocultas[h][0]]
            if visibles:
                ocultas[menor(visibles)][0] = cambio = True
            elif padre:
                ocultas[padre][0] = cambio = True
            else:
                return ocultas, True
    return ocultas, False


def _proteger_periodos(nodos: dict[tuple, list[int]]) -> tuple[dict[tuple, list[bool]], bool]:
    """Tabla miembros (con sus niveles) × períodos. Se publican las celdas visibles, los totales del rango visibles
    (vista sin tiempo) y el total de cada período y del rango (serie en «Total»)."""
    periodos = len(next(iter(nodos.values())))
    todo = {camino: [True] * periodos for camino in nodos}
    totales = {camino: [sum(fila)] for camino, fila in nodos.items()}
    fijos, retener = _proteger_columna(totales)
    if retener:
        return todo, True
    ocultas = {camino: [False] * periodos for camino in nodos}
    for j in range(periodos):
        columna, retener_columna = _proteger_columna({camino: [fila[j]] for camino, fila in nodos.items()})
        if retener_columna:                              # un período que no se puede proteger: nada se publica
            return todo, True
        for camino in nodos:
            ocultas[camino][j] = columna[camino][0]
    hijos = _hijos(nodos)

    def visibles(celdas, con_casos=True):
        return [(nodos[c][j], c, j) for c, j in celdas if not ocultas[c][j] and (nodos[c][j] > 0) == con_casos]

    while True:
        derivados = _despejables(nodos, ocultas, fijos, hijos)
        if not derivados:
            return ocultas, False
        avanzo = False
        for camino, j in derivados:                     # j None: el total del rango del miembro
            propias = [(camino, k) for k in range(periodos) if k != j]
            cercanas = [] if j is None else [(h, j) for h in hijos[camino[:-1]] if h != camino] + (
                [(camino[:-1], j)] if camino[:-1] else [])
            candidatas = (visibles(propias + cercanas) or visibles(cercanas, False)
                          or visibles([(c, k) for c in nodos for k in range(periodos)]))
            if candidatas:
                _, c, k = min(candidatas)
                ocultas[c][k] = avanzo = True
        if not avanzo:
            return todo, True


def _despejables(nodos, ocultas, fijos, hijos) -> list[tuple]:
    """Valores de 1 a 4 que se deducen de lo publicado: eliminación exacta sobre las incógnitas (celdas y totales
    ocultos) de las ecuaciones «padre = suma de hijos» de cada período y «total = suma de períodos» de cada miembro.
    Una incógnita está determinada si su fila reducida no contiene otra."""
    periodos = len(next(iter(nodos.values())))
    pivotes: dict[tuple, dict] = {}
    contienen: dict[tuple, set] = {}                    # incógnita → pivotes cuya fila la incluye

    def sumar(destino, factor, origen):
        for col, v in origen.items():
            nuevo = destino.get(col, 0) - factor * v
            if nuevo:
                destino[col] = nuevo
            else:
                destino.pop(col, None)

    def agregar(fila: dict):
        for col in [c for c in fila if c in pivotes]:
            sumar(fila, fila[col], pivotes[col])
        if not fila:
            return
        p = min(fila, key=lambda c: (len(contienen.get(c, ())), abs(fila[c]) != 1))
        if fila[p] != 1:
            divisor = fila[p]
            fila = {c: -v if divisor == -1 else Fraction(v) / divisor for c, v in fila.items()}
        for q in contienen.pop(p, set()):
            otra = pivotes[q]
            sumar(otra, otra[p], fila)
            for col in fila:
                if col != q:
                    (contienen.setdefault(col, set()).add if col in otra
                     else contienen.setdefault(col, set()).discard)(q)
        pivotes[p] = fila
        for col in fila:
            if col != p:
                contienen.setdefault(col, set()).add(p)

    for padre, grupo in hijos.items():
        for j in range(periodos):
            fila = {(h, j): -1 for h in grupo if ocultas[h][j]}
            if padre and ocultas[padre][j]:
                fila[(padre, j)] = 1
            agregar(fila)
    for camino in nodos:
        fila = {(camino, j): 1 for j in range(periodos) if ocultas[camino][j]}
        if fijos[camino][0]:
            fila[(camino, None)] = -1
        agregar(fila)

    def secreto(camino, j):
        valor = sum(nodos[camino]) if j is None else nodos[camino][j]
        return 0 < valor < MINIMO

    return [p for p, fila in pivotes.items() if len(fila) == 1 and secreto(*p)]


def hubo_supresion(*desgloses) -> bool:
    return any(v is None for desglose in desgloses for v in desglose.values())
