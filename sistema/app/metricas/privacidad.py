"""Supresión de valores chicos del tablero (CT de la propuesta v1.1, principio 1; D-26, zonas 23 y 25).

Se aplica en el servidor, antes de responder o exportar, a los conteos de Estudios o Pacientes que se cruzan con un
atributo clínico, demográfico o con el médico. Un valor de 1 a 4 se oculta (None). Si en un desglose (`suprimir_desglose`)
o en una fila o columna de una tabla (`suprimir_tabla`) queda una sola celda oculta, también se oculta la siguiente menor
(supresión complementaria), para que no se pueda despejar el valor oculto a partir del total. Si no hay otra celda con
qué complementar, se retiene el desglose o la tabla entera, ceros incluidos. Los conteos logísticos (lotes, órdenes,
turnos por centro) no pasan por acá.
"""
from __future__ import annotations

MINIMO = 5


def suprimir(valor: int | None) -> int | None:
    if valor is None:
        return None
    return None if 0 < valor < MINIMO else valor


def suprimir_desglose(valores: dict[str, int]) -> dict[str, int | None]:
    """Suprime cada celda chica y agrega la complementaria cuando hace falta. Los ceros no identifican y se muestran.

    Si queda una sola celda oculta y no hay otra visible distinta de cero para complementar, esa celda vale el total
    del desglose (que se publica en otro gráfico): se retiene el desglose entero, ceros incluidos."""
    resultado: dict[str, int | None] = {clave: suprimir(v) for clave, v in valores.items()}
    ocultas = [c for c, v in resultado.items() if v is None and valores[c] > 0]
    if len(ocultas) == 1:
        visibles = sorted(((v, c) for c, v in resultado.items() if v), key=lambda par: par[0])
        if visibles:
            resultado[visibles[0][1]] = None
        else:
            return {clave: None for clave in valores}
    return resultado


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


def suprimir_tabla(matriz: list[list[int]]) -> list[list[int | None]]:
    """Supresión de una tabla de conteos clínicos (p. ej. períodos × Patologías) en filas Y columnas.

    Oculta cada celda de 1 a 4 y, hasta estabilizarse, si una fila o una columna queda con una sola celda oculta, oculta
    también su celda visible menor distinta de cero. Así no se despeja un valor restando contra el total de su fila
    (otro gráfico por período) ni de su columna (el total por Patología que muestra otro gráfico)."""
    tabla = [[suprimir(v) for v in fila] for fila in matriz]

    def completar(celdas):                       # celdas: lista de (i, j)
        ocultas = [(i, j) for i, j in celdas if tabla[i][j] is None and matriz[i][j] > 0]
        if len(ocultas) != 1:
            return False
        visibles = sorted(((tabla[i][j], i, j) for i, j in celdas if tabla[i][j]), key=lambda t: t[0])
        if not visibles:
            return False
        _, i, j = visibles[0]
        tabla[i][j] = None
        return True

    filas = len(matriz)
    columnas = len(matriz[0]) if matriz else 0
    lineas = ([[(i, j) for j in range(columnas)] for i in range(filas)]
              + [[(i, j) for i in range(filas)] for j in range(columnas)])
    cambio = True
    while cambio:
        cambio = False
        for celdas in lineas:
            cambio |= completar(celdas)
    # Si alguna línea sigue con una sola celda oculta (no había otra celda distinta de cero para la complementaria),
    # esa celda vale el total de la línea, que se publica en otro gráfico: la tabla no se puede proteger y no se
    # publica ningún valor.
    for celdas in lineas:
        if sum(1 for i, j in celdas if tabla[i][j] is None and matriz[i][j] > 0) == 1:
            return [[None] * columnas for _ in range(filas)]
    return tabla


def hubo_supresion(*desgloses) -> bool:
    return any(v is None for desglose in desgloses for v in desglose.values())
