-- Pruebas de integridad del script V5 (ejecutar sobre una base recién creada con snomed_v5_postgresql.sql)
CREATE OR REPLACE FUNCTION pg_temp.debe_fallar(p_sql text, p_caso text) RETURNS text LANGUAGE plpgsql AS $$
BEGIN
  EXECUTE p_sql;
  RETURN 'FALLA (no dio error): ' || p_caso;
EXCEPTION WHEN OTHERS THEN
  RETURN 'OK  ' || p_caso || '  -> ' || left(SQLERRM, 90);
END $$;

-- ===== Carga válida (subconjunto: un síntoma, un auxiliar "es un", un padre) =====
INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion) VALUES
 ('386661006','2002-01-31',true,'900000000000207008','900000000000074008'),   -- fiebre
 ('116680003','2002-01-31',true,'900000000000012004','900000000000074008'),   -- es un (auxiliar)
 ('404684003','2002-01-31',true,'900000000000207008','900000000000074008'),   -- hallazgo clínico (auxiliar)
 ('22253000', '2002-01-31',true,'900000000000207008','900000000000074008');   -- dolor (sin preferido)
INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo, codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas) VALUES
 ('1234567011',(SELECT id FROM concepto WHERE sctid='386661006'),'2010-01-31',true,'450829007','es','900000000000003001','fiebre (hallazgo)','900000000000448009'),
 ('2234567012',(SELECT id FROM concepto WHERE sctid='386661006'),'2010-01-31',true,'450829007','es','900000000000013009','Fiébre','900000000000448009'),
 ('3234567013',(SELECT id FROM concepto WHERE sctid='386661006'),'2010-01-31',true,'450829007','es','900000000000013009','pirexia','900000000000448009'),
 ('4234567014',(SELECT id FROM concepto WHERE sctid='22253000'), '2010-01-31',true,'450829007','es','900000000000013009','dolor','900000000000448009');
INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad) VALUES
 ('11111111-1111-1111-1111-111111111111',(SELECT id FROM descripcion WHERE sctid_descripcion='2234567012'),'2010-01-31',true,'450829007','450828004','900000000000548007'),
 ('22222222-2222-2222-2222-222222222222',(SELECT id FROM descripcion WHERE sctid_descripcion='3234567013'),'2010-01-31',true,'450829007','450828004','900000000000549004'),
 ('33333333-3333-3333-3333-333333333333',(SELECT id FROM descripcion WHERE sctid_descripcion='4234567014'),'2010-01-31',true,'450829007','450828004','900000000000549004');
INSERT INTO relacion_entre_conceptos (sctid_relacion, id_concepto_origen, id_concepto_destino, id_concepto_tipo, fecha_efectiva, activa, modulo, grupo_de_relacion, tipo_de_caracteristica, modificador)
VALUES ('5234567025',(SELECT id FROM concepto WHERE sctid='386661006'),(SELECT id FROM concepto WHERE sctid='404684003'),(SELECT id FROM concepto WHERE sctid='116680003'),'2002-01-31',true,'900000000000207008',0,'900000000000011006','900000000000451002');
INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_registro) VALUES
 ((SELECT id FROM concepto WHERE sctid='386661006'),'Hallazgo informado por el paciente + revisión clínica','2026-10-01'),
 ((SELECT id FROM concepto WHERE sctid='22253000'), 'Hallazgo informado por el paciente + revisión clínica','2026-10-01');
UPDATE clasificacion_de_sintoma SET estado_de_habilitacion='aprobado', fecha_de_validacion='2026-10-02';

SELECT 'término normalizado: ' || string_agg(termino||' -> '||termino_normalizado, ', ') FROM descripcion WHERE NOT es_fsn;
SELECT 'disponibles: ' || string_agg(sctid||' '||termino_preferido, ', ') FROM sintomas_disponibles('450828004');
SELECT 'advertencias: ' || string_agg(sctid||' '||motivo, ', ') FROM advertencias_sintomas('450828004');

-- Una clasificación pendiente más nueva no cambia la vigente
INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_registro) VALUES ((SELECT id FROM concepto WHERE sctid='386661006'),'Revisión 2027','2027-01-10');
SELECT 'con pendiente nueva, vigente de fiebre: ' || estado_de_habilitacion FROM clasificacion_vigente WHERE id_concepto=(SELECT id FROM concepto WHERE sctid='386661006');
-- La pendiente se rechaza: pasa a ser la vigente y fiebre deja de ofrecerse; la aprobada anterior se conserva
UPDATE clasificacion_de_sintoma SET estado_de_habilitacion='rechazado', fecha_de_validacion='2027-01-11' WHERE fecha_de_registro='2027-01-10';
SELECT 'tras rechazo, vigente: ' || estado_de_habilitacion || ' | disponibles: ' || coalesce((SELECT string_agg(sctid,',') FROM sintomas_disponibles('450828004')),'(ninguno)') || ' | clasificaciones de fiebre: ' || (SELECT count(*) FROM clasificacion_de_sintoma WHERE id_concepto=(SELECT id FROM concepto WHERE sctid='386661006'))
  FROM clasificacion_vigente WHERE id_concepto=(SELECT id FROM concepto WHERE sctid='386661006');

-- Publicación nueva: upsert de columnas mutables (término corregido, concepto inactivado)
INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo, codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas)
VALUES ('2234567012',(SELECT id FROM concepto WHERE sctid='386661006'),'2027-01-31',true,'450829007','es','900000000000013009','fiebre','900000000000448009')
ON CONFLICT (sctid_descripcion) DO UPDATE SET fecha_efectiva=EXCLUDED.fecha_efectiva, activa=EXCLUDED.activa, modulo=EXCLUDED.modulo, termino=EXCLUDED.termino, sensibilidad_a_mayusculas=EXCLUDED.sensibilidad_a_mayusculas;
SELECT 'upsert idempotente: ' || count(*) || ' descripciones; término actualizado: ' || (SELECT termino_normalizado FROM descripcion WHERE sctid_descripcion='2234567012') FROM descripcion;
UPDATE concepto SET activo=false, fecha_efectiva='2027-01-31' WHERE sctid='22253000';
SELECT 'concepto inactivado -> advertencias: ' || string_agg(sctid||' '||motivo, ', ') FROM advertencias_sintomas('450828004');

-- ===== Casos que deben fallar =====
SELECT pg_temp.debe_fallar($$INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion) VALUES ('386661006','2002-01-31',true,'900000000000207008','900000000000074008')$$, 'SCTID de concepto duplicado');
SELECT pg_temp.debe_fallar($$INSERT INTO concepto (sctid, fecha_efectiva, activo, modulo, estado_de_definicion) VALUES ('0123456','2002-01-31',true,'900000000000207008','900000000000074008')$$, 'SCTID con formato inválido');
SELECT pg_temp.debe_fallar($$INSERT INTO descripcion (sctid_descripcion, id_concepto, fecha_efectiva, activa, modulo, codigo_de_idioma, tipo, termino, sensibilidad_a_mayusculas) VALUES ('9234567019',999999,'2010-01-31',true,'450829007','es','900000000000013009','x','900000000000448009')$$, 'Descripción de un concepto inexistente');
SELECT pg_temp.debe_fallar($$INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad) VALUES (gen_random_uuid(), 999999,'2010-01-31',true,'450829007','450828004','900000000000548007')$$, 'Miembro de una descripción inexistente');
SELECT pg_temp.debe_fallar($$INSERT INTO miembro_de_refset_de_idioma (uuid, id_descripcion, fecha_efectiva, activo, modulo, refset, aceptabilidad) SELECT gen_random_uuid(), id,'2010-01-31',true,'450829007','450828004','900000000000003001' FROM descripcion LIMIT 1$$, 'Aceptabilidad inválida');
SELECT pg_temp.debe_fallar($$UPDATE descripcion SET tipo='900000000000003001' WHERE sctid_descripcion='2234567012'$$, 'Cambiar typeId (inmutable)');
SELECT pg_temp.debe_fallar($$UPDATE descripcion SET id_concepto=(SELECT id FROM concepto WHERE sctid='22253000') WHERE sctid_descripcion='2234567012'$$, 'Cambiar conceptId (inmutable)');
SELECT pg_temp.debe_fallar($$UPDATE miembro_de_refset_de_idioma SET refset='999999999999' $$, 'Cambiar refsetId (inmutable)');
SELECT pg_temp.debe_fallar($$UPDATE relacion_entre_conceptos SET id_concepto_destino=id_concepto_origen$$, 'Cambiar destinationId (inmutable)');
SELECT pg_temp.debe_fallar($$UPDATE concepto SET sctid='123456789' WHERE sctid='386661006'$$, 'Cambiar el SCTID de un concepto');
SELECT pg_temp.debe_fallar($$DELETE FROM concepto WHERE sctid='116680003'$$, 'Borrar un concepto referenciado (tipo de relación)');
SELECT pg_temp.debe_fallar($$INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, fecha_de_validacion) VALUES ((SELECT id FROM concepto WHERE sctid='386661006'),'x',now())$$, 'Pendiente con fecha de validación');
SELECT pg_temp.debe_fallar($$INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, estado_de_habilitacion) VALUES ((SELECT id FROM concepto WHERE sctid='386661006'),'x','aprobado')$$, 'Aprobada sin fecha de validación');
SELECT pg_temp.debe_fallar($$INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, estado_de_habilitacion) VALUES ((SELECT id FROM concepto WHERE sctid='386661006'),'x','dudoso')$$, 'Estado de habilitación inválido');
SELECT pg_temp.debe_fallar($$INSERT INTO clasificacion_de_sintoma (id_concepto, criterio_de_seleccion, estado_de_habilitacion, fecha_de_registro, fecha_de_validacion) VALUES ((SELECT id FROM concepto WHERE sctid='386661006'),'x','aprobado','2027-01-05','2027-01-11')$$, 'Dos validaciones del mismo concepto en el mismo instante');
SELECT pg_temp.debe_fallar($$UPDATE clasificacion_de_sintoma SET criterio_de_seleccion='otro' WHERE estado_de_habilitacion='aprobado'$$, 'Modificar una clasificación validada');
SELECT pg_temp.debe_fallar($$DELETE FROM clasificacion_de_sintoma$$, 'Eliminar clasificaciones');
