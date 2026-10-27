ACEPTABILIDAD_PREFERIDA = "900000000000548007"
ACEPTABILIDAD_ACEPTABLE = "900000000000549004"

ELEGIBLE_DESC_CLAUSE = """
JOIN descripcion coinc
  ON coinc.id_concepto = c.id
 AND coinc.activa = TRUE
 AND coinc.es_fsn = FALSE
JOIN miembro_de_refset_de_idioma m_coinc
  ON m_coinc.id_descripcion = coinc.id
 AND m_coinc.refset = %s
 AND m_coinc.activo = TRUE
 AND m_coinc.aceptabilidad IN (%s, %s)
"""
