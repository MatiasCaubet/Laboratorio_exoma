Fase 3 — Integraciones (WBS t-3-11)

- integraciones/<api>/: un protocolo, más cliente_http.py y stub.py.
- La fábrica obtener_cliente("cdss") elige la implementación con INTEGRACION_<API>_MODO=stub|http, _URL y _KEY.
- SNOMED queda en HTTP real según sistema/app/docs/integraciones/snomed/INSTRUCTIVO_GRUPOS.md: X-API-Key, x-region y timeout de 15 s. La clave va en SNOMED_API_KEY dentro de .env.
- Hay un proxy /api/sintomas en el backend para que la clave nunca llegue al frontend.
- Los stubs devuelven datos plausibles y deterministas: genes reales de las 5 patologías y variantes ficticias marcadas como tales.
- Simuladores internos para Ministerio (CSV → PDF), Facility (estados y datos ACTG) y Bot de mensajería.


Actualización 2026-11-15: consultar la conciliación `docs/guias/conciliacion_genlab.md` (desde app) y GenLab secciones 0–16 según servicio. Contratos técnicos subordinados al dominio; Vouchers no incluido. No copiar credenciales ni activar flujos incompatibles.
