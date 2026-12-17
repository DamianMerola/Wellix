# Wellix – Motor de reglas determinísticas para bombas de pozo

Evalúa la telemetría de pozos PCP, BES y AIB (BM) contra el catálogo de reglas del Excel
`catalogo/Modelo_Datos_Motor_Reglas.xlsx`, genera alertas trazables y las expone vía API
a la web del prototipo (`web/`). Corre en un servidor propio y lee/escribe en Databricks
mediante el SQL Connector.

```
Databricks (telemetría, pozos) ──► batch (motor pandas) ──► Databricks (alerta_generada, ejecucion_batch)
                                                                    │
                                          web (prototipo) ◄── API FastAPI
```

> En el repo de Azure DevOps no se incluye `catalogo/Modelo_Datos_Motor_Reglas.xlsx`.
> Para usar `WELLIX_ORIGEN_CATALOGO=excel`, entrega el archivo por separado y configura
> `WELLIX_RUTA_EXCEL`; alternativamente, publica el catálogo en la base y usa
> `WELLIX_ORIGEN_CATALOGO=db`.

## Estructura

| Ruta | Contenido |
|---|---|
| `wellix/catalogo.py` | Parser del Excel (Variable, Regla, CondicionRegla, AccionRegla) |
| `wellix/engine/condiciones.py` | Evaluadores por `tipo_condicion` y resolución de parámetros `[X]` |
| `wellix/engine/motor.py` | Grilla regular por pozo, combinación Y/O, episodios y armado de alertas |
| `wellix/batch.py` | Orquestador: snapshot del catálogo, lotes de pozos, deduplicación, registro del batch |
| `wellix/data/` | Repositorios `sqlserver`, `databricks`, `hibrido` y `local` (CSV/JSON) con la misma interfaz |
| `wellix/api/main.py` | API REST + servidor de la web |
| `config/parametros_reglas.yaml` | Valores de los `[X]` del Excel (defaults y overrides por regla/condición) |
| `config/mapeo_variables.yaml` | Mapeo nombre de variable en origen → `id_variable` del catálogo |
| `sql/ddl_databricks.sql` | DDL de las tablas Delta del motor |
| `sql/origen_*_aveva.sql` | Plantillas de origen: maestro de pozos y telemetría AVEVA |
| `tests/` | Tests (pytest) |

## Instalación y uso

```powershell
pip install -r requirements.txt
copy .env.example .env      # completar credenciales y tablas

python -m wellix validar-catalogo           # resumen y advertencias del Excel
python -m wellix init-db                    # crea tablas en Databricks (DDL)
python -m wellix cargar-catalogo            # publica el catálogo en las tablas
python -m wellix ejecutar-batch             # últimas 24 h (o --desde/--hasta/--pozos)
python -m wellix servir --puerto 8000       # API + web en http://localhost:8000
python -m pytest tests
```

Prueba sin Databricks (datos sintéticos con 8 escenarios de falla):

```powershell
$env:WELLIX_BACKEND='local'
python -m wellix demo-datos
python -m wellix ejecutar-batch
python -m wellix servir
```

El batch se agenda externamente (Programador de tareas / cron) cada N minutos; es
idempotente: re-procesar la misma ventana no duplica alertas.

La resolución automática de episodios R03 al recuperar la telemetría solo se aplica
a lotes cuyo `hasta` no está atrasado más de una hora respecto del `hasta` por defecto;
los reprocesos históricos no resuelven alertas R03 vigentes.

### Ejecución horaria en Windows

En Windows, `scripts\instalar_tarea_horaria.ps1` registra una tarea del Programador de tareas
para correr `python -m wellix ejecutar-batch` cada hora, desde la raíz del proyecto. La tarea
usa la configuración existente en `.env` y escribe la salida en `informes\logs\batch_horario.log`.
Se ejecuta con la sesión interactiva del usuario actual para reutilizar su autenticación OAuth;
el usuario debe seguir conectado y el equipo encendido. Si el equipo está suspendido, Windows
intentará ejecutar la tarea al reanudarse. Se ignoran nuevos disparos mientras un batch siga activo.

Instalarla desde PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\instalar_tarea_horaria.ps1
```

La tarea usa la ventana por defecto de 24 horas del CLI (con deduplicación de alertas activas).
Revisar el estado en el Programador de tareas y las ejecuciones en `informes\logs`.
Para una tarea desatendida, usar `DATABRICKS_AUTH=token` y un token emitido al service principal
en Databricks. `scripts\configurar_token_databricks.ps1` lo solicita con entrada enmascarada y
actualiza `.env`; el token queda guardado en texto plano dentro de ese archivo local. Tras guardarlo,
validar un batch manual antes de habilitar nuevamente la tarea.

### Resumen diario de alertas por correo

Wellix puede enviar a las 08:00 (hora local del servidor), todos los días, un único correo con
las alertas cuyo evento comenzó el día calendario anterior, según `WELLIX_ZONA_HORARIA`. El correo
agrupa las alertas solo por zona; el estado (`ACTIVA`, `RECONOCIDA` o `RESUELTA`) aparece como un
dato informativo. Se envía también cuando no hubo alertas
en ese período, para confirmar que el proceso se ejecutó. Las alertas `FALSO_POSITIVO` no se incluyen.
Dentro de cada grupo, los pozos se organizan por la columna `zona` del maestro de pozos en Databricks;
si falta ese dato, aparecen bajo `Sin zona informada`.
El detalle es compacto: pozo, nombre del aviso, causa con lecturas, referencia y variación porcentual
(incluye unidades cuando están disponibles en el catálogo), estado y hora. Para falta de datos o
variable congelada, muestra el intervalo completo. En falta de comunicación, la duración combina
el tiempo sin datos registrado al detectar la alerta con el resto del episodio; se marca como mínimo
(`≥`) y, si sigue activa, el final corresponde a la última evaluación y puede seguir aumentando.
Cada alerta incluye un enlace que abre Wellix en la pestaña de alertas, con la alerta seleccionada;
las alertas de comunicación se muestran aunque el filtro normalmente las oculte. El encabezado usa
una paleta cálida y el isotipo CAPEX junto a Wellix. No muestra código de regla ni severidad.

Configurar en el `.env` local:

```text
WELLIX_SMTP_HOST=servidor-relay
WELLIX_SMTP_PORT=587
WELLIX_SMTP_STARTTLS=true
WELLIX_SMTP_USER=
WELLIX_SMTP_PASSWORD=
WELLIX_EMAIL_FROM=wellix@empresa.com
WELLIX_EMAIL_TO=destinatario@empresa.com
WELLIX_WEB_URL=http://vlargis03.grupocapsa.net/Wellix/
```

`WELLIX_EMAIL_TO` admite varias direcciones separadas por coma o punto y coma. Usuario y
contraseña SMTP son opcionales para relays autorizados por red, pero deben configurarse juntos;
si se usa autenticación, STARTTLS debe estar habilitado. No guardar credenciales en el repositorio.
El relay debe autorizar el remitente y el acceso desde el servidor Wellix.

Probar manualmente con `python -m wellix enviar-resumen-alertas`. Para instalar la ejecución diaria:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\instalar_tarea_resumen_diario.ps1
```

La tarea se registra para la cuenta actual con inicio de sesión interactivo; la cuenta debe tener
acceso al `.env` y al relay, y el equipo debe estar encendido a la hora de envío. Revisar
`informes\logs\resumen_alertas_diario.log` después de la primera ejecución. Confirmar que la zona
horaria local del servidor sea la de Buenos Aires para que el envío ocurra a las 08:00 argentinas.

### Web de prueba en la LAN

`scripts\instalar_web_lan.ps1` registra la API/web como tarea al iniciar sesión, enlazada al host
`10.0.20.2` en el puerto 8000:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\instalar_web_lan.ps1
```

El administrador de TI debe ejecutar `scripts\habilitar_firewall_web_lan.ps1` elevado; crea una regla
limitada a TCP 8000, host `10.0.20.2`, red `10.0.0.0/19` y perfil Domain. Luego los usuarios de esa
red abren `http://10.0.20.2:8000`. La prueba es anónima y HTTP, no debe publicarse en internet ni
redirigirse desde el router. La API también permite cambiar estados de alertas y lanzar batches.
Logs: `informes\logs\api_web.log`. Si cambia la IP o se necesita otro rango VPN, ajustar
`-HostAddress` y `-RedPermitida` y revisar la regla antes de ampliar el acceso.


## Origen real en Databricks (AVEVA Historian + maestro SGO)

- Autenticación OAuth con la cuenta corporativa (`DATABRICKS_AUTH=oauth`): la primera vez abre el
  navegador y el token queda cacheado en `~/.wellix/databricks_oauth.json`. Para el batch
  programado conviene un service principal o un token (`DATABRICKS_AUTH=token`).
- `sql/origen_pozos_aveva.sql`: pozos con tags en
  `avevahistorian.<...>.diadema_pozo_productor` (últimos 2 días) unidos a `oro.activo.pozo`
  por nombre (`DAHIS02.PZ_A_106` → `A-106`, con o sin ceros a la izquierda). Trae área,
  yacimiento, batería, estado, UWI y lat/lon. El sistema se toma del registro vigente del maestro
  SGO; BM/BME se normaliza a **AIB** y esa clasificación actual se aplica a toda la ventana,
  sin reconstruir el historial de cambios de bomba. El motor habilita PCP y AIB; BES sigue
  deshabilitado hasta conectar y validar su origen.
- `sql/origen_telemetria_aveva.sql`: agrega en el warehouse a la grilla del motor (promedio por
  intervalo; **PCP = promedio horario**, como define el catálogo) y mapea los tags: Frecuencia→V01, Torque→V02, Corriente→V03,
  Torq_Lim_Actual→V13, Corr_Lim_Actual→V14, RPM→`RPM` (auxiliar, para detectar pozo parado).
  Los nombres de señales BM/AIB se mapean desde `config/mapeo_variables.yaml` (carga mínima→V38,
  carga máxima→V39, carrera→V40, GPM→V41, vibración→V42). Además calcula `MARCHA` = fracción
  del intervalo con frecuencia > 0,5 Hz.
  Solo `Quality >= 192` (OPC Good) cuenta como dato válido.
- Los timestamps se convierten a hora local (`WELLIX_ZONA_HORARIA`). `WELLIX_RETRASO_ORIGEN_MIN`
  descuenta la latencia de AVEVA (~20 min) del "hasta" por defecto.
- `WELLIX_BACKEND=sqlserver` (actual): lee el origen de Databricks y guarda la salida en Azure SQL
  (ver sección siguiente). `hibrido` guarda en `datos_reales/salida` (JSON).
- `evaluacion.pozo_parado`: PCP se detecta con V01/RPM y MARCHA; AIB usa V41 (GPM).
  Se suprimen las reglas durante la parada y `margen_min` después del arranque; solo R03
  (falta de comunicación) sigue evaluándose. Las horas detenidas tampoco se usan como referencia.
- `evaluacion.regimen_estable`: las reglas operativas esperan una ventana completa de 24 h
  con frecuencia/RPM (PCP) o GPM (AIB) activos y estables dentro del 2 %. Un cambio de régimen,
  parada o hueco reinicia la ventana; R03 (falta de comunicación) sigue evaluándose.

Un batch de 24 h sobre los ~320 pozos tarda ~4 min (la descarga es el cuello de botella).

## Salida en Azure SQL Server

Servidor `azgeodb.database.windows.net`, bases `wellix` (producción) y `wellix_dv` (desarrollo),
esquema `dbo`, usuario SQL (`WELLIX_SQL_*` en `.env`). Requiere `pyodbc` y ODBC Driver 17/18.

- `sql/ddl_sqlserver.sql` (idempotente, `wellix init-db`): `variable`, `regla`, `condicion_regla`,
  `accion_regla`, `ejecucion_batch`, `alerta_generada`, `regla_snapshot` y `accion_tomada`
  (acciones del operador; no la usa el motor). Claves naturales del motor (`R01`, `V01`,
  `ALT-…`, `BATCH-…`), JSON en `NVARCHAR(MAX)`, fechas `DATETIME2` en hora local de planta.
- `sql/sqlserver_borrar_tablas.sql`: **destructivo**, borra las tablas (se usó para reemplazar el
  modelo anterior con claves INT IDENTITY).
- Escritura con staging en `#tabla` temporal + `MERGE`: el catálogo no se borra (las alertas lo
  referencian por FK), las alertas existentes solo actualizan `fecha_fin_evento`, y en cada batch
  las reglas evaluadas se sincronizan en `regla` aunque el catálogo se lea del Excel.

```powershell
python -m wellix init-db          # crea tablas faltantes en WELLIX_SQL_DATABASE
python -m wellix cargar-catalogo  # Excel -> variable/regla/condicion_regla/accion_regla
python -m wellix ejecutar-batch
```

## Telemetría BES (Azure SQL)

> **Estado del ruteo:** PCP y BM/BME (AIB en el catálogo) se evalúan según el sistema vigente
> de SGO. BES sigue deshabilitado; `WELLIX_BES_SQL_DATABASE` está comentado en `.env`, así que
> esos pozos no se leen ni aparecen en la web.

La tabla `dbo.telemetria_pampa_bes` (base `wellix`) trae cada registro completo como texto
`pozo;variable;valor;inicio;fin` en la columna `Pozo` (las otras columnas en NULL), sin índices
(heap de 36,8 M filas). No se modifica: `sql/crear_telemetria_bes.sql` crea la tabla tipada
`dbo.telemetria_bes` (PAGE compression, índice clustered `(pozo, variable, inicio)`) con una sola
lectura del origen (≈14 min de carga + 39 min de índice en GP_Gen5_2). Quedaron 35,39 M filas;
≈1,46 M registros del origen no tenían el formato esperado y se descartaron.
Para refrescarla hay que volver a ejecutar el script (o cargar incrementalmente por `inicio`).

- `WELLIX_BES_SQL_DATABASE=wellix` activa el origen compuesto: pozos PCP/BM de Databricks + pozos BES
  (`PC-xxxx`, 76) de SQL, con atributos de `oro.activo.pozo` (`sql/origen_pozos_bes.sql`; 67 son ECS).
- Lecturas solo por búsquedas en el índice: lista de pozos con un bucle `TOP 1 … > anterior`, y la
  telemetría por pares (pozo, variable) explícitos (≈800 lecturas lógicas para 10 pozos × 3 días).
- `config/origen_bes.yaml`: mapeo a catálogo (IRMSA/B/C → V16 promedio de fases, VRMS* → V15,
  Frecuencia → V17, PFondo → V19, PBP → V20, Factor Potencia → V22, TBP → V23, TMotor → V25,
  TFondo → V26; nombres alternativos Corriente, `Pres  Fondo`, Temp Fondo, Presion de Tubing). Los registros son por cambio: se toma el valor vigente en cada minuto (incluido el
  último cambio anterior a la ventana) y se promedia en la grilla de 10 min; los huecos
  (`fin` < siguiente `inicio`) quedan sin dato. `MARCHA` = fracción del intervalo con Frecuencia > 0,5 Hz.
- Pozos fuera del proyecto: sin ninguna señal de bomba (`variables_bomba`: IRMS*, Frecuencia, Corriente;
  PC-1030, PC-1042, PC-1172, PC-1177 y PC-2004 solo tienen sensores de boca de pozo) o con su último dato
  más de `max_antiguedad_dias` (30) anterior al más reciente de la fuente (30 pozos con datos hasta 2021–2025).
  Quedan 41 pozos BES.
- **Los datos terminan el 11/02/2026** (exportación estática): un batch con la hora actual da R03 en
  todos los pozos BES. Para evaluar, usar una ventana histórica (`--desde/--hasta`).

## Semántica de evaluación

- Los datos se llevan a una **grilla regular** por pozo según el sistema
  (`evaluacion.frecuencia_grilla`: PCP 60 min, resto 10 min). Una ventana de W minutos ocupa
  `round(W/paso)+1` puntos (mínimo 2): en PCP las ventanas ≤ 60 min comparan dos horas consecutivas.
- Valores fuera de los límites físicos del catálogo se descartan (salvo para R02 y reglas de variable congelada).
- `TASA_CAMBIO`: `DENTRO_DE` compara el valor actual con el máx/mín de la ventana; `SOSTENIDA` compara medias de ventanas consecutivas.
- `ESTABILIDAD`/`CONGELADA`: (máx−mín)/|media| ≤ tolerancia; en `SOSTENIDA` además la media no cambia vs. la ventana previa.
- `FLUCTUACION`: amplitud relativa > p con al menos una subida y una bajada.
- `DESVIACION`: toda la ventana fuera de referencia ± p (referencia = media de las 24 h previas).
- `PCT_SETPOINT`: valor/setpoint ≥ 1−p (setpoint con forward-fill).
- `UMBRAL`: límites mín/máx del catálogo. `SIN_DATOS`: ninguna variable de telemetría con datos en la ventana.
- Condiciones combinadas con el `operador_logico` de cada fila (une con la siguiente; Y precede a O).
- Reglas con variable `TODAS` se evalúan por cada variable disponible del sistema (las de setpoint se excluyen en reglas de congelamiento).
- Reglas cuyas variables no están disponibles quedan como *no evaluables* y **no se informan** (solo log de depuración);
  `log_errores` del batch contiene solo errores reales.
- `omitir_pozos_sin_datos`: pozos sin ningún valor válido en toda la ventana leída (incluido el lookback;
  registros solo con calidad OPC no cuentan) no se evalúan ni generan alertas.
  Las condiciones listadas en `condiciones_opcionales` se omiten si no hay datos (queda registrado en
  `condiciones_omitidas` de la alerta). `activa: false` desactiva una regla.

### Ajustes a reglas del Excel (`config/parametros_reglas.yaml`)

- **R05** desactivada: no existe en AVEVA el límite/setpoint de frecuencia (V44). Reactivar con `activa: true` cuando exista el tag.
- **R07**: datos horarios ⇒ caída ≥ 20 % de torque y corriente entre dos horas consecutivas
  (el Excel pide ≤ 5/10 min). Usa Torque + Corriente como la condición del Excel (la descripción menciona Frecuencia).
- **R12** (BES): V22 (factor de potencia) no lo calcula el VSD ⇒ condición opcional; se evalúa con corriente + presión de fondo.
- **R15** (AIB): condición de Carga mínima corregida a SUBE (el nombre dice "Carga Mínima ↑"; el Excel tenía BAJA).
- **R01**: `agrupar_variables` ⇒ una alerta por pozo y episodio (`id_variable = TODAS`), con
  `variables_afectadas` en la evidencia. `requiere_todas_variables`: solo alerta cuando torque **y**
  corriente quedan fijos a la vez. AVEVA almacena por excepción (banda muerta) y la tabla
  `diadema_pozo_productor` interpola a 1/min, así que una señal sola constante es normal.
- **R03**: la evidencia incluye `calidad_opc` (código OPC más frecuente de las muestras no válidas,
  variable auxiliar `CALIDAD` del SQL) y `diagnostico` (p.ej. "Falla de comunicación (OPC 24)").
- **R01 / R03** con `solo_vigente`: el corte de comunicación (o congelamiento total) solo se informa si
  sigue en ese estado en el último punto de la ventana al correr el proceso; los ya resueltos no alertan.
- `evaluacion.excluir_estados_pozo: [Suspendido]`: esos pozos no se evalúan.
- **R20 – Evaluación de arranque** está cargada en el catálogo, pero deshabilitada y sin condiciones
  ejecutables hasta que Operaciones defina los parámetros de aceptación. Su referencia prevista requiere
  al menos 24 h de telemetría válida.

Cada alerta guarda `id_alerta` determinístico (pozo, regla, variable, inicio), `id_version_regla`
(hash de la definición), `ref_snapshot_reglas` (catálogo + parámetros usados) y la evidencia
(`condiciones_disparadas`) con valores observados.

## Simulación histórica e informe de validación

`scripts/simular_historico.py` simula el batch programado sobre un período pasado (lee la telemetría
una vez por lote y evalúa cada corrida en memoria con la misma lógica del batch), consolida las
detecciones en episodios y genera un Excel para validar con operación (hojas Resumen, Observaciones,
Por regla, Detalle con columnas a completar, Por pozo, Por semana, Cobertura datos):

```powershell
$env:PYTHONPATH='I:\Wellix'
python scripts\simular_historico.py --dias 60 --cada-horas 6 --salida informes\validacion_alertas_60d.xlsx
python scripts\simular_historico.py --sistema BES --hasta 2026-02-11T06:00 --salida informes\validacion_alertas_BES_60d.xlsx
```

No escribe en la base. 336 pozos × 240 corridas ≈ 36 min.

### Cruce con pullings reales

`scripts/cruce_pullings.py` contrasta los episodios de una simulación con la solapa
'Pullings realizados' de la planilla de Seguimiento de Ingeniería. Fecha de falla = 'Fecha entrada
en espera' (o la del pulling si falta); falla = Tipo `sp`/`m`. Mide, por regla, sensibilidad
(fallas con alerta en los N días previos), precisión (episodios seguidos de falla), tasa base en pozos
sin falla y lift. Los pozos de la planilla se normalizan (C-0139 → C-139, AE-1039 → KMAE-1039).

```powershell
python scripts\simular_historico.py --dias 150 --sistema PCP --salida informes\simulacion_pcp_150d.xlsx
python scripts\cruce_pullings.py --pullings "Seguimiento de Ingenieria.xlsm" --simulacion informes\simulacion_pcp_150d.xlsx --ventana-dias 30
```

## API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/salud` | Estado y backend |
| GET | `/api/alertas` | Filtros: `estado`, `severidad`, `sistema`, `id_regla`, `id_pozo`, `desde`, `hasta` (fecha/hora local); también admite `ultimas_horas` |
| GET | `/api/alertas/{id}` | Detalle enriquecido (pozo, regla) |
| POST | `/api/alertas/{id}/estado` | `{"estado": "RECONOCIDA", "usuario": "...", "notas": "..."}` |
| GET | `/api/alertas/{id}/telemetria?rango=2h\|12h\|24h\|48h\|7d` | Series de las variables de la regla |
| GET | `/api/pozos`, `/api/variables`, `/api/reglas` | Maestros y catálogo con parámetros efectivos |
| GET/POST | `/api/batches` | Historial / lanzar batch (`{"desde","hasta","pozos"}`) |

La web toma los datos de la API; si no responde, muestra los datos de ejemplo del prototipo.
Para ubicar pozos en el mapa GIS, la tabla de pozos debe traer columnas `lat`/`lon`
(otras columnas útiles: `uwi`, `area`, `yacimiento`, `bateria`, `estado`, `profundidad`,
`bruta_petroleo`, `neta_petroleo` y `fecha_control`, que se obtienen del último control de producción disponible).
Los límites se sirven desde `web/limites_cateos_diadema.geojson`, convertido de los
Shapefile `Cateos_DIAD` y `Minas_KM20`, ambos en WGS 84. Incluye los 12 cateos del área
Diadema y 28 polígonos de minas KM20; se excluyeron los polígonos "La Argentina" y "La
Ilusión" por estar fuera del área. El mapa permite zoom con rueda y controles, desplazamiento
por arrastre y restablecimiento de la vista. La aplicación no requiere un lector de Shapefile
en tiempo de ejecución. El filtro de cateo filtra los pozos, pero mantiene todos los límites
visibles como referencia.

## Pendientes / a definir con negocio

- Completar los `[X]` en `config/parametros_reglas.yaml` (hoy con valores por defecto).
- Validar los ajustes de R05/R07/R12/R15 (ver arriba) y `marcha_minima` (0,9).
- Producción (`wellix`): migrada al DDL nuevo con el catálogo cargado; el batch apunta a `WELLIX_SQL_DATABASE`.
- Telemetría BES: definir la carga periódica de `telemetria_pampa_bes` → `telemetria_bes` (hoy hasta 11/02/2026).
- Calidad OPC: algunos pozos KM informan códigos atípicos (45/77/109/141/173) con valores aparentemente válidos.
- `Torq_Lim_Actual` en algunos pozos vale 800–920 (¿escala ×10?) vs. 0–100 % del catálogo.
- Pozos `Suspendido` en el maestro: excluidos (`excluir_estados_pozo`).
- R01 excluye Frecuencia (V01): con variador opera a frecuencia fija.
