# Estado actual — PROJECT-OS

Solo lo vigente. Fecha: 2026-12-30. Memoria duradera: [`brief-proyecto.md`](brief-proyecto.md). Operación: [`operacion.md`](operacion.md).
Todo dato lleva su fuente; lo no verificado va como **hipótesis**. Historial (fusiones y despliegues): [`historial.md`](historial.md).

## Decisiones vigentes

- **DEC-POS-002** (sustituye a 001) y **003**: Claude planea, implementa, revisa y corrige en sesiones separadas, con revisión por riesgo ([delegación](delegacion-codex.md#política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008)).
- **DEC-POS-005** y **007**: el PM es el único escritor, solo por la API del dashboard ([`AGENTS.md`](../AGENTS.md)).
- **DEC-POS-008**, **009**, **011**, **013**, **014**, **016**, **017**, **018**, **019** y **021** a **025**: sin cambios desde el 2026-11-26; su texto completo vive en [operación](operacion.md#reglas-por-decisión-texto-completo) desde ORD-POS-188 ([#419](https://github.com/jlpulido107-bit/PROJECT-OS/pull/419)).
- **DEC-POS-028**, **029** y **031**: planificación v2, edición del propietario y bandeja de Gemini ([escritura](escritura-v1-8.md)). **Hipótesis:** 028 y 031 APROBADAS.
- **DEC-POS-033** a **046**: APROBADAS (DECISIONES, leída por el PM el 2026-11-26); detalle en [operación](operacion.md#roles-y-modelos) y en el [historial](historial.md).
- **DEC-POS-047** a **053** (DECISIONES, filas 92 a 99, leídas por el PM el 2026-12-04): APROBADAS 047, 049 a 053; **048** RECHAZADA (la sustituye 049).
  - **047**: cola de encargos para Antigravity y `git pull` horario en «taller». **050** la enmienda: skills de Antigravity solo por PR del propietario y encargos como tareas de TAREAS.
  - **049**: Antigravity lee el Drive del propietario salvo los libros del hospital; solo escribe entregas nuevas.
  - **051**: cierre de los pilotos del 27-nov (Antigravity sustituye a los Gems; Calendar y Tasks sin efecto).
  - **052**: Antigravity lee sus encargos por `GET /api/antigravity/encargos`, apagado sin `ANTIGRAVITY_LECTURA` (ORD-POS-185, [#410](https://github.com/jlpulido107-bit/PROJECT-OS/pull/410)).
  - **053**: una automation diaria de Antigravity, que nace en pausa y la enciende el propietario. Desde ORD-POS-197 su frase es «corrida diaria de encargos»: con otra, la skill la trata como corrida manual ([skill](antigravity/skill-encargos.md)).
- **DEC-POS-054** APROBADA (DECISIONES, fila 107; PM, 2026-12-12): Antigravity como Estudio de Producción de diseño y medios: entrega por encargo en Canva, Figma o Drive, solo con skills de una lista blanca, copia nueva siempre, botillería en carpetas propias y gasto variable con tres topes y en modo manual ([skill de encargos](antigravity/skill-encargos.md); ORD-POS-191 a 193).
- **DEC-POS-061** (espacio de proyecto inspirado en Jira; lo aplican ORD-POS-234 y 235, [#505](https://github.com/jlpulido107-bit/PROJECT-OS/pull/505)), **062** (equipo de 7 especialistas y 6 reglas de trabajo) y **063** (enmienda: las tareas del propietario no tienen máximo semanal): APROBADAS, 062 y 063 el 2026-12-29. Fuente: el propietario en POS · Ideas y el PM en DECISIONES, filas 124 y 125.
- **DEC-ECO-007** y **017**: `idea.alta` en RADAROS con «sí PAQ», apagada sin `ECO_IDEAS_ALTA` ([#306](https://github.com/jlpulido107-bit/PROJECT-OS/pull/306), [#354](https://github.com/jlpulido107-bit/PROJECT-OS/pull/354)). **DEC-ECO-018**: la marca de ECO es QUEDANA (DECISIONES, APROBADA el 2026-12-01).
- **DEC-ECO-020** APROBADA (el propietario en POS · Ideas, 2026-12-18): revivir ECO con la muestra pagada al 2027-01-31 y una sola entrada en /eco. **DEC-ECO-021** APROBADA (DECISIONES, fila 117; PM, 2026-12-22): ECO vende solo accesorios de café y té (QUEDANA), con nombres en lugar de códigos y tres números y un semáforo por producto; enmienda el punto (1) de 020 (la muestra sale de la lista de café y té).
- **DEC-SIG-003**: las sesiones de SIG leen los libros de prueba con el conector, solo lectura ([#297](https://github.com/jlpulido107-bit/PROJECT-OS/pull/297)).
- **Hipótesis:** DEC-POS-010, 015, 026, 027, 030 y 032, DEC-SIG-002 y DEC-ECO-008 a 016 viven solo en DECISIONES; no sé su estado hoy.

## En curso

- En producción: revisión `00079-4rq` con `2516248` (ORD-POS-237), desplegada con el botón el 2026-12-29 a la primera, con humo remoto correcto ([ejecución 52572454661](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/52572454661)). Sustituye a `00078-s5b` con `aa5c91d` (2026-12-28); las anteriores, en el [historial](historial.md).
- POS-083 confirmada: `00077`, `00078` y `00079` salieron seguidas al primer intento, y el propietario confirmó «1 1» después de `00078` y de `00079`. El maxScale fijo en 1 de la plantilla (ORD-POS-226 y 227, [#496](https://github.com/jlpulido107-bit/PROJECT-OS/pull/496) y [#499](https://github.com/jlpulido107-bit/PROJECT-OS/pull/499)) funciona; ya no hace falta `alinear-max-servicio`.
- /eco (ORD-POS-222 a 225, 231, 232 y 237): «Ficha de decisión» por idea y «La carta» de café y té, que se enciende con `CARTA_IDS` y `NOMBRE_<ID>` en PIPE_PARAMETROS. Desde 232 ([#509](https://github.com/jlpulido107-bit/PROJECT-OS/pull/509)) hay un solo costo máximo, el `COSTO_MAX_MXN` del dictamen, con aviso si SETTINGS y PIPE_PARAMETROS no coinciden. 231 ([#503](https://github.com/jlpulido107-bit/PROJECT-OS/pull/503)) y 237 ([#513](https://github.com/jlpulido107-bit/PROJECT-OS/pull/513)) prueban /eco con las fotos del libro de casos de RADAROS: con la cotización del día 2, EC-016 pasa a 🔴 «No conviene» y EC-018 llega a EN_VENTA. Un salto de etapa no permitido responde 422.
- «Sistema listo» de ECO (DEC-ECO-023): sus 7 incisos quedan cumplidos con la 237 fusionada (dato de POS · Ideas; **hipótesis** aquí). Aquí solo constan el c), con ORD-POS-232 ([diseño /eco §14.4](diseno-eco-pipeline.md)), y el e), con ORD-ECO-071 ([RADAROS #148](https://github.com/jlpulido107-bit/RADAROS/pull/148)).
- Espacio de proyecto (DEC-POS-061, POS-086): `/proyectos/[id]` tiene las pestañas Resumen y Lista (ORD-POS-234, [#505](https://github.com/jlpulido107-bit/PROJECT-OS/pull/505)) y Tablero (ORD-POS-235, [#510](https://github.com/jlpulido107-bit/PROJECT-OS/pull/510)), todas de solo lectura. La corrección 1 de 235 cambió los enlaces de tarea a `/tareas/<id>/editar`, porque `/tareas/<id>` daba 404.
- Proyecto nuevo **CAR** (Carrera 2027), creado por el propietario el 2026-12-29, con las tareas CAR-001 a CAR-022 y POS-087 (fuente: el PM).
- Barandales (ORD-POS-189): un hook `PreToolUse` en `.claude/settings.json` bloquea push a `main` o forzado, fusiones, `.github/workflows/`, `deploy.sh`, `gcloud run deploy`, `clasp push`, secretos y escrituras del conector de Sheets ([operación](operacion.md)).
- Banderas: `ANTIGRAVITY_LECTURA` encendida (PM, 2026-12-01); `DIRECTOR_MKT_LECTURA` y `DESPLIEGUE_BOTON` desde el 2026-11-22; `TAREAS_CIERRE_PROPIETARIO` y `TIEMPOS_AGENTE` desde `00045`.
  **Hipótesis:** siguen así, y no sé el estado de `ECO_IDEAS_ALTA`, `SEGUNDO_GEMINI_SUPERVISADO`, `PM_PUEDE_REGISTRAR_PR` ni `SUPERVISION_MODELO_SESION`.
- Colector: sincroniza con WIF y sin clave JSON, a las 00:17 de Mérida, y registra el día anterior completo (ORD-POS-174, 176, 183 y 184; detalle en el [historial](historial.md)).
- Órdenes: ORD-POS-201 a 209, 211 a 227, 231, 232, 234, 235 y 237, fusionadas ([historial](historial.md)). ORD-POS-210 sigue sin PR, con su issue [#462](https://github.com/jlpulido107-bit/PROJECT-OS/issues/462) abierto. Siguen abiertos los issues de tres órdenes sustituidas: [#500](https://github.com/jlpulido107-bit/PROJECT-OS/issues/500) (228, por 231), [#501](https://github.com/jlpulido107-bit/PROJECT-OS/issues/501) (229, por 232) y [#511](https://github.com/jlpulido107-bit/PROJECT-OS/issues/511) (236, por 237). **Hipótesis:** sin REVISADA ni CERRADA en la hoja, salvo lo que el propietario haya marcado.
- Antigravity: encargos como tareas con responsable «Antigravity» ([convención](encargos-antigravity.md)). La skill de encargos de NOTAS está al día con ORD-POS-217 a 219 (NOTAS [#41](https://github.com/jlpulido107-bit/NOTAS/pull/41) a [#43](https://github.com/jlpulido107-bit/NOTAS/pull/43)). Ningún encargo de costo variable corre sin la llave en «taller».
- Modelos: `FAMILIA_IMPLEMENTADOR` = `opus` desde ORD-POS-190 ([#422](https://github.com/jlpulido107-bit/PROJECT-OS/pull/422)); PRIMERO y DELTA, Sonnet; SEGUNDO, Fable ([operación](operacion.md#roles-y-modelos)).
- Riesgo conocido: la reserva supone una sola instancia (`maxScale: 1`) ([migración](migracion-supervision.md)).

## Siguiente

- Hallazgos BAJA abiertos, para otra orden:
  - De 227 ([#499](https://github.com/jlpulido107-bit/PROJECT-OS/pull/499)): el comentario de `service.template.yaml` aún da por hecha la causa del maxScale 20, y P2 ya no distingue una clave repetida.
  - De 231 ([#503](https://github.com/jlpulido107-bit/PROJECT-OS/pull/503)): un comentario de la prueba dice que todos los lectores de /eco usan `leerTabla`.
  - De 232 ([#509](https://github.com/jlpulido107-bit/PROJECT-OS/pull/509)): la bandeja dice «calculado en el dashboard» aunque no haya número. SETTINGS se compara con formato. El aviso no sale con `ECO_TABULADOR` apagada. Con `COSTO_MAX_MXN` vacío, el tabulador y la ficha difieren.
  - De 234 ([#505](https://github.com/jlpulido107-bit/PROJECT-OS/pull/505)): «Terminadas» da 0 si faltan fechas. El plegado se prueba solo sobre el texto. CANCELADO tiene el color del fondo de la dona. La tabla salta al hidratar.
  - De 235 ([#510](https://github.com/jlpulido107-bit/PROJECT-OS/pull/510)): `PR_URL` se enlaza sin `urlGithub` (también en Lista). «En revisión» y «En curso» no filtran por proyecto. La tarea sin RESPONSABLE no cuenta como del propietario, y en Inicio sí. Listo oculta las fechas futuras.
  - De 224 ([#492](https://github.com/jlpulido107-bit/PROJECT-OS/pull/492)): probar «Detalles del motor» en Safari y Firefox. De 223 ([#490](https://github.com/jlpulido107-bit/PROJECT-OS/pull/490)): tres BAJA de la ficha.
- Enmendar a 422 los criterios 2 y 5 del issue [#512](https://github.com/jlpulido107-bit/PROJECT-OS/issues/512) (ORD-POS-237; propietario). Pedían 400 y 409. Según el DELTA, el propietario aceptó el 422 el 2026-12-29, y ese DELTA, sobre `b3de26e`, quedó en CAMBIOS solo por el texto del issue.
- Encender la automation de Antigravity con la frase «corrida diaria de encargos», tras una corrida a mano revisada (DEC-POS-053, propietario).
- Decisiones del propietario: quitar o no la skill `sig` de NOTAS y el clon de SIGSAH de «taller»; la ruta de lectura de Marketing, que filtra BOT y MESALENTA y no ve ECO (carril ALTO); una revisión posterior de ORD-POS-200.

## Cómo se actualiza

Después de fusionar, en un PR aparte, con la skill [`cerrar-orden`](../.claude/skills/cerrar-orden/SKILL.md):
lo vigente aquí y lo que deja de serlo en [`historial.md`](historial.md).
