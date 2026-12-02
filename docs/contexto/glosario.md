# Glosario

Lo marcado con **⚠ A confirmar** es una interpretación a partir de los nombres y los datos, no confirmada por quien definió el motor. No usarlo como hecho hasta que se confirme.

## Entidades

- **Variable:** señal o magnitud medida (por ejemplo, una corriente o una presión) de un sistema. Tiene prioridad, unidad y fuente.
- **Regla:** criterio que el motor evalúa sobre las variables para recomendar una acción.
- **Condición:** una de las comparaciones que forman una regla. Una regla tiene una o más, ordenadas por `orden`.
- **Acción:** lo que se hace cuando la regla se cumple. Hoy solo `ALERTA`, con severidad, canal y destinatario.
- **Snapshot:** copia del conjunto de reglas en un momento dado. **⚠ A confirmar** para qué se usa y quién lo genera.

## Sistemas

- **PCP, BES, AIB:** sistemas a los que pertenecen las variables. **⚠ A confirmar** el significado de cada sigla.
- **TODOS:** valor válido solo en reglas; la regla aplica a cualquier sistema.

## Reglas

- **Simple / Compuesta:** **⚠ A confirmar.** Interpretación: compuesta combina varias condiciones con `operador_logico` (Y / O).
- **Estados:** BORRADOR (en preparación), ACTIVA (en uso), INACTIVA (dada de baja). **⚠ A confirmar** qué hace el motor con cada uno; se asume que solo evalúa las ACTIVA.
- **`TODAS` en una condición:** comodín que aplica a todas las variables elegibles para el tipo de condición. En R02, son las variables con `valor_maximo` y `valor_minimo` definidos; por eso `V36` (`Carta`) no aplica.

## Tipos de condición (**⚠ A confirmar** todos)

CONGELADA, DESVIACION, ESTABILIDAD, FLUCTUACION, PCT_SETPOINT, SIN_DATOS, TASA_CAMBIO, UMBRAL. Se conocen los nombres y los campos que usan, pero no la lógica exacta de cada uno.

## Campos de la condición (**⚠ A confirmar**)

- **`direccion`:** sentido del cambio esperado (BAJA, SUBE, ESTABLE, FLUCTUA, CUALQUIERA y combinaciones).
- **`tipo_ventana`:** INSTANTANEA, SOSTENIDA y DENTRO_DE; diferencia exacta sin confirmar.
- **`ventana_min`, `ventana_referencia_min`:** duraciones en minutos.
- **`valor_umbral`:** valor contra el que se compara con `operador`.
- **`pct_cambio`, `pct_setpoint`, `pct_tolerancia`, `id_variable_setpoint`:** parámetros porcentuales y variable de consigna (setpoint). Uso exacto sin confirmar.

## Variables

- **`prioridad`:** de 1 a 3. **⚠ A confirmar** si 1 es la más crítica. Hoy hay 31 de prioridad 1 y 13 de prioridad 2.
