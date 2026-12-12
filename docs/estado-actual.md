# Estado actual — PROJECT-OS

Solo lo vigente. Fecha: 2026-12-12. Memoria duradera: [`brief-proyecto.md`](brief-proyecto.md). Operación: [`operacion.md`](operacion.md).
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
- **DEC-SIG-003**: las sesiones de SIG leen los libros de prueba con el conector, solo lectura ([#297](https://github.com/jlpulido107-bit/PROJECT-OS/pull/297)).
- **Hipótesis:** DEC-POS-010, 015, 026, 027, 030 y 032, DEC-SIG-002 y DEC-ECO-008 a 016 viven solo en DECISIONES; no sé su estado hoy.

## En curso

- En producción, último registro: revisión `00071-pfn` con el commit `a3ccabf`, desplegada con el botón la noche del 2026-12-01 y con humo 77/77 ([ejecución 46792431656](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/46792431656)). No hay otra ejecución del botón desde entonces (GitHub Actions, 2026-12-12). **Hipótesis:** sigue activa.
- Fusionado después de `a3ccabf`, sin despliegue registrado: ORD-POS-187 ([#415](https://github.com/jlpulido107-bit/PROJECT-OS/pull/415)) y 190 ([#422](https://github.com/jlpulido107-bit/PROJECT-OS/pull/422)), que tocan el dashboard; 188, 189 y 191 a 200, que son documentos, pruebas, `scripts/pm-alta.sh` y configuración de agentes ([historial](historial.md)).
- Barandales (ORD-POS-189): un hook `PreToolUse` en `.claude/settings.json` bloquea push a `main` o forzado, fusiones, `.github/workflows/`, `deploy.sh`, `gcloud run deploy`, `clasp push`, secretos y escrituras del conector de Sheets ([operación](operacion.md)).
- Banderas: `ANTIGRAVITY_LECTURA` encendida (PM, 2026-12-01); `DIRECTOR_MKT_LECTURA` y `DESPLIEGUE_BOTON` desde el 2026-11-22; `TAREAS_CIERRE_PROPIETARIO` y `TIEMPOS_AGENTE` desde `00045`.
  **Hipótesis:** siguen así, y no sé el estado de `ECO_IDEAS_ALTA`, `SEGUNDO_GEMINI_SUPERVISADO`, `PM_PUEDE_REGISTRAR_PR` ni `SUPERVISION_MODELO_SESION`.
- Colector: sincroniza con WIF y sin clave JSON, a las 00:17 de Mérida, y registra el día anterior completo (ORD-POS-174, 176, 183 y 184; detalle en el [historial](historial.md)).
- Órdenes (ORDENES_CODEX, leída por el PM, y lo dicho por el propietario en POS · Ideas, 2026-12-12): ORD-POS-190 a 199, CERRADA. ORD-POS-200 ([#443](https://github.com/jlpulido107-bit/PROJECT-OS/pull/443)) se fusionó **sin dictamen** (ni PRIMERO ni SEGUNDO, aunque es MEDIO sensible); **hipótesis:** sin CERRADA. PAQ-2026-12-12-05 (dos órdenes de la ronda 2 de simulaciones) en alta por el PM.
- Antigravity: encargos como tareas con responsable «Antigravity» ([convención](encargos-antigravity.md)). Abiertos: BOT-028, ECO-046, ECO-047, BOT-035 y BOT-036 (TAREAS, 2026-12-12). La skill de NOTAS es la de ORD-POS-194 ([NOTAS#31](https://github.com/jlpulido107-bit/NOTAS/pull/31)): le falta lo de 197 y 200 (ID nombrado, tope antes de cada generación, llave con nombre, suma del mes). Ningún encargo de costo variable corre sin la llave en «taller».
- Modelos: `FAMILIA_IMPLEMENTADOR` = `opus` desde ORD-POS-190 ([#422](https://github.com/jlpulido107-bit/PROJECT-OS/pull/422)); en 191 a 199 implementó y corrigió Opus, PRIMERO y DELTA fueron Sonnet y SEGUNDO Fable ([operación](operacion.md#roles-y-modelos)).
- Riesgo conocido: la reserva supone una sola instancia (`maxScale: 1`) ([migración](migracion-supervision.md)).

## Siguiente

- Desplegar ORD-POS-187 y 190 cuando el propietario lo decida (DEC-POS-017).
- Antes de poner la llave de Gemini (POS-077, propietario): fusionar la primera orden de PAQ-2026-12-12-05, el PR en NOTAS que pone al día la skill de encargos, la plantilla de entrega y las skills `eco`, `investigar` y `marketing`, y crear la carpeta Drive «Estudio > Gasto».
- Encender la automation de Antigravity con la frase «corrida diaria de encargos», tras una corrida a mano revisada (DEC-POS-053, propietario).
- Decisiones del propietario: quitar o no la skill `sig` de NOTAS y el clon de SIGSAH de «taller»; la ruta de lectura de Marketing, que filtra BOT y MESALENTA y no ve ECO (carril ALTO); una revisión posterior de ORD-POS-200.
- La copia de `planear-proyecto` en SIGSAH aún nombra un modelo fijo como segundo revisor. **Hipótesis:** la de RADAROS también. Para otra orden.
- **Hipótesis:** siguen abiertos los hallazgos BAJA de 109, 110 y 113 ([#254](https://github.com/jlpulido107-bit/PROJECT-OS/pull/254), [#256](https://github.com/jlpulido107-bit/PROJECT-OS/pull/256), [#262](https://github.com/jlpulido107-bit/PROJECT-OS/pull/262)).

## Cómo se actualiza

Después de fusionar, en un PR aparte, con la skill [`cerrar-orden`](../.claude/skills/cerrar-orden/SKILL.md):
lo vigente aquí y lo que deja de serlo en [`historial.md`](historial.md).
