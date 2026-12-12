# Migración: pestaña ORDENES_CODEX (V1.7)

**Tipo:** cambio de esquema aditivo. Es una pestaña nueva y no toca las 12 existentes.
**Quién la aplica:** el propietario, a mano en la hoja.
**Estado:** propuesta, pendiente de aplicar.

## Por qué

Hace falta que las órdenes para Codex se aprueben en la fuente operativa y queden trazables, sin dar a Claude permiso de
escritura en la hoja. Modelo de trabajo: [mano derecha](mano-derecha.md).

## Aplicar

1. En la hoja, crear la pestaña `ORDENES_CODEX`.
2. Pegar esta fila de encabezados en `A1`. Van separados por tabulador; son 15 columnas, en este orden:

```
ORDEN_ID	PROYECTO_ID	TAREA_ID	TITULO	OBJETIVO	CONTEXTO	CRITERIOS_ACEPTACION	FUERA_DE_ALCANCE	COMO_PROBAR	RIESGO	ESTADO	ISSUE_URL	PR_URL	NOTAS	ACTUALIZADO_EN
```

3. Inmovilizar la fila 1.
4. Opcional: en `RIESGO` y `ESTADO`, poner validación de datos con las listas de abajo.

**Revertir:** borrar la pestaña. Nada más la lee: el dashboard y el colector no cambian con esta migración.

## Columnas

| Columna | Regla |
| --- | --- |
| `ORDEN_ID` | `ORD-<PRY>-NNN`, por ejemplo `ORD-POS-001`. Es estable y no se reutiliza nunca, ni siquiera si la orden se cancela |
| `PROYECTO_ID` | Un ID de PROYECTOS con repositorio: `SIG`, `ECO` o `POS` |
| `TAREA_ID` | La tarea de TAREAS que avanza esta orden. Obligatoria |
| `TITULO` … `COMO_PROBAR` | Texto de la orden. Sin secretos, correos, datos de pacientes ni datos personales |
| `RIESGO` | `BAJO`, `MEDIO` o `ALTO`. Una fila `ALTO` no se aprueba desde el dashboard: se trata según DEC-POS-014 (se descompone en una orden `MEDIO` inerte por defecto más la activación del propietario, o va en vivo con él y se registra en DECISIONES; [carril ALTO](delegacion-codex.md#política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008)) |
| `ESTADO` | Ver la tabla de estados |
| `ISSUE_URL`, `PR_URL` | Las pega el propietario con lo que informe `/orden-codex` |
| `ACTUALIZADO_EN` | Fecha `AAAA-MM-DD` del último cambio |

## Estados

| De | A | Quién | Condición |
| --- | --- | --- | --- |
| — | `BORRADOR` | Propietario (pega la fila que redactó Claude) | Campos completos |
| `BORRADOR` | `APROBADA` | **Solo el propietario** | Revisó alcance y riesgo |
| `APROBADA` | `ENVIADA` | Propietario, con el `ISSUE_URL` que informa `/orden-codex` | El issue existe |
| `ENVIADA` | `PR_ABIERTO` | Propietario, con el `PR_URL` | Claude abrió el PR |
| `PR_ABIERTO` | `REVISADA` | Propietario, tras revisar el PR contra los criterios | Cada criterio tiene evidencia en el PR |
| `REVISADA` | `CERRADA` | Propietario | PR fusionado o cerrado con decisión |
| `ENVIADA`, `PR_ABIERTO` o `REVISADA` | `CERRADA` | Propietario, con **cerrar fusionado** (`orden.cerrar_fusionado`, ORD-POS-046) | El servidor relee en GitHub un PR fusionado `[ORDEN_ID]` y guarda su `PR_URL` |
| Cualquiera | `CANCELADA` | Propietario | Con motivo en `NOTAS` |

**Desde el dashboard (V1.8 F3)**, con la escritura activa ([escritura-v1-8.md](escritura-v1-8.md)), el propietario
también puede:
- crear órdenes en `BORRADOR`;
- **aprobar** (`BORRADOR` → `APROBADA`), solo si la orden está completa, su tarea existe en el mismo proyecto y el riesgo
  no es `ALTO`;
- **cancelar** cualquier orden no terminada, con un motivo que se guarda en `NOTAS`.

Con el token de GitHub configurado (F4), **aprobar también envía**:
- crea el issue `[ORDEN_ID]` en el repositorio del proyecto, o reutiliza el que ya exista;
- pasa la orden a `ENVIADA` con su `ISSUE_URL`.

Desde el 2026-10-14 las órdenes las ejecuta Claude ([órdenes](delegacion-codex.md)). En `ENVIADA`, la orden muestra
**«Copiar para Claude»**: copia el texto de la orden (repositorio, issue, título `[ORDEN_ID]` y `Closes #N`) para
pegarlo en la sesión de Claude del repositorio, que la ejecuta con `/ejecutar-orden`.

Si GitHub falla, la orden queda `APROBADA` y el botón **Enviar a Codex** reintenta sin duplicar. Después, el dashboard
detecta el PR `[ORDEN_ID]` y permite **registrar el PR** (`PR_ABIERTO`), **marcar revisada** (`REVISADA`) y **cerrar**
(`CERRADA`).

Cada cambio queda en `AUDITORIA`. Como la pestaña no tiene `VERSION`, el dashboard envía el `ESTADO` que vio el
propietario: si cambió entretanto, se rechaza y hay que recargar.

**Reglas:**
- Claude nunca cambia un estado: solo propone el cambio.
- Una orden `CERRADA` no cierra su tarea. La tarea la cierra el propietario en TAREAS.

## Idempotencia y concurrencia

- **Idempotencia.** El título del issue empieza por `[ORDEN_ID]`. Antes de crear un issue, `/orden-codex` busca ese ID
  en los issues del repositorio, abiertos y cerrados. Si ya existe, no crea otro y devuelve el enlace. Repetir la rutina
  nunca duplica.
- **Concurrencia.** Cada sesión solo procesa las órdenes de su `PROYECTO_ID`, y cada proyecto tiene un solo repositorio.
  Dos sesiones no compiten por la misma orden.
- **Auditoría.** El historial de versiones de la hoja registra quién cambió cada estado. Además, el issue y el PR quedan
  enlazados entre sí por el `ORDEN_ID` y el `TAREA_ID`.

## Columna SENSIBLE (DEC-POS-019)

**Tipo:** cambio de esquema aditivo (ORD-POS-100). Una columna nueva al final de `ORDENES_CODEX`; no cambia las otras.
**Quién la aplica:** el propietario, a mano en la hoja. **Estado:** propuesta, pendiente de aplicar.

Decide si una orden MEDIO necesita segundo revisor: con `NO`, /ordenes la da por lista con un CONFORME de `PRIMERO` o
`DELTA`; con `SI`, **vacía** o **sin la columna**, es sensible y sigue exigiendo el `SEGUNDO` (para no relajar la revisión
por omisión). En BAJO y ALTO no cambia nada.

1. En `ORDENES_CODEX`, escribir `SENSIBLE` en la primera celda libre de la fila 1 (después de `ACTUALIZADO_EN`).
2. Opcional: validación de datos con la lista `SI`, `NO`.
3. Llenar `NO` solo en las órdenes MEDIO que el propietario considere no sensibles; el resto puede quedar vacío.

El dashboard la lee si existe y no la exige: antes de aplicarla, la pestaña sigue válida y toda orden cuenta como
sensible. La API de operaciones no la escribe: una orden nueva queda vacía (= sensible) hasta que el propietario la
cambie. **Revertir:** borrar la columna; todas las órdenes vuelven a contar como sensibles.

## Columna BANDERA (DEC-POS-028, punto 3)

**Tipo:** cambio de esquema aditivo (ORD-POS-125, Planificación v2 F5b). Una columna nueva al final de `ORDENES_CODEX`,
después de `SENSIBLE` si ya existe; no cambia las otras. **Quién la aplica:** el propietario, a mano en la hoja.
**Estado:** propuesta, pendiente de aplicar.

Dice qué bandera deja inerte cada orden, para el paso **Activada** de la capa Flujo de /planificacion y el grupo
**Banderas sin encender** de «Esperando por ti» en Inicio ([diseño §4.1 y §6.4](diseno-planificacion-v2.md)).

1. En `ORDENES_CODEX`, escribir `BANDERA` en la primera celda libre de la fila 1.
2. Opcional: validación de datos con la lista de nombres reconocidos: `PM_PUEDE_REGISTRAR_PR`,
   `SEGUNDO_GEMINI_SUPERVISADO`, `TAREAS_CIERRE_PROPIETARIO`, `TIEMPOS_AGENTE`, `FINANZAS_AGENTE_MODE`,
   `ECO_PIPELINE_WRITE_MODE` (los de `web/src/lib/banderas.ts`).
3. Llenar el nombre solo en las órdenes que dejan una bandera inerte; el resto queda vacío.

Lectura: el dashboard la lee si existe y no la exige. **Sin la columna**, Activada y «Banderas sin encender» quedan
apagadas con el motivo «falta la columna BANDERA». Con la columna, Activada está hecha si la bandera está encendida
(según su función existente del servidor), no aplica si la celda está vacía y queda sin datos si el nombre no se
reconoce. «Banderas sin encender» lista las órdenes con PR fusionado y su bandera apagada. Las banderas se muestran por
su nombre en palabras y solo como encendida o apagada, nunca su valor ni un correo, y solo a la sesión del propietario.

La API de operaciones no la escribe ni la exige: las altas no cambian. Encender una bandera sigue siendo del propietario
con `deploy.sh`. **Revertir:** borrar la columna; Activada y el grupo vuelven a quedar apagados.
