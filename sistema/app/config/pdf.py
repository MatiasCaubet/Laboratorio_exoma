"""Generador mínimo de PDF 1.4 de texto plano, sin dependencias externas (CT).

Origen: `integraciones/simuladores.py::_pdf_minimo` (fase 03), generalizado a varias páginas para el
Informe individual (fase 11). Fuente Helvetica con WinAnsi: los caracteres fuera de latin-1 se
reemplazan por «?» y nunca producen un error.
"""
from __future__ import annotations

import textwrap

LINEAS_POR_PAGINA = 46
ANCHO_LINEA = 95


def _escapar(texto: str) -> str:
    texto = texto.replace("\r", " ").replace("\n", " ").encode("latin-1", errors="replace").decode("latin-1")
    return texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _partir(lineas: list[str]) -> list[str]:
    salida: list[str] = []
    for linea in lineas:
        partes = textwrap.wrap(linea, ANCHO_LINEA) if linea else [""]
        salida.extend(partes or [""])
    return salida


def generar_pdf(lineas: list[str]) -> bytes:
    """Devuelve un PDF válido con una línea de texto por elemento, paginado automáticamente."""
    lineas = _partir(lineas) or [""]
    paginas = [lineas[i:i + LINEAS_POR_PAGINA] for i in range(0, len(lineas), LINEAS_POR_PAGINA)]

    # Objetos: 1 catálogo, 2 páginas, 3 fuente, luego (página, contenido) por cada página.
    objetos: list[str] = ["<< /Type /Catalog /Pages 2 0 R >>", "",
                          "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    kids = []
    for pagina in paginas:
        contenido = "BT /F1 11 Tf 50 790 Td 16 TL " + " ".join(f"({_escapar(l)}) '" for l in pagina) + " ET"
        numero_pagina = len(objetos) + 1
        kids.append(f"{numero_pagina} 0 R")
        objetos.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {numero_pagina + 1} 0 R "
                       "/Resources << /Font << /F1 3 0 R >> >> >>")
        largo = len(contenido.encode("latin-1", errors="replace"))
        objetos.append(f"<< /Length {largo} >>\nstream\n{contenido}\nendstream")
    objetos[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(paginas)} >>"

    salida = b"%PDF-1.4\n"
    posiciones = []
    for numero, objeto in enumerate(objetos, start=1):
        posiciones.append(len(salida))
        salida += f"{numero} 0 obj\n{objeto}\nendobj\n".encode("latin-1", errors="replace")
    inicio_xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode("latin-1")
    salida += "".join(f"{p:010d} 00000 n \n" for p in posiciones).encode("latin-1")
    salida += (f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n"
               ).encode("latin-1")
    return salida
