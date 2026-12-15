# Seed del sistema: Laboratorio de genética

> **Nota de interpretación:** entiendo "SID" como **seed** (datos semilla precargados). Si no es eso, avisame y lo reencaro.
> **Regla de oro:** el ciclo de vida corre por **estudio**. El alta del paciente es previa y única; después, cada estudio recorre el ciclo solo. Por eso hay **un estudio por cada caso de prueba**.

---

## 1. Roles y pantallas

| Rol | Qué hace en el sistema |
|---|---|
| Paciente | Ve su presupuesto, paga (obra social, tarjeta simulada, Mercado Pago), aplica cupones, reclama rechazos con PDF, saca turno de extracción en el mapa. |
| Médico | Da de alta pacientes y estudios; recibe el análisis del bioinformático y diagnostica. |
| Administrativo | Emite presupuestos; acepta/rechaza solicitudes y reclamos de obra social (simula llamar a la obra social); arma y asigna la orden del día al transportista; gestiona muestras y sample sets; empaquetado. |
| Gerente médico | (Pendiente de definir sus pantallas, ver sección 8.) |
| Transportista | Asociado a **una provincia**. Ve el recorrido de su provincia, inicia recorrido, marca llegada a la central. |
| Bioinformático | Recibe datos crudos desde Corea, los analiza y los envía al médico. |

---

## 2. Ciclo completo de un estudio

1. **Alta de paciente** (única).
2. **Alta de estudio** para ese paciente.
3. **Presupuesto**: lo emite el administrativo; el paciente lo ve en su cuenta.
4. **Pago** (puede ser por obra social, tarjeta simulada o Mercado Pago, con o sin cupón).
5. **Turno de extracción** (centro en mapa: Córdoba o Buenos Aires). Se pide para el mismo día del turno.
6. **Orden del día**: se agregan las muestras extraídas. El administrativo la asigna a un transportista.
7. **Recorrido** del transportista (de su provincia) y llegada a la central.
8. **Muestras y sample sets**: las muestras en central entran a un sample set.
9. **Empaquetado** del sample set (a 10 muestras, o antes si hay Pompe urgente).
10. **FedEx** (API de los compañeros): programado, retirado, llegó a Corea.
11. **Bioinformático**: recibe datos crudos, analiza y envía al médico.
12. **Diagnóstico** del médico (fin del ciclo).

Desvío posible en el paso 9: **remuestreo** si una muestra pesa menos de 3 ml (las demás siguen).

---

## 3. Reglas de negocio

### 3.1 Presupuesto y genes
- Un estudio incluye **3 genes**. Cada gen adicional por encima de 3 suma **$30**.
- Se muestra el desglose en el presupuesto (base + adicionales).

### 3.2 Plazo de pago
- Desde la emisión, el paciente tiene **30 días** para pagar.
- Al llegar a los 30 días puede pedir **15 días más** (una sola prórroga).
- Pasado ese plazo, el presupuesto vence y el estudio no avanza.

### 3.3 Obra social
- El paciente solicita cobertura. Le llega al administrativo, que **acepta o rechaza** (simula la llamada a la obra social).
- **Aceptada**: se aplica el % de cobertura. Con 100%, el estudio cuesta **$0** y no se paga.
- **Rechazada**: al paciente le aparece el botón **Reclamar**. Adjunta un **PDF** con el motivo y vuelve al administrativo.
- En el reclamo el administrativo puede **rechazar** (loop rechazo → reclamo sin límite) o **aceptar** (se aplica la cobertura).

### 3.4 Métodos de pago
- Obra social (cobertura).
- **Tarjeta simulada**: se cargan datos y aprueba.
- **Mercado Pago**: vía ngrok con pipeline.

### 3.5 Cupones
- Se aplican **después** de la cobertura de obra social.
- Un cupón se asigna a **un solo paciente a la vez**; una vez consumido no se puede reasignar.
- Ejemplo de cálculo: precio 100, cobertura 75% -> 25; cupón 10% -> **22,50**.

### 3.6 Extracción y logística
- Centros de extracción en **Córdoba** y **Buenos Aires** (se ven en un mapa). La provincia de la muestra es la del centro donde se extrae.
- **Regla de negocio de la orden del día:** si se asigna al transportista un lunes, el recorrido le queda para el martes (se asigna hoy, se recorre al día siguiente).
- El transportista solo ve el recorrido de **su provincia**.

### 3.7 Sample sets
- Se llenan en orden de llegada a la central, **sin importar la provincia** de origen.
- Se empaquetan al llegar a **10 muestras**.
- **Pompe urgente**: paciente menor de 4 meses con Pompe. Al llegar su muestra, el sample set se completa y se empaqueta aunque no tenga 10.

### 3.8 FedEx
- API de los compañeros, de la central a Corea.
- Estados: **programado** (todavía no se retiró) y **retirado** (cuando pasa la fecha/hora programada de retiro, comparada con `Date.now()`). Luego **llegó a Corea**.
- Al llegar a Corea, se envían automáticamente los datos crudos al bioinformático.

### 3.9 Remuestreo
- Si una muestra tiene **menos de 3 ml**, se remuestrea. Las demás muestras del sample set se envían igual.

---

## 4. Datos base

**Usuarios (1 por rol, mínimo):**

| Usuario | Rol | Provincia |
|---|---|---|
| paciente-01 ... paciente-N | Paciente | - |
| medico-01 | Médico | - |
| admin-01 | Administrativo | - |
| gerente-01 | Gerente médico | - |
| transp-cba | Transportista | Córdoba |
| transp-bsas | Transportista | Buenos Aires |
| bioinf-01 | Bioinformático | - |

**Obras sociales:**

| Código | Cobertura |
|---|---|
| OS-100 | 100% |
| OS-75 | 75% |
| (sin obra social) | 0% |

**Cupones:**

| Código | Descuento | Estado |
|---|---|---|
| CUP-10-LIBRE | 10% | Asignado a un paciente, sin usar |
| CUP-10-USADO | 10% | Ya consumido |
| CUP-10-AJENO | 10% | Asignado a otro paciente |

**Centros de extracción:** al menos 1 en Córdoba y 1 en Buenos Aires.

---

## 5. Estudios seed (uno por caso de prueba)

Cada fila es un estudio con su paciente propio (o compartido, si se aclara). La columna "Estado inicial" es el punto del ciclo en el que arranca el seed.

### A. Presupuesto y genes

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E01 | Estudio recién dado de alta | Sin presupuesto | El administrativo ve la pantalla para emitir presupuesto. |
| E02 | Presupuesto con 3 genes (borde) | Presupuesto emitido | Sin adicionales, sin recargo. |
| E03 | Presupuesto con 4 genes | Presupuesto emitido | 1 adicional, +$30. |
| E04 | Presupuesto con 6 genes | Presupuesto emitido | 3 adicionales, +$90. |

### B. Obra social y reclamos

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E05 | Solicitud pendiente de obra social | Solicitud enviada | Admin ve la solicitud y puede aceptar o rechazar. |
| E06 | Obra social 100% aceptada | Cobertura aplicada | Costo $0, no abona. |
| E07 | Obra social 75% aceptada | Cobertura aplicada | Paga el 25% restante. |
| E08 | Solicitud rechazada | Rechazada | Paciente ve el botón **Reclamar**. |
| E09 | Reclamo enviado con PDF | Reclamo pendiente | Admin ve el reclamo y el PDF. |
| E10 | Reclamo rechazado (loop) | Rechazado 2 veces | Vuelve a mostrar **Reclamar**; sin límite. |
| E11 | Reclamo aceptado, OS 100% | Cobertura aplicada | Costo $0. |
| E12 | Reclamo aceptado, OS 75% | Cobertura aplicada | Paga el 25%. |

### C. Métodos de pago y cupones

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E13 | Pago con tarjeta simulada | Presupuesto emitido | Carga datos y pasa. |
| E14 | Pago con Mercado Pago | Presupuesto emitido | Flujo por ngrok/pipeline. |
| E15 | Cupón 10% sin obra social | Presupuesto emitido | Descuento del 10% sobre el total. |
| E16 | OS 75% + cupón 10% | Presupuesto de $100 | Total **$22,50** (cobertura primero, cupón después). |
| E17 | Cupón ya consumido | Presupuesto emitido | El sistema rechaza el cupón. |
| E18 | Cupón asignado a otro paciente | Presupuesto emitido | El sistema rechaza el cupón. |

### D. Plazo de pago

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E19 | Presupuesto emitido hace 10 días | En plazo | Puede pagar, sin aviso de vencimiento. |
| E20 | Presupuesto emitido hace 30 días | Plazo cumplido | Ofrece **pedir 15 días más**. |
| E21 | Prórroga solicitada (día 40) | En prórroga | Puede pagar; queda 5 días. |
| E22 | Presupuesto vencido (día 46+) | Vencido | No puede pagar ni avanzar. |

### E. Turno de extracción

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E23 | Pagado, sin turno | Pagado | Paciente ve el mapa y puede sacar turno. |
| E24 | Turno en centro de Córdoba | Turno tomado | La muestra queda en provincia Córdoba. |
| E25 | Turno en centro de Buenos Aires | Turno tomado | La muestra queda en provincia Buenos Aires. |

### F. Orden del día y recorrido (hardcodeado para que hoy martes se pueda recorrer)

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E26 | Estudio de Córdoba, aceptado el lunes | En orden del día | Listo para asignar y recorrer hoy martes. |
| E27 | Estudio de Buenos Aires, aceptado el lunes | En orden del día | Idem, para el transportista de Buenos Aires. |
| E28 | Orden del día sin asignar | Sin transportista | Al asignar un lunes, pasa para el martes. |
| E29 | Recorrido asignado, sin iniciar | Asignado a transp-cba | Transportista ve botón de **iniciar recorrido**. |
| E30 | Recorrido iniciado | En curso (transp-bsas) | Ve su recorrido y puede marcar llegada a central. |
| E31 | Recorrido de otra provincia | Asignado a transp-cba | transp-bsas **no** lo ve. |

### G. Muestras y sample sets

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E32 | Llegada a central | Muestra recibida | Aparece en Muestras y sample sets. |
| E33 | Sample set con 9 muestras + 1 | Se completa a 10 | Se empaqueta (mezcla Córdoba y Buenos Aires). |
| E34 | Sample set de 2 + Pompe urgente (bebé de 3 meses con Pompe) | Llega la 3.ª muestra | Se empaqueta de inmediato, sin llegar a 10. |
| E35 | Bebé de 5 meses con Pompe | Llega al sample set | **No** es urgente. |
| E36 | Bebé de 3 meses **sin** Pompe | Llega al sample set | **No** es urgente. |
| E37 | Adulto con Pompe | Llega al sample set | **No** es urgente. |
| E38 | Bebé de exactamente 4 meses con Pompe | Llega al sample set | Caso borde: ver sección 7. |

### H. Remuestreo

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E39 | Muestra de 2,5 ml | En sample set a empaquetar | Se remuestrea; las demás se envían. |
| E40 | Muestra de exactamente 3 ml (borde) | En sample set a empaquetar | Se acepta (no es menor a 3 ml). |

### I. FedEx

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E41 | Envío programado | Retiro con fecha futura | Estado **programado**. |
| E42 | Envío retirado | Fecha de retiro ya pasada | Estado **retirado**. |
| E43 | Llegó a Corea | Entregado | Se envían datos crudos al bioinformático. |

### J. Bioinformática y diagnóstico

| ID | Caso | Estado inicial | Qué debe verse |
|---|---|---|---|
| E44 | Datos crudos recibidos | Pendiente de análisis | Bioinformático ve el estudio. |
| E45 | Análisis enviado al médico | Pendiente de diagnóstico | Médico ve el análisis. |
| E46 | Diagnosticado | Fin del ciclo | Paciente y médico ven el resultado final. |

---

## 6. Cobertura de reglas

| Regla | Estudios que la cubren |
|---|---|
| Genes adicionales (+$30 sobre 3) | E02, E03, E04 |
| Cobertura 100% (costo $0) | E06, E11 |
| Cobertura parcial | E07, E12, E16 |
| Reclamo con loop | E08, E09, E10 |
| Tarjeta / Mercado Pago | E13, E14 |
| Cupón (válido, usado, ajeno, combinado) | E15, E16, E17, E18 |
| Plazo 30 días + prórroga 15 | E19, E20, E21, E22 |
| Mapa y provincias | E24, E25, E31 |
| Orden del día lunes -> martes | E26, E27, E28 |
| Sample set a 10 / Pompe urgente | E33, E34, E35, E36, E37, E38 |
| Remuestreo (< 3 ml) | E39, E40 |
| FedEx programado / retirado / Corea | E41, E42, E43 |
| Bioinformático y médico | E44, E45, E46 |

---

## 7. Sesgos y dudas (necesito tu confirmación)

1. **"Obra idioma"**: la dictación dice "obra idioma" para la obra social que cubre el 100%. No sé cuál es el nombre real. Usé un nombre genérico (`OS-100`); decime cómo se llama.
2. **Cuenta del cupón**: dijiste "22,2", pero 100 -> 75% de cobertura = 25 -> cupón 10% = **22,50**. Usé 22,50. Si querés otro cálculo, aclaramelo.
3. **Genes adicionales**: interpreté "$30 por cada gen que supera los 3". Si es otra cosa (por ejemplo, $30 fijos al superar 3), cambia E03 y E04.
4. **Cupón con porcentaje**: asumí que los cupones son porcentajes. Si hay cupones de monto fijo, hace falta otro caso.
5. **Pompe urgente, borde de 4 meses**: dijiste "menor a 4 meses exactos". Asumí **estrictamente menor a 4 meses** (con exactamente 4 meses ya no es urgente). E38 queda como caso borde para confirmar.
6. **Prórroga**: asumí **una sola** prórroga de 15 días, no repetible.
7. **Turno de extracción**: dudaste si se pide para el mismo día o para el día siguiente. Quedó "mismo día del turno"; confirmá.
8. **Orden del día**: la regla "asignada el lunes -> recorrido el martes" la generalicé a "se recorre al día siguiente". Falta saber qué pasa si se asigna un viernes (¿sábado, lunes?).
9. **Botón de iniciar recorrido**: no te acordabas bien del detalle; lo dejé como botón previo al recorrido.
10. **Patologías excepcionales**: dijiste que esos casos los hacen después; **no están** en este seed (salvo Pompe).
11. **Gerente médico**: no mencionaste sus pantallas ni su función en el ciclo. Quedó sin casos de prueba propios.
12. **Rechazo de la obra social**: no está definido si el administrativo puede aplicar una cobertura distinta (por ejemplo, 50%) al aceptar un reclamo, o si siempre es el % fijo de la obra social.
13. **Fechas**: todos los estados con fechas (plazos, FedEx, lunes/martes) se calculan **relativos a hoy**. Si el seed es estático, esas fechas se desfasan con el tiempo; conviene generarlas con offsets.
