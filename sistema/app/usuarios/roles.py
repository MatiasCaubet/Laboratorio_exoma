"""D-22 / modelo_datos ajuste 28: valores persistidos del catálogo."""
MEDICO_TRATANTE = "Médico tratante"
PACIENTE = "Paciente"
ADMINISTRATIVO = "Administrativo"
BIOINFORMATICO = "Bioinformático"
TRANSPORTISTA = "Transportista"
GERENTE_MEDICO = "Gerente médico"
# D-41 (decisión del proyecto, 2026-12-05): actor nuevo de solo lectura para el tablero de métricas. No es S09
# (Administrador general, P-11) ni está en D-22; el alta de su cuenta sigue en P-09.
DIRECTOR = "Director/a del laboratorio"
ROLES = (MEDICO_TRATANTE, PACIENTE, ADMINISTRATIVO, BIOINFORMATICO,
         TRANSPORTISTA, GERENTE_MEDICO, DIRECTOR)
