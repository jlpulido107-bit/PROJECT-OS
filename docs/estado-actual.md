# Estado actual — PROJECT-OS

Solo lo vigente. Fecha: 2026-12-25. Memoria duradera: [`brief-proyecto.md`](brief-proyecto.md). Operación: [`operacion.md`](operacion.md).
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
- **DEC-ECO-007** y **017**: `idea.alta` en RADAROS con «sí PAQ», apagada sin `ECO_IDEAS_ALTA` ([#306](https://github.com/jlpulido107-bit/PROJECT-OS/pull/306), [#354](https://github.com/jlpulido107-bit/PROJECT-OS/pull/354)). **DEC-ECO-018**: la marca de ECO es QUEDANA (DECISIONES, APROBADA el 2026-12-01).
- **DEC-ECO-020** APROBADA (el propietario en POS · Ideas, 2026-12-18): revivir ECO con la muestra pagada al 2027-01-31 y una sola entrada en /eco. **DEC-ECO-021** APROBADA (DECISIONES, fila 117; PM, 2026-12-22): ECO vende solo accesorios de café y té (QUEDANA), con nombres en lugar de códigos y tres números y un semáforo por producto; enmienda el punto (1) de 020 (la muestra sale de la lista de café y té).
- **DEC-SIG-003**: las sesiones de SIG leen los libros de prueba con el conector, solo lectura ([#297](https://github.com/jlpulido107-bit/PROJECT-OS/pull/297)).
- **Hipótesis:** DEC-POS-010, 015, 026, 027, 030 y 032, DEC-SIG-002 y DEC-ECO-008 a 016 viven solo en DECISIONES; no sé su estado hoy.

## En curso

- En producción: revisión `00076-brj` con `710d910` (ORD-POS-226), desplegada con el botón el 2026-12-22 a la primera, con humo remoto correcto ([ejecución 51220232433](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/51220232433)). Las anteriores, en el [historial](historial.md). **Hipótesis:** sigue activa; falta que el propietario confirme «1 1» con la consulta de [despliegue](despliegue-boton.md).
- Desde ORD-POS-226 ([#496](https://github.com/jlpulido107-bit/PROJECT-OS/pull/496)) la plantilla fija el maxScale del servicio en 1, igual al de revisión, y `comparar.mjs` acepta bajarlo de otro valor a 1. Antes, cada despliegue lo dejaba en 20 y el siguiente se detenía (ejecuciones 50899584076 y 51191082071). **Hipótesis:** ya no hace falta `alinear-max-servicio`; se confirma con dos despliegues seguidos (POS-083).
- /eco (ORD-POS-222 a 225): «Ficha de decisión» por idea y, arriba, «La carta» de café y té, que se enciende con `CARTA_IDS` y `NOMBRE_<ID>` en PIPE_PARAMETROS. El propietario la capturó y la ve (POS · Ideas, 2026-12-23).
- Barandales (ORD-POS-189): un hook `PreToolUse` en `.claude/settings.json` bloquea push a `main` o forzado, fusiones, `.github/workflows/`, `deploy.sh`, `gcloud run deploy`, `clasp push`, secretos y escrituras del conector de Sheets ([operación](operacion.md)).
- Banderas: `ANTIGRAVITY_LECTURA` encendida (PM, 2026-12-01); `DIRECTOR_MKT_LECTURA` y `DESPLIEGUE_BOTON` desde el 2026-11-22; `TAREAS_CIERRE_PROPIETARIO` y `TIEMPOS_AGENTE` desde `00045`.
  **Hipótesis:** siguen así, y no sé el estado de `ECO_IDEAS_ALTA`, `SEGUNDO_GEMINI_SUPERVISADO`, `PM_PUEDE_REGISTRAR_PR` ni `SUPERVISION_MODELO_SESION`.
- Colector: sincroniza con WIF y sin clave JSON, a las 00:17 de Mérida, y registra el día anterior completo (ORD-POS-174, 176, 183 y 184; detalle en el [historial](historial.md)).
- Órdenes: ORD-POS-201 a 209 y 211 a 226, fusionadas ([historial](historial.md)). ORD-POS-210 sin PR: su issue [#462](https://github.com/jlpulido107-bit/PROJECT-OS/issues/462) sigue abierto. **Hipótesis:** sin REVISADA ni CERRADA en la hoja, salvo lo que el propietario haya marcado.
- Antigravity: encargos como tareas con responsable «Antigravity» ([convención](encargos-antigravity.md)). La skill de encargos de NOTAS está al día con ORD-POS-217 a 219 (NOTAS [#41](https://github.com/jlpulido107-bit/NOTAS/pull/41) a [#43](https://github.com/jlpulido107-bit/NOTAS/pull/43)). Ningún encargo de costo variable corre sin la llave en «taller».
- Modelos: `FAMILIA_IMPLEMENTADOR` = `opus` desde ORD-POS-190 ([#422](https://github.com/jlpulido107-bit/PROJECT-OS/pull/422)); PRIMERO y DELTA, Sonnet; SEGUNDO, Fable ([operación](operacion.md#roles-y-modelos)).
- Riesgo conocido: la reserva supone una sola instancia (`maxScale: 1`) ([migración](migracion-supervision.md)).

## Siguiente

- Confirmar POS-083: dos despliegues seguidos a la primera y «1 1» después de cada uno (propietario).
- Hallazgos BAJA abiertos: de ORD-POS-226, la excepción de `comparar.mjs` acepta cualquier valor en la activa, falta la prueba de la guarda de `maxRevision`, P2 no distingue el nivel de la anotación y la guía da por hecha la hipótesis de `replace` ([#496](https://github.com/jlpulido107-bit/PROJECT-OS/pull/496)); de ORD-POS-224, probar «Detalles del motor» en Safari y Firefox ([#492](https://github.com/jlpulido107-bit/PROJECT-OS/pull/492)); de ORD-POS-223, tres BAJA de la ficha ([#490](https://github.com/jlpulido107-bit/PROJECT-OS/pull/490)). Para otra orden.
- Encender la automation de Antigravity con la frase «corrida diaria de encargos», tras una corrida a mano revisada (DEC-POS-053, propietario).
- Decisiones del propietario: quitar o no la skill `sig` de NOTAS y el clon de SIGSAH de «taller»; la ruta de lectura de Marketing, que filtra BOT y MESALENTA y no ve ECO (carril ALTO); una revisión posterior de ORD-POS-200.
- La copia de `planear-proyecto` en SIGSAH aún nombra un modelo fijo como segundo revisor. **Hipótesis:** la de RADAROS también. Para otra orden.

## Cómo se actualiza

Después de fusionar, en un PR aparte, con la skill [`cerrar-orden`](../.claude/skills/cerrar-orden/SKILL.md):
lo vigente aquí y lo que deja de serlo en [`historial.md`](historial.md).
