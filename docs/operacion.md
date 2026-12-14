# Guía de operación — PROJECT-OS

Una página para saber quién hace qué, en qué entorno y cómo fluye una orden de punta a punta. No cambia reglas ni
decisiones: resume las vigentes y enlaza su fuente. Fecha: 2026-11-22. Si algo aquí contradice la fuente, manda la fuente.

## Roles y modelos

| Rol | Quién | Modelo | Fuente |
| --- | --- | --- | --- |
| Propietario | Aprueba órdenes; fusiona, despliega y cierra | — | [`AGENTS.md`](../AGENTS.md), DEC-POS-002 |
| PM | Planea, redacta borradores y delega; único escritor de la hoja, por la API | Claude | DEC-POS-005, DEC-POS-007; [`pm-escribir-api`](../.claude/skills/pm-escribir-api/SKILL.md) |
| Implementador | Ejecuta la orden aprobada: rama → PR con la CI en verde | La familia de `FAMILIA_IMPLEMENTADOR` ([`politica.ts`](../web/src/lib/supervision/politica.ts), fuente única) | ORD-POS-158, ORD-POS-161 |
| Primer revisor | Revisa a ciegas (orden, diff y contrato, sin la descripción del PR) | Fable, o Sonnet en BAJO | DEC-POS-008; [delegación](delegacion-codex.md#política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008) |
| Segundo revisor | Solo en MEDIO sensible, a ciegas y sin el dictamen del primero | Otra familia de Claude: nunca la del implementador (`FAMILIA_IMPLEMENTADOR`) ni la del primer revisor; si el propietario lo activa, Gemini supervisado por un firmante que cumple lo mismo | DEC-POS-008, DEC-POS-019, DEC-POS-022, DEC-POS-035; [delegación](delegacion-codex.md#medio-sensible-y-segundo-gemini-supervisado); [`supervisar-gemini`](../.claude/skills/supervisar-gemini/SKILL.md) |
| Corrector | Corrige en el mismo PR, máximo 2 rondas por orden | La del implementador (`FAMILIA_IMPLEMENTADOR`) | DEC-POS-003, DEC-POS-008; [`corregir-pr`](../.claude/skills/corregir-pr/SKILL.md) |
| Tiempos | **DEC-POS-024 APROBADA** (2026-10-28). Lunes: propone `HORAS_ESTIMADAS`, `FECHA_PLAN` e `HITO_ID`, cierres probables con evidencia, vencidas por reprogramar y altas de tareas que falten, en un paquete sin ID a POS · Ideas, que le pone el `PAQ` (solo esos tres campos y altas de tareas, escritos por el PM con el «sí PAQ» verificado; nunca cierra ni cancela); media semana: lo mismo con los días que quedan; diario: plan del día de `/planificacion` y minutos reales de ayer; viernes: lo planeado contra `TIEMPOS`. Nunca escribe en Sheets ni cambia `ESTADO` o `BLOQUEO`; `CAPACIDAD_SEMANAL` e hitos son del propietario; sin rutina programada | Claude | DEC-POS-024 (APROBADA); ORD-POS-107, ORD-POS-111; [`planear-tiempo`](../.claude/skills/planear-tiempo/SKILL.md) |
| Agente de finanzas | Por corte (días 15 y fin de mes): rendimiento de `reporte-consumo` y, con el total de factura que da el propietario, el cargo extra o el cierre «sin cargo», solo por `POST /api/finanzas/agente/…` con su token. Nunca estima, edita, borra ni registra la suscripción; inerte hasta que el propietario lo active ([/finanzas v3 §8.2](diseno-finanzas-v3.md#82-activación-solo-el-propietario-tras-aprobar-dec-pos-018-fusionar-y-desplegar-f-3)) | Claude | DEC-POS-018 (APROBADA); ORD-POS-092; [diseño v3](diseno-finanzas-v3.md) |
| Director de Marketing | **DEC-POS-037 APROBADA** (2026-11-19). Marca, identidad visual, diseño, contenido, posicionamiento y estrategia en redes; hoy QUEDANA (ECO, DEC-ECO-018) y el video de la botillería; con DEC-POS-054 critica el 100 % de las entregas del Estudio de Producción. Puerta directa: el propietario habla con él en la sesión «POS · Marketing» (etiqueta `rol:marketing`); lo que se vuelva tarea, decisión u orden lo pasa sin ID a POS · Ideas, que arma el paquete con «sí PAQ». Prepara prompts para Gemini (imágenes, investigación, borradores), que corre el propietario; el resultado va a Drive «Marketing > Para revisar» y lo generado es boceto. A Antigravity solo le pide trabajo por encargo en TAREAS con responsable «Antigravity» (DEC-POS-054), con la lista blanca y los topes de [`skill-encargos.md`](antigravity/skill-encargos.md); los Gems ya no se usan (DEC-POS-051). El tramo por pieza (guion, rodaje, aprobación, edición, publicación y métricas) va en cinco skills que dependen de la suya (ORD-POS-208): [`produccion-pieza`](../.claude/skills/produccion-pieza/SKILL.md), [`hoja-de-rodaje`](../.claude/skills/hoja-de-rodaje/SKILL.md), [`paquete-aprobacion`](../.claude/skills/paquete-aprobacion/SKILL.md), [`post-produccion`](../.claude/skills/post-produccion/SKILL.md) y [`reporte-semanal`](../.claude/skills/reporte-semanal/SKILL.md). Nunca escribe en hojas ni en repositorios de código, publica en redes o en Amazon, gasta, firma con proveedores, usa marcas de terceros como propias ni afirma que una marca está registrada sin verificarlo; la información de clientes externos no entra al repositorio | Claude | DEC-POS-037 (APROBADA); ORD-POS-164; [`director-marketing`](../.claude/skills/director-marketing/SKILL.md) |
| Colector | Workflow `manual-github-evidence.yml`. **Horario diario** a las 00:17 de Mérida (`cron: '17 6 * * *'`, 06:17 UTC; **DEC-POS-044 APROBADA**): lee la actividad de GitHub del día anterior de Mérida y añade filas a `EVIDENCIAS` y `SYNC_RUNS`. A mano registra hoy o la fecha que se le dé, y solo escribe con `sync_to_sheets`. Solo lee GitHub; no cierra tareas ni decide. **Credenciales** (ORD-POS-174 y ORD-POS-184): Workload Identity Federation, sin llave, como la cuenta propia `project-os-colector`, solo Editor de la hoja; la clave JSON anterior se retiró y `src/sync_sheets.py` ya no la lee ([guía](colector-wif.md)). **Apagarlo:** *Actions → el workflow → ⋯ → Disable workflow*. **Si falla:** el log de la corrida, el token de lectura de GitHub, la variable `COLECTOR_WIF_PROVIDER`, que la hoja siga compartida con la cuenta del colector, y repetir a mano con la fecha. Detalle en [Horario del colector](#horario-del-colector-dec-pos-044-aprobada) | — (GitHub Actions, Python) | DEC-POS-044 y DEC-POS-045 (APROBADAS); ORD-POS-172, ORD-POS-174, ORD-POS-183 y ORD-POS-184; [`sheets-sync-setup.md`](sheets-sync-setup.md); [`colector-wif.md`](colector-wif.md) |

Cada función corre en una sesión separada; el revisor nunca es la sesión que implementó y usa otro modelo (DEC-POS-002,
[`AGENTS.md`](../AGENTS.md)). Sin auditor externo: ChatGPT ya no participa (DEC-POS-008).

**Familia del implementador (ORD-POS-158, ORD-POS-161).** Vive en un solo lugar: la constante `FAMILIA_IMPLEMENTADOR`
de [`politica.ts`](../web/src/lib/supervision/politica.ts). Los documentos y las skills no nombran un modelo como
implementador ni como `SEGUNDO`: dicen «la familia del implementador» y remiten a esa constante. La regla (DEC-POS-035):
el `SEGUNDO`, venga de donde venga, nunca es de la familia del implementador ni de la del `PRIMERO` o `DELTA`. El código
(`segundoDeOtroModelo`) la hace cumplir en las dos vías, `claude` y `gemini-supervisado`: un `SEGUNDO` firmado por la
familia del implementador deja la orden en «Falta segundo revisor». Si cambia quien implementa, se cambia la constante
en un PR. Si una corrección la hace otra familia, el código no lo distingue: solo conoce `FAMILIA_IMPLEMENTADOR`.

**Modelo real de cada sesión (ORD-POS-165, DEC-POS-039; apagado sin `SUPERVISION_MODELO_SESION=true`).** El dashboard
no puede leer el modelo de una sesión: el token de cada rutina solo dispara
([referencia](https://platform.claude.com/docs/en/api/claude-code/routines-fire)) y la respuesta no trae el modelo. Con
la bandera encendida, que pone solo el propietario con `deploy.sh`, el PM lee `configured_model` y `last_served_model`
con `get_session` y los da de alta por la API (`orden.modelo_sesion`,
[escritura §14](escritura-v1-8.md#14-modelo-real-de-las-sesiones-ord-pos-165-dec-pos-039)). La supervisión usa entonces
ese registro y no el campo `modelo` del dictamen ni la constante:

- Solo se registran sesiones que el dashboard lanzó para la orden: la de implementación (comentario de lanzamiento del
  issue) y las de revisión y corrección (AUDITORIA). El dictamen `REV-<orden>-<n>` se enlaza con su sesión por la clave
  `orden|revisar|head|n` del lanzamiento. Una orden implementada o revisada a mano no es verificable.
- Quien implementó es la sesión de implementación más cada corrección lanzada; todas necesitan registro en el head
  actual. Tras un push hay que registrar de nuevo.
- Cada sesión aporta la familia de su modelo configurado y la del servido. Si falta un registro, un modelo no se
  reconoce o alguna familia del `SEGUNDO` coincide con las de quien implementó o las del `PRIMERO` o `DELTA`, sigue
  «Falta segundo revisor».
- Con la bandera encendida, `modelo` puede faltar en el dictamen si su sesión tiene registro; apagada, todo sigue como
  arriba.

## Entornos

| Entorno | Qué corre ahí | Qué nunca corre ahí | Fuente |
| --- | --- | --- | --- |
| POS · Ingeniería | Implementar, revisar y corregir (las 4 rutinas) | Escritura en la hoja: no tiene el secreto de red de la API ni usa el conector de Sheets | Orden ORD-POS-047; [`AGENTS.md`](../AGENTS.md) |
| POS · PM | Solo el escritor PM, por la API: altas con [`scripts/pm-alta.sh`](../scripts/pm-alta.sh), edición de campos permitidos de tareas y, con el «sí» citado y fechado del propietario, aprobar y enviar órdenes BAJO o MEDIO con [`scripts/pm-transicion.sh`](../scripts/pm-transicion.sh); marcar REVISADA solo con dictamen CONFORME de PRIMERO o DELTA y, en MEDIO sensible, también SEGUNDO de otro modelo en el mismo head (DEC-POS-019; gemini-supervisado según DEC-POS-022, solo si el propietario encendió `SEGUNDO_GEMINI_SUPERVISADO`); registrar el PR detectado (ENVIADA → PR_ABIERTO) solo si el propietario encendió `PM_PUEDE_REGISTRAR_PR` (ORD-POS-063) | Implementar, revisar o corregir; cancelar o cerrar órdenes; cualquier transición de una orden ALTO; cambiar `ESTADO` o `BLOQUEO` de tareas, también cerrarlas con `…/completar` (DEC-POS-023: solo el propietario) | DEC-POS-005, DEC-POS-011 (ORD-POS-055, 057 y 059); [`AGENTS.md`](../AGENTS.md); [`pm-escribir-api`](../.claude/skills/pm-escribir-api/SKILL.md) |
| POS · Ideas | Conversar las ideas con el propietario y entregar paquetes `PAQ-AAAA-MM-DD-NN` al PM, cada uno terminado en «Responde sí PAQ-… para autorizar las altas»; abrir PRs en NOTAS **solo cuando el propietario lo pide** ([`revisar-ideas`](../.claude/skills/revisar-ideas/SKILL.md)), también el que toque `*/referencia/antigravity/`, las skills de Antigravity: una sesión de agente puede abrir ese PR ([notas](notas.md#skills-de-antigravity)) | Leer `privado/` de NOTAS; push a `main` de NOTAS, salvo la escritura directa limitada en `_contexto/`, `*/contexto.md`, `*/referencia/` y la sección `## Referencia` de los `indice.md` ([notas](notas.md#escritura-directa-limitada-pos--ideas)); commit directo a `main` en `*/referencia/antigravity/`; fusionar un PR de NOTAS: solo el propietario fusiona; escribir en la hoja; tomar un «sí PAQ» por algo más que altas: nunca aprueba, envía, cancela ni cierra | Orden ORD-POS-056, ORD-POS-060 (DEC-POS-013), ORD-POS-179 y ORD-POS-182; [notas](notas.md) |
| Cloud Shell del propietario | Banderas, secretos, IAM, rutinas y tokens; el despliegue solo como plan B (DEC-POS-040, punto 2) | Nada que lance Claude: Claude solo da el script | [`deploy.sh`](../web/deploy/cloudrun/deploy.sh) (cabecera); [Despliegue](#despliegue) |
| GitHub Actions, environment `produccion` | El botón de despliegue: la imagen de `main` y `DEPLOY_COMMIT_SHA`, cuando el propietario lo dispara y lo aprueba | Banderas, variables, secretos o IAM; nada que dispare o apruebe un agente | DEC-POS-036, DEC-POS-040; [guía](despliegue-boton.md) |
| Mac, propietario | El usuario macOS del propietario: fusionar PRs con `gh` ([Fusión](#fusión-y-main-protegida)); `clasp`, solo él y por sesión | Antigravity y Claude Code local; una sesión de `gcloud` abierta; Remote Control, salvo a pedido y en una carpeta sin credenciales | DEC-POS-040 (puntos 3 y 4); [candados](mac/candados.md) |
| Mac, taller | El usuario macOS «taller», cuenta estándar: Antigravity como taller diario y Claude Code local, con clones de solo lectura. Antigravity lee el Drive del propietario salvo los libros del hospital; solo escribe entregas nuevas (DEC-POS-049) | `gh` con escritura, `clasp` y `gcloud`; el Gmail principal del propietario; escribir en hojas, NOTAS o repositorios; fusionar o empujar a `main` | DEC-POS-034, DEC-POS-040 (punto 3), DEC-POS-049; [candados](mac/candados.md); [guía del Estudio](mac/estudio-propietario.md) |

El token de la API lo añade el proxy del entorno POS · PM; nadie lo lee, imprime ni pide
([`pm-escribir-api`](../.claude/skills/pm-escribir-api/SKILL.md#token)).

Regla de permiso en POS · PM (la añade el propietario; ORD-POS-062): además de `Bash(bash scripts/pm-alta.sh:*)`, para
que el escritor apruebe, envíe y marque REVISADA sin un `curl` a mano, permite `Bash(bash scripts/pm-transicion.sh:*)`.
El script solo hace `PATCH` a `/api/operaciones/ordenes/<ORD-PRY-NNN>` con `APROBAR`, `ENVIAR` o `REVISAR`
([`scripts/pm-transicion.sh`](../scripts/pm-transicion.sh)).

Los candados de la cuenta «taller» (plantilla de managed-settings) y su verificación de solo lectura,
[`scripts/mac-verificar.sh`](../scripts/mac-verificar.sh), están en [candados](mac/candados.md) (ORD-POS-169,
[#374](https://github.com/jlpulido107-bit/PROJECT-OS/pull/374)); los instala y los verifica solo el propietario.

### Barandales (hook PreToolUse, ORD-POS-189)

Los «nunca» que se pueden detectar en un comando también los frena un hook de Claude Code, no solo el texto de
[`AGENTS.md`](../AGENTS.md). Vive en [`.claude/hooks/barandales.py`](../.claude/hooks/barandales.py) y se carga desde
[`.claude/settings.json`](../.claude/settings.json) en toda sesión que abra este repositorio (Bash, Read, Edit, Write,
MultiEdit, NotebookEdit, Grep, Glob y herramientas `mcp__…`). Si una llamada rompe un barandal, no se ejecuta y el
agente ve «Bloqueado por un barandal de PROJECT-OS: <regla> (<DEC>)».

| Qué bloquea | Ejemplos | Fuente |
| --- | --- | --- |
| Push a `main` | `git push origin main`, `HEAD:main`, `git push` sin refspec estando en `main` | DEC-POS-040, punto 5 |
| Push forzado | `--force`, `-f`, `--force-with-lease`, `--mirror`, refspec con `+` | DEC-POS-040, punto 5 |
| Fusionar | `gh pr merge` (también con `-R`); `gh api` o `curl` a `…/pulls/N/merge`, `…/merges` o `…/auto_merge`; la mutación GraphQL; `merge_pull_request` y `enable_pr_auto_merge` de un MCP | DEC-POS-033 |
| Cambiar `.github/workflows/` | Edit, Write, MultiEdit o NotebookEdit ahí; `>`, `tee`, `cp`, `mv`, `rm`, `sed -i`, `git rm` hacia ahí (también tras un `cd`); `create_or_update_file`, `push_files` o `delete_file` de un MCP con esa ruta | DEC-POS-036, corregida por DEC-POS-040 |
| Desplegar | ejecutar `deploy.sh` (`bash`, `sh`, `./`, `source`); `gcloud run deploy` | DEC-POS-036, corregida por DEC-POS-040 |
| `clasp push` | `clasp push`, `npx clasp push`, `npx @google/clasp push` | DEC-POS-040, punto 4 |
| Secretos | leer o escribir `.env`, `.env.*`, llaves (`*.pem`, `*.key`, `*.p12`, `id_rsa`…) o `credentials*.json`, también con comodines (`.env*`) o en mayúsculas; las plantillas `.env.example` pasan | [`AGENTS.md`](../AGENTS.md), Reglas; sin DEC propia |
| Escribir en Sheets con el conector | por nombre, sea cual sea el servidor (en la nube es `mcp__<uuid>__…`): `update_values`, `append_values`, `batch_clear_values`, `insert_dimension`, `update_formulas`, `update_spreadsheet`, `copy_sheet_to_another_spreadsheet`…; y toda herramienta con «sheet» en el servidor o el nombre y un verbo de escritura | DEC-POS-005 |

Pasan, entre otros: `git push -u origin claude/…`, `grep … deploy.sh`, leer `.github/workflows/` y las herramientas
de lectura del conector de Sheets (`get_values`, `get_spreadsheet`; get, read, list, search). Los comandos se
revisan también tras `then`, `do`, `{`, `!`, `sudo -u …`, dentro de `bash -lc '…'` o `$(…)` y con `git -c k=v`. Nombrar
un archivo no es usarlo: el patrón de `grep`, el texto de `echo`, el mensaje de un commit, `bash -n deploy.sh`, `ls`,
el filtro de `jq` o de `gh … --jq` y el cuerpo de un heredoc que no va a un shell pasan. Los comentarios (`# it's`) y un
`<<palabra` entre comillas no cambian cómo se leen las líneas siguientes; el cuerpo de un heredoc se revisa si la línea
que lo abre lleva un shell o intérprete (también tras una tubería: `cat <<EOF | bash`), si no cierra o si ejecuta `$(…)`;
`bash -euo pipefail -c '…'` y las demás opciones con valor (`-o`, `-O`) se revisan por dentro. Ante la duda (una comilla
o un paréntesis sin cerrar) el hook falla cerrado: revisa cada trozo del comando como si fuera un comando. Además, `permissions.blockWritesOutsideWorkingDirectories`
está en `true`: Write, Edit y NotebookEdit no escriben fuera de las carpetas de trabajo (no limita la terminal).

Límites: el hook lee el texto del comando, no lo ejecuta; un comando armado para esquivarlo (variables, scripts
intermedios) puede pasar, y lo que no reconoce sigue regido por [`AGENTS.md`](../AGENTS.md). También puede frenar de
más (p. ej., un GET a `…/pulls/N/merge`, `rm -rf x/.*`, un `jq` con opciones de valor poco comunes o, con una comilla
sin cerrar, el texto de un `echo`): se reescribe el comando, no se apaga el hook. No protege su propio
archivo ni `settings.json`, y un fallo interno del script deja pasar la llamada. La plantilla de la Mac
(managed-settings) es aparte y la instala el propietario ([candados](mac/candados.md)). Pruebas:
[`tests/test_hook_barandales.py`](../tests/test_hook_barandales.py).

## Las 4 rutinas y su disparo

Todas son rutinas de Claude Code con disparador de API y **sin horario**; las dispara el dashboard con datos validados,
nunca texto libre. Fuente: [rutina de Claude](rutina-claude.md).

| Rutina | Se dispara | Hace | Skill |
| --- | --- | --- | --- |
| Ejecutar orden | Al pulsar **Aprobar y crear el issue** en `/ordenes` (una sola vez) | Valida el issue y abre el PR | [`ejecutar-orden`](../.claude/skills/ejecutar-orden/SKILL.md) |
| Revisar (Fable, o Sonnet en BAJO) | Botón **Lanzar revisión** (primera revisión o delta tras corrección) | Dictamen a ciegas | [`revisar-orden`](../.claude/skills/revisar-orden/SKILL.md) |
| Segundo revisor (otra familia que el implementador y el primer revisor) | Botón **Lanzar segundo revisor** (solo MEDIO sensible) | Dictamen a ciegas, sin el del primero | [`revisar-orden`](../.claude/skills/revisar-orden/SKILL.md) |
| Corregir PR | Botón **Pedir corrección** (dictamen `CAMBIOS`, ronda menor que 2) | Commit nuevo en la misma rama del PR | [`corregir-pr`](../.claude/skills/corregir-pr/SKILL.md) |

**Supervisor de Gemini (ORD-POS-099).** Del 2026-10-27 al 2026-11-02 no es rutina: el propietario abre el PR sombra,
comenta `/gemini review` y lanza una sesión de POS · Ingeniería (Sonnet) con los datos del `SEGUNDO` y «supervisa Gemini,
modo medición»; publica en el PR sombra y no cuenta. Desde el 2026-11-03, solo si el propietario lo activa, **Lanzar
segundo revisor** apunta a la rutina nueva `PROJECT-OS · supervisar Gemini` (modo operación) y la del `SEGUNDO` de
origen `claude` queda configurada para volver ([prueba Gemini §3 y §8](prueba-gemini.md#8-transición-y-retiro-de-fable-2026-11-03)). Comentar
`/gemini review` es del propietario; pasarlo al PM exige una decisión que amplíe DEC-POS-005 y DEC-POS-011.

En `/ordenes` aparece un solo botón según el dictamen del PR; nunca con riesgo ALTO ni si el head cambió desde que cargó
la página. Los botones de revisión y corrección solo aparecen cuando el propietario crea esas rutinas y sus secretos
(ORD-POS-037, [rutina de Claude](rutina-claude.md#botones-revisar-y-corregir-en-ordenes-ord-pos-037)). Plan B si la
llamada falla: **Ejecutar con Claude** o **Copiar para Claude** ([delegación](delegacion-codex.md#ciclo)).

**Sin «sí» por ronda (DEC-POS-033, APROBADA).** Lanzar PRIMERO, DELTA, SEGUNDO y corrector de una orden BAJO o MEDIO en
`PR_ABIERTO` está autorizado de forma permanente: el PM no pide «sí», siempre sobre el head actual y con máximo 2
rondas de corrección. Cancelar, cerrar, ALTO, fusionar, desplegar y banderas siguen siendo solo del propietario.

### Horario del colector (DEC-POS-044, APROBADA)

El colector no es una rutina de Claude: es el workflow `.github/workflows/manual-github-evidence.yml`. **DEC-POS-044
está APROBADA** (DECISIONES fila 89, 2026-11-23; [`AGENTS.md`](../AGENTS.md)): corre solo cada día, con el `schedule`
que puso el propietario. Ningún agente edita `.github/workflows` ni dispara el workflow.

**Horario.** Todos los días a las 06:17 UTC, que son las 00:17 de Mérida (`America/Merida`, UTC−6, sin horario de
verano; `cron: '17 6 * * *'`, ORD-POS-183). GitHub solo corre un `schedule` desde `main` y lo puede retrasar horas:
del 28 al 30 de noviembre de 2026 lo hizo entre 8 y 11 horas ([guía](colector-wif.md#horario-de-las-0017-ord-pos-183)).

**Qué día registra.** Por horario, el **día anterior** de Mérida completo, aunque la corrida salga tarde. A mano y sin
`report_date`, hoy; con `report_date`, esa fecha. A mano la sincronización sigue apagada por defecto: solo escribe con
`sync_to_sheets`. El job `sync` sincroniza el informe que dejó `report` en la misma corrida, sin volver a calcular la
fecha.

**Credenciales: WIF, sin llave** (ORD-POS-174 y ORD-POS-184). `sync` entra a Google con Workload Identity Federation,
sin claves ni secretos de Google, como la cuenta `project-os-colector`, que solo es Editor de la hoja maestra. La
clave JSON anterior ya no existe: el propietario borró sus dos llaves, el secreto
`PROJECT_OS_GOOGLE_SERVICE_ACCOUNT_JSON` y el acceso de esa cuenta a la hoja
([guía, paso 8](colector-wif.md#8-retirar-el-secreto-json-y-la-clave)). `src/sync_sheets.py` ya no lee esa variable:
sin credencial de WIF falla con un mensaje claro y no escribe. No hay vuelta a la clave.

**Fuente revisada (DEC-POS-045).** El workflow real nunca es un texto retocado a mano: es la copia exacta de
[`web/deploy/github/manual-github-evidence.yml`](../web/deploy/github/manual-github-evidence.yml), la única fuente,
que el propietario pone en un PR suyo (la vigente, en el [#406](https://github.com/jlpulido107-bit/PROJECT-OS/pull/406)).
Las dos fuentes de transición, la de la clave y la de WIF con el horario de las 05:00 UTC, se retiraron con
ORD-POS-184.

El preflight de aceptación (`web/scripts/ops/preflight-aceptacion.mjs`, que `npm test` corre sobre el repositorio real)
solo tolera ese `schedule` si la copia es **idéntica byte a byte** a esa fuente. `P11` admite `schedule` únicamente
en `manual-github-evidence.yml` y únicamente así; `P12` lo excluye solo en ese caso y solo si sus eventos son
exactamente `schedule` y `workflow_dispatch`. Un byte distinto, la fuente ausente, `push` o `pull_request` en el
colector, u otro workflow con `schedule` dan FALLO y la validación de los PR queda en rojo. `P15` da OK solo si,
además, entra a Google únicamente por WIF, sin ninguna clave. Para cambiar el horario se cambia primero la fuente, con
su orden y su revisión, y después el propietario la vuelve a copiar
([guía](colector-wif.md#horario-de-las-0017-ord-pos-183)).

**Límites conocidos.**

- GitHub puede retrasar la corrida horas. El día no se pierde: registra el día anterior completo. Solo si el retraso
  pasara de la medianoche siguiente de Mérida registraría un día después, y el que tocaba quedaría sin informe.
- Si GitHub omite una corrida, ese día queda sin informe y ninguna corrida posterior lo recoge sola. Se recupera
  corriendo el workflow a mano con esa fecha: la sincronización no duplica filas.
- GitHub desactiva solo los `schedule` de un repositorio público tras 60 días sin actividad.

**Cómo apagarlo** (solo el propietario).

- *Actions → PROJECT-OS — Manual GitHub evidence report → ⋯ → Disable workflow*. Apaga también la ejecución manual
  hasta pulsar *Enable workflow*.
- El workflow no se retoca a mano: dejaría de ser idéntico a su fuente y el preflight daría FALLO. Para quitar el
  horario de forma definitiva se cambia la fuente con una orden y se vuelve a copiar.

**Qué revisar si falla** (*Actions →* la corrida en rojo):

1. El job y el paso que falló. En `report`: *Run unit tests* es una prueba rota en `main`; *Collect read-only
   evidence*, el secreto `PROJECT_OS_GH_READ_TOKEN` (caducado o sin permiso de lectura) o un error de la API de GitHub.
2. En `sync`, la tabla de la [guía](colector-wif.md#si-falla): la variable `COLECTOR_WIF_PROVIDER`, el binding de la
   cuenta del colector y la hoja compartida con ella. Un informe con errores de recopilación o encabezados cambiados
   en `EVIDENCIAS` o `SYNC_RUNS` se rechaza sin escribir ([garantías](sheets-sync-setup.md#garantías-y-límites)).
3. En la hoja, la última fila de `SYNC_RUNS`: fecha y conteos de la última corrida buena.
4. Recuperar el día: correr el workflow a mano con `report_date` y `sync_to_sheets` activado. No repite evidencias.
5. Si no hubo corrida: el workflow está en *Disabled*, o GitHub la retrasó o la omitió.

## Flujo de una orden por riesgo

Común a todas: el PM redacta el borrador → el propietario lo aprueba en `/ordenes` (`ENVIADA` + issue `[ORD-…]`) →
la rutina de ejecución abre el PR → **Registrar el PR detectado** (`PR_ABIERTO`) → revisión según el riesgo → el
propietario decide. Fuente: [delegación](delegacion-codex.md#ciclo) y la
[política por riesgo](delegacion-codex.md#política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008) (DEC-POS-003, DEC-POS-008).

| Riesgo | Revisión | Botones en `/ordenes` tras el PR |
| --- | --- | --- |
| BAJO | Un revisor Claude a ciegas, con modelo distinto al que implementó | **Lanzar revisión** → si `CAMBIOS`, **Pedir corrección** → **Lanzar revisión** (delta); hasta 2 rondas |
| BAJO solo docs | Sin revisor automático | Ninguno: decide el propietario con el PR |
| MEDIO | Fable completo; re-revisión del delta tras cada corrección; si es sensible (`SENSIBLE` vacía o `SI`), un SEGUNDO de otra familia que el implementador (`FAMILIA_IMPLEMENTADOR`) y el primer revisor, de origen `claude` o gemini-supervisado, antes de fusionar (DEC-POS-019, DEC-POS-022, DEC-POS-035) | **Lanzar revisión** → **Pedir corrección** ↔ **Lanzar revisión** (delta), máx. 2 rondas → si es sensible, **Lanzar segundo revisor**; luego escala al propietario |
| ALTO | No se delega tal cual: se descompone en una orden MEDIO de código inerte por defecto (sigue la fila MEDIO) más la activación del propietario; si no se puede, en vivo con el propietario y registrado en DECISIONES ([carril ALTO](delegacion-codex.md#política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008), DEC-POS-014) | Ninguno para la fila ALTO |

Ningún dictamen autoriza fusión, despliegue ni cierre, y un PR fusionado no cierra la tarea por sí solo
([delegación](delegacion-codex.md#ciclo)).

## Fusión y main protegida

`main` está protegida desde el 2026-11-21 (DEC-POS-040, punto 5): PR obligatorio y sin force-push en PROJECT-OS, SIGSAH
y RADAROS; sin force-push ni borrado en NOTAS. Nadie empuja a `main`: todo entra por PR.

Fusiona solo el propietario, desde su usuario de la Mac o desde la web de GitHub. Con `gh`, atado al head que se
revisó:

```bash
gh pr merge <PR> --merge --match-head-commit <SHA completo del head revisado>
```

`--match-head-commit` hace que GitHub rechace la fusión si el head del PR ya no es ese commit: lo que se fusiona es lo
que se dictaminó. El SHA es el head del dictamen CONFORME, completo. Si la fusión se rechaza, hubo un commit posterior
y toca revisar el delta, no reintentar con el SHA nuevo. `--merge` es como se ha fusionado hasta hoy (commits «Merge
pull request»). La cuenta «taller» tiene negado `gh pr merge` ([candados](mac/candados.md)).

## Despliegue

Despliega solo el propietario. Hay dos vías (DEC-POS-036, APROBADA; DEC-POS-040, puntos 1 y 2):

| Vía | Para qué | Cómo |
| --- | --- | --- |
| **Botón**, la vía normal | Desplegar la imagen de `main` | *Actions → Desplegar dashboard → Run workflow*, rama `main`, y aprobar el environment `produccion` ([guía](despliegue-boton.md)) |
| **Cloud Shell** | Banderas, variables, secretos, IAM y plan B si el botón falla | [`web/deploy/cloudrun/deploy.sh --desde-activa`](../web/deploy/cloudrun/deploy.sh) |

**Botón** (ORD-POS-162, ORD-POS-163). El workflow `desplegar-dashboard` construye, publica y despliega solo la imagen
con `deploy.sh --desde-activa --solo-imagen` y Workload Identity Federation, sin llaves ni `secrets`: solo cambia la
imagen y `DEPLOY_COMMIT_SHA`. Corre solo desde `main`, con la variable `DESPLIEGUE_BOTON` en `true` y la cuenta
`project-os-despliegue`. Su fuente vive en `web/deploy/github/`; la copia de `.github/workflows/` la puso el
propietario y el preflight P15 exige que sea idéntica a la fuente (ORD-POS-167,
[#373](https://github.com/jlpulido107-bit/PROJECT-OS/pull/373)). Desde ORD-POS-184 la cabecera de la fuente dice
«DEC-POS-036, APROBADA» y falta que el propietario repita la copia: hasta entonces P15 tolera la versión anterior
([guía](despliegue-boton.md#copia-pendiente-ord-pos-184)). Ningún agente lo dispara ni lo aprueba, ni cambia
banderas, variables, secretos, IAM, GCP o `.github/workflows`.

**Cloud Shell.** `deploy.sh --desde-activa` toma las variables de la revisión activa, deja prevalecer lo exportado (p.
ej. una bandera, o `IMAGE` con el digest nuevo en el plan B), compara solo los nombres de variables, pide que escriba
«desplegar» y aplica. `--dry-run` muestra la comparación sin aplicar. Conserva las variables de las rutinas
([rutina de Claude](rutina-claude.md#botones-revisar-y-corregir-en-ordenes-ord-pos-037);
[despliegue privado](despliegue-privado-v1-3.md)). Claude da el script; nunca lo ejecuta
([delegación](delegacion-codex.md#ciclo)). `gcloud` se usa ahí, no en la Mac (DEC-POS-040, punto 3).

### Commit desplegado (ORD-POS-124, DEC-POS-028 punto 2)

Desde ORD-POS-124, `deploy.sh` pasa al contenedor la variable literal (no secreta) `DEPLOY_COMMIT_SHA` con el commit que
se despliega. Lo que cambia para el propietario:

- **De dónde sale.** Si está exportada, se usa esa; si no, `git rev-parse HEAD` del clon desde el que se ejecuta
  `deploy.sh`. Nunca se toma de la revisión activa (traería el commit anterior). Si la imagen (`IMAGE`) se construyó desde
  otro commit, exporta antes `DEPLOY_COMMIT_SHA=<SHA completo de ese commit>`. Sin git y sin la variable, `deploy.sh` se
  detiene sin aplicar nada.
- **Qué se ve.** `--dry-run` imprime `Commit desplegado (DEPLOY_COMMIT_SHA): <sha>`. La primera vez, con
  `--desde-activa`, sale en «Variables nuevas» como `+ DEPLOY_COMMIT_SHA`: es lo esperado y no detiene el despliegue.
  `render.mjs` solo acepta un SHA completo (40 hexadecimales en minúsculas).
- **Para qué sirve.** El servidor la lee en solo lectura ([`web/src/lib/despliegue.ts`](../web/src/lib/despliegue.ts)):
  - en /planificacion (Flujo), «Desplegada» queda hecha cuando el commit de fusión del PR es ancestro del desplegado o
    igual, según la API de comparación de GitHub (con caché y dentro del tope `LLAMADAS_AGENTES`);
  - en Inicio, «Fusionado sin desplegar» lista los PR `[ORD-` de PROJECT-OS fusionados en `main` que no están en el
    commit desplegado.
  Sin la variable, los dos quedan «fuente apagada» con el motivo «el despliegue no informa su commit». Solo se conoce
  el commit del dashboard: en órdenes de SIGSAH y RADAROS, «Desplegada» queda apagada.
- **Al revertir** con `update-traffic` a una revisión anterior, el servidor muestra el commit de esa revisión (o la fuente
  apagada si es anterior a ORD-POS-124): no hay nada más que ajustar.

«Activada» y «Banderas sin encender» siguen apagadas hasta la fase siguiente (columna `BANDERA`, fuera de ORD-POS-124).

### Cuándo se despliega (DEC-POS-017, APROBADA)

**DEC-POS-017 está APROBADA y vigente** (aprobada por el propietario el 2026-10-23; fuente: orden ORD-POS-073, issue #178). Texto de la decisión (paquete
PAQ-2026-10-23-03), tal como lo dio el PM en el [issue #174](https://github.com/jlpulido107-bit/PROJECT-OS/issues/174):

1. El propietario despliega en menos de 24 horas cuando: (a) se fusiona una orden que desbloquea una capacidad (permisos
   del PM, vistas nuevas); o (b) se acumulan 5 o más órdenes fusionadas sin desplegar; o (c) pasan 7 días sin desplegar
   (red de seguridad).
2. Tras cada fusión, el PM prepara la nota de despliegue: qué entra, qué probar y cómo revertir.
3. Desplegar sigue siendo solo del propietario.

Justificación: hay órdenes fusionadas que llevan días sin desplegar, entre ellas capacidades como ORD-POS-063
(REGISTRAR_PR del PM) y /eco (ORD-POS-067); desplegar en lotes chicos y con nota reduce el riesgo y la espera.
Responsable: propietario.

### Nota de despliegue

La redacta el PM tras cada fusión (DEC-POS-017, punto 2) y la deja como comentario en el PR fusionado o en el issue de
la orden; no escribe en la hoja ni despliega. Formato:

```text
Nota de despliegue · AAAA-MM-DD
Revisión activa (antes): project-os-dashboard-NNNNN-xxx (fuente: <issue o PR donde consta>)
Disparador (DEC-POS-017): (a) capacidad <cuál> | (b) N órdenes sin desplegar | (c) 7 días sin desplegar
Órdenes incluidas: ORD-POS-NNN (PR #N, fusionado AAAA-MM-DD), …
Riesgos: por orden, qué cambia para el usuario o el PM; variables o banderas nuevas que debe exportar el propietario
  (solo el nombre, nunca el valor); qué queda inerte hasta que el propietario lo active.
Pruebas de humo tras deploy.sh --desde-activa:
  1. desde web/: npm run smoke:remote -- --url "$SERVICE_URL"  (esperado: /api/health 200, privadas 307 o 401)
  2. con sesión: la página o acción de cada orden incluida, una por una
  3. Cloud Run → Registros: sin tokens, correos ni datos
Cómo revertir a la revisión anterior (sin reconstruir):
  gcloud run revisions list --service "$SERVICE_NAME" --region "$REGION"
  gcloud run services update-traffic "$SERVICE_NAME" --region "$REGION" --to-revisions=<REVISION_ANTERIOR>=100
```

Las pruebas de humo y la reversión son las del [runbook de despliegue](despliegue-privado-v1-3.md) (§6 «Rollback»);
las corre solo el propietario.

Dónde consta la revisión desplegada: la fuente con autoridad es la revisión activa del servicio de Cloud Run, que solo
consulta el propietario (`deploy.sh --desde-activa` parte de ella). En el repositorio queda la que el propietario registra
en el issue o PR del despliegue (p. ej. 00022 en el [issue #134](https://github.com/jlpulido107-bit/PROJECT-OS/issues/134)),
copiada a [estado actual](estado-actual.md) con [`cerrar-orden`](../.claude/skills/cerrar-orden/SKILL.md).

## Qué hace solo el propietario

Fuente: [`AGENTS.md`](../AGENTS.md), DEC-POS-002, DEC-POS-005, DEC-POS-008, DEC-POS-011, DEC-POS-013, DEC-POS-014,
DEC-POS-033, DEC-POS-036 y DEC-POS-040.

- Cancelar y cerrar órdenes; aprobar o enviar órdenes de riesgo ALTO; decidir las decisiones; cambiar `ESTADO` o
  `BLOQUEO` de tareas en la hoja. Desde el dashboard, con su sesión, puede marcar una tarea COMPLETADA (DEC-POS-023,
  APROBADA en DECISIONES, 2026-10-29; ORD-POS-106) solo si encendió `TAREAS_CIERRE_PROPIETARIO`; cancelar y reabrir tareas siguen en la hoja.
- Dar el «sí» literal a cada escritura del PM (vale dado al PM y reenviado al escritor, DEC-POS-008). Con ese «sí»,
  citado con la orden y su fecha, el PM aprueba y envía órdenes BAJO o MEDIO, y marca REVISADA solo con dictamen
  CONFORME de PRIMERO o DELTA y, en MEDIO sensible, también SEGUNDO de otro modelo en el mismo head (DEC-POS-019; gemini-supervisado según DEC-POS-022) (DEC-POS-011, ORD-POS-057).
  Ese «sí» para aprobar y enviar también vale dado en POS · Ideas con el ID de la orden y la fecha, verificado por el
  PM en la fuente; lanzar revisores y corrector ya no lo necesita (DEC-POS-033).
- O dar el «sí PAQ-AAAA-MM-DD-NN» en POS · Ideas (DEC-POS-013, enmienda de DEC-POS-008): autoriza solo las altas de
  ese paquete y, en uno del rol Tiempos, sus ediciones de `HORAS_ESTIMADAS`, `FECHA_PLAN` e `HITO_ID` (DEC-POS-024),
  después de que el PM lo verifica en la fuente; aprobar, enviar, cancelar y cerrar no cambian
  ([`pm-escribir-api`](../.claude/skills/pm-escribir-api/SKILL.md#altas-con-sí-paq-dec-pos-013)).
- Fusionar PRs ([cómo](#fusión-y-main-protegida)), desplegar (disparar el botón y aprobar el environment
  `produccion`, o `deploy.sh`) y cerrar tareas e issues.
- Aplicar la activación del carril ALTO (DEC-POS-014): correr el script que enciende el mecanismo inerte (desplegar,
  encender la bandera en producción, crear o montar secretos). Ningún agente la aplica. Ejemplo: `PM_PUEDE_REGISTRAR_PR`
  (ORD-POS-063), que deja al PM registrar el PR detectado, la enciende solo el propietario con `deploy.sh`, después de
  registrar la decisión que amplía DEC-POS-011 ([`escritura-v1-8.md` §6](escritura-v1-8.md)).
  Lo mismo con `TAREAS_CIERRE_PROPIETARIO` (ORD-POS-106, DEC-POS-023): comandos, comprobación y reversión en
  [`escritura-v1-8.md` §7](escritura-v1-8.md#7-cierre-de-tareas-por-el-propietario-ord-pos-106-dec-pos-023).
- Crear las rutinas, sus tokens y los secretos; cambiar `.github/workflows`, permisos, IAM o configuración de GCP;
  cambiar la protección de `main`.
- En la Mac: instalar los candados de «taller», usar `clasp` y abrir Remote Control (DEC-POS-040, puntos 3 y 4).
- Habilitar cualquier ejecución con horario (`schedule`), tras aprobar una prueba real.

## Reglas por decisión (texto completo)

Hasta ORD-POS-188 este texto vivía en [`AGENTS.md`](../AGENTS.md), que ahora lleva un resumen de cada punto y enlaza
aquí. Se copió sin cambiar una palabra; solo se ajustaron los enlaces a esta carpeta. Si el resumen y este texto
parecen decir algo distinto, manda este texto, y sobre ambos, la decisión en DECISIONES.

- Sin auditor externo (DEC-POS-008, 2026-10-17): el propietario canceló a ChatGPT. No se exige un agente Codex
  separado; «Codex» sobrevive solo en nombres históricos (`ORDENES_CODEX`, [`delegacion-codex.md`](delegacion-codex.md)).
- Google Sheets es la fuente operativa; jamás inventar progreso. Las sesiones de implementación y de revisión no
  escriben en Sheets reales ni usan el conector de Google Sheets.
- Excepción de lectura para SIG (DEC-SIG-003, punto 1): las sesiones de SIG pueden leer con el conector, solo lectura,
  los libros de prueba y SUSULA_ENSAYO, y SUSULA V3 solo para diagnóstico. Nadie escribe en ellos con el conector.
- Escritura del PM (DEC-POS-005): solo la sesión PM (Claude) escribe, únicamente por la API de operaciones del dashboard
  (tareas, decisiones PENDIENTE y órdenes BORRADOR), con la skill `pm-escribir-api` y tras el «sí» explícito del
  propietario; nunca cancela ni cierra nada ni cambia ESTADO o BLOQUEO de tareas. DEC-POS-011 (2026-10-21): con el «sí»
  citado y su fecha puede aprobar y enviar órdenes (nunca de riesgo ALTO) y marcar REVISADA con un dictamen válido del
  head actual; CERRADA y CANCELADA siguen siendo del propietario. Nadie escribe en Sheets con el conector. Un solo escritor.
  DEC-ECO-007 amplía 005 y 011 al libro de RADAROS solo para `idea.alta` con «sí PAQ» verificado: filas nuevas de PRODUCTS (A a P) y SCORING (A a L), nunca filas existentes, fórmulas de SCORING (M en adelante) ni otras pestañas, y apagada sin `ECO_IDEAS_ALTA=true`, que pone solo el propietario.
  DEC-ECO-017 (APROBADA, 2026-11-18; ORD-POS-160) añade a `idea.alta`, con la misma bandera y el mismo «sí PAQ», una fila nueva en AMZ_IDEA_ASIN y otra en AMZ_NICHO ([escritura §9.1](escritura-v1-8.md)).
  REVISADA exige CONFORME según DEC-POS-011: de PRIMERO o DELTA y, en MEDIO sensible, también SEGUNDO de otro modelo en el
  mismo head. MEDIO no sensible (columna SENSIBLE = NO) basta con PRIMERO o DELTA; vacía = sensible (DEC-POS-019). Un
  SEGUNDO gemini-supervisado (DEC-POS-022) mide «otro modelo» con el de los hallazgos (Gemini) y lo firma una sesión de
  Claude de modelo distinto del implementador; un modelo no reconocido nunca cuenta. Esa vía está apagada: solo cuenta con
  `SEGUNDO_GEMINI_SUPERVISADO=on`, que pone únicamente el propietario con `deploy.sh`; ningún agente la enciende.
  REGISTRAR_PR del PM (ORD-POS-063) está apagado: solo con `PM_PUEDE_REGISTRAR_PR=true`, que enciende únicamente el
  propietario con `deploy.sh` tras registrar la decisión que amplía DEC-POS-011, registra el PR que /ordenes detecta.
  Ningún agente enciende esa bandera.
  DEC-POS-023 (APROBADA en DECISIONES, 2026-10-29; ORD-POS-106): el propietario puede marcar una tarea COMPLETADA desde el dashboard
  con su sesión de Google, nunca con el token del PM; CANCELADA y reabrir siguen fuera del dashboard. Está apagado: solo
  con `TAREAS_CIERRE_PROPIETARIO=true` y su correo en `TAREAS_CIERRE_PROPIETARIO_EMAIL`, que pone únicamente el
  propietario con `deploy.sh` ([escritura §7](escritura-v1-8.md)). Ningún agente la enciende ni cierra tareas.
  DEC-POS-013 (enmienda de DEC-POS-008): el «sí PAQ-AAAA-MM-DD-NN» que el propietario da en la sesión POS · Ideas
  autoriza solo las altas de ese paquete, y solo después de que el PM lo verifica en la fuente (`pm-escribir-api`,
  sección «Altas con sí PAQ»); aprobar, enviar, cancelar y cerrar no cambian: un «sí PAQ» nunca vale para ellos.
  DEC-POS-039 (APROBADA en DECISIONES, 2026-11-21; ORD-POS-165), amplía DEC-POS-011: el PM da de alta el modelo real
  (`configured_model` y `last_served_model` de `get_session`) de las sesiones que el dashboard lanzó para una orden, con
  la operación auditada `orden.modelo_sesion`; nunca edita ni borra esos registros. La supervisión usa ese registro y no
  el campo `modelo` del dictamen ni una constante; si falta o no cuadra, sigue «Falta segundo revisor». Está apagado:
  solo con `SUPERVISION_MODELO_SESION=true`, que pone únicamente el propietario con `deploy.sh`
  ([escritura §14](escritura-v1-8.md)). Ningún agente la enciende.
- Rol Tiempos (Claude, skill `planear-tiempo`), **DEC-POS-024 APROBADA** (2026-10-28): lee la hoja
  (solo lectura) y la vista /planificacion y propone; nunca escribe en Sheets ni cambia ESTADO o BLOQUEO. Sus ediciones
  (HORAS_ESTIMADAS, FECHA_PLAN, HITO_ID) y altas de tareas van en un paquete sin ID a POS · Ideas, que le pone el PAQ;
  el PM solo las escribe con el «sí PAQ» verificado del propietario; nunca cierra ni cancela. CAPACIDAD_SEMANAL e
  HITOS los registra el propietario. Sin rutina programada hasta una prueba real aprobada.
  DEC-POS-025 (APROBADA en DECISIONES, 2026-10-29; ORD-POS-112), enmienda de DEC-POS-024: Tiempos lee
  `GET /api/planificacion` con su propio token (solo GET, distinto del del PM y del de finanzas) y el PM da de alta filas
  de TIEMPOS (`tiempo.crear`) solo con el «sí PAQ» verificado; nunca las edita ni las borra. Está apagado: solo con
  `TIEMPOS_AGENTE=true`, que pone únicamente el propietario con `deploy.sh` ([escritura §8](escritura-v1-8.md)).
  Ningún agente la enciende.
- Rol Director de Marketing (Claude, skill `director-marketing`), **DEC-POS-037 APROBADA** (2026-11-19; ORD-POS-164):
  marca, identidad visual, diseño, contenido, posicionamiento y estrategia en redes, en su sesión «POS · Marketing»
  (etiqueta `rol:marketing`), donde el propietario le habla directo. Lo que se vuelva tarea, decisión u orden lo pasa
  sin ID a POS · Ideas, que arma el paquete con «sí PAQ». Nunca: escribe en hojas ni en repositorios de código; publica
  en redes ni en Amazon; gasta dinero ni firma con proveedores; usa marcas, logos o nombres de terceros como propios;
  afirma que una marca está registrada sin verificarlo. Lo que cueste dinero o salga al público lo aprueba el
  propietario. El contenido de alcohol respeta las reglas de TikTok y YouTube y la regulación mexicana, verificadas
  antes de publicar. La información de clientes externos vive en su propio espacio: no entra a este repositorio, no
  se mezcla con otros proyectos, no lleva datos personales y no se comparte fuera. Gemini o Antigravity solo generan
  bocetos, investigación y borradores con prompts del Director: no publican, no escriben en hojas ni repos ni reciben
  datos personales o confidenciales; lo generado es boceto, no arte final.
  - Enmienda: DEC-POS-054 (APROBADA; ORD-POS-191): a Antigravity solo se le pide trabajo por encargo, como tarea de
    TAREAS con responsable «Antigravity», con la lista blanca y los topes de
    [`skill-encargos.md`](antigravity/skill-encargos.md); ya no trabaja con prompts sueltos del Director.
- Revisión sin «sí» por ronda, **DEC-POS-033 APROBADA** (enmienda de DEC-POS-011): lanzar PRIMERO, DELTA, SEGUNDO y
  corrector de una orden BAJO o MEDIO en PR_ABIERTO queda autorizado de forma permanente; el PM no pide «sí», siempre
  sobre el head actual y con máximo 2 rondas de corrección. El «sí» para aprobar y enviar también vale si el
  propietario lo da en POS · Ideas con el ID de la orden y la fecha, y el PM lo verifica en la fuente. No cambia:
  cancelar, cerrar, ALTO, fusionar, desplegar y banderas son solo del propietario.
- Despliegue, **DEC-POS-036 APROBADA**, corregida por **DEC-POS-040** (puntos 1 y 2): la imagen del dashboard se
  despliega con el botón, el workflow `desplegar-dashboard` de GitHub Actions; `deploy.sh` en Cloud Shell queda para
  banderas, secretos, IAM y plan B. El workflow corre solo desde `main`, en el environment `produccion` que aprueba el
  propietario, con WIF y sin llaves, y solo cambia la imagen y `DEPLOY_COMMIT_SHA`. La cuenta es
  `project-os-despliegue` y la variable `DESPLIEGUE_BOTON`. Ningún agente aprueba ni dispara el workflow, cambia
  banderas, variables, secretos, IAM o GCP, ni modifica `.github/workflows` ([guía](despliegue-boton.md);
  [operación](#despliegue)).
- La Mac, **DEC-POS-034** y **DEC-POS-040** (puntos 3 a 5), APROBADAS: Antigravity y Claude Code local corren solo en
  el usuario macOS «taller», con clones de solo lectura, sin `gh` con escritura y sin `clasp`; no escriben en hojas,
  NOTAS ni repositorios. Con **DEC-POS-049** (APROBADA), Antigravity lee el Drive del propietario salvo los libros del
  hospital; solo escribe entregas nuevas. `gcloud` no tiene sesión en la Mac y nunca usa la
  cuenta del propietario; `clasp` solo lo usa el propietario, por sesión. Remote Control, solo a pedido y en una
  carpeta sin credenciales. `main` está protegida desde el 2026-11-21: PR obligatorio y sin force-push en PROJECT-OS,
  SIGSAH y RADAROS; sin force-push ni borrado en NOTAS ([candados](mac/candados.md);
  [operación](#entornos)).
- Lectura de encargos de Marketing, **DEC-POS-038 APROBADA** (ORD-POS-170): el Director de Marketing lee sus encargos
  con `GET /api/marketing/encargos`, solo lectura y con token propio. Está apagada: solo con
  `DIRECTOR_MKT_LECTURA=true`, que pone únicamente el propietario con `deploy.sh`
  ([escritura §15](escritura-v1-8.md)). Ningún agente la enciende ni crea el token. Sin ella, sigue la puerta
  directa de DEC-POS-037.
- Modelo real de las sesiones, **DEC-POS-039 APROBADA**, fusionada el 2026-11-22 (ORD-POS-165,
  [PR #367](https://github.com/jlpulido107-bit/PROJECT-OS/pull/367)): el PM registra el modelo real de las sesiones
  de implementación y de revisión con una operación auditada de solo alta, apagada con una bandera. Hasta que el
  propietario la encienda, no existe.
- **DEC-POS-041 APROBADA** (DECISIONES fila 86, 2026-11-23; resumen del PM, que la leyó el 2026-11-26): Antigravity, en «taller», lee solo una cuenta de Gmail dedicada a cotizaciones.
- **DEC-POS-042 APROBADA** (DECISIONES fila 87, 2026-11-23; resumen del PM, que la leyó el 2026-11-26): Antigravity, en «taller», asume el trabajo de los Gems; amplía la 041.
- **DEC-POS-043 APROBADA** (DECISIONES fila 88, 2026-11-23), enmendada por **DEC-POS-046** (fila 91, 2026-11-25; resumen del PM, que las leyó el 2026-11-26): la persistencia en Cloud SQL, por rebanadas y empezando por AUDITORIA, queda en el congelador, solo con disparador.
- **DEC-POS-044 APROBADA** (DECISIONES fila 89, 2026-11-23; leída por el PM el 2026-11-26): el colector corre solo cada día, con el `schedule` que el propietario puso en `manual-github-evidence.yml` ([PR #384](https://github.com/jlpulido107-bit/PROJECT-OS/pull/384)); la hora y cómo va, en [estado actual](estado-actual.md); cómo apagarlo y qué revisar si falla, en [operación](#horario-del-colector-dec-pos-044-aprobada).
- **DEC-POS-045 APROBADA** (DECISIONES fila 90, 2026-11-24; leída por el PM el 2026-11-26): el preflight (P11 y P12) tolera solo ese `schedule`, y solo si el workflow es idéntico byte a byte a una fuente revisada de `web/deploy/github/`; el horario se cambia primero en la fuente, con su orden, y la copia la hace el propietario ([PR #383](https://github.com/jlpulido107-bit/PROJECT-OS/pull/383), [PR #388](https://github.com/jlpulido107-bit/PROJECT-OS/pull/388)).
- Lectura de encargos de Antigravity, **DEC-POS-052** (ORD-POS-185; APROBADA según el PM el 2026-12-01, vigente solo
  si consta APROBADA en DECISIONES): Antigravity lee sus encargos con `GET /api/antigravity/encargos`, solo lectura y
  con token propio, que vive en el llavero de «taller». Está apagada: solo con `ANTIGRAVITY_LECTURA=true`, que pone
  únicamente el propietario con `deploy.sh` ([escritura §16](escritura-v1-8.md)). Ningún agente la enciende,
  crea el token ni lo guarda. Antigravity sigue sin escribir en hojas, NOTAS ni repositorios.
- Estudio de Producción, **DEC-POS-054** (ORD-POS-191 y 192; rige si consta APROBADA en DECISIONES): POS ·
  Marketing hace la estrategia, el brief y la marca, prepara los encargos sin ID para POS · Ideas y critica el 100 % de
  las entregas; Antigravity produce en «taller» con su skill [`encargos`](antigravity/skill-encargos.md), sin conector
  de hojas ni el Gmail principal del propietario. Alcance: ECO (QUEDANA), DEV, POS y la botillería, que va solo en Canva o
  Drive «Botillería …», nunca en Figma, siempre en su carpeta propia, sin datos personales y sin pasar nada suyo a los
  generadores; SIG, nunca. Figma tiene un solo proyecto, «Marketing > Para revisar» (ORD-POS-204). Todo es borrador hasta que lo aprueba el propietario, con su «qué falta verificar»; nadie
  publica ni gasta fuera de esto.
