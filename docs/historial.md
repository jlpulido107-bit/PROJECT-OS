# Historial — PROJECT-OS

Lo que ya no es vigente y salió de [estado actual](estado-actual.md): órdenes fusionadas y despliegues anteriores.
Lo más nuevo arriba. Cada dato con su fuente; lo no verificado va como **hipótesis**. Lo anterior al 2026-10-29 vive
en el historial de git de `docs/estado-actual.md` (p. ej. [#252](https://github.com/jlpulido107-bit/PROJECT-OS/pull/252)).

## Órdenes fusionadas

### 2026-12-25 a 2026-12-29 (fechas de fusión, hora de Mérida)

- Despliegue (POS-083): 227 [#499](https://github.com/jlpulido107-bit/PROJECT-OS/pull/499), el 26: la excepción del maxScale vale solo para enteros mayores que 1, la guarda tiene prueba, P2 compara por nivel y la causa queda como hipótesis. PRIMERO y SEGUNDO CONFORME sobre `3374628`. Cierra los cuatro BAJA de 226 y deja dos BAJA nuevos.
- /eco (POS-084 y POS-085):
  - 231 [#503](https://github.com/jlpulido107-bit/PROJECT-OS/pull/503): contrato de /eco con la foto del libro de casos de RADAROS. Sustituye a 228. El PRIMERO pidió CAMBIOS por un MEDIA; tras una ronda de corrección, DELTA CONFORME sobre `d8cddec`.
  - 232 [#509](https://github.com/jlpulido107-bit/PROJECT-OS/pull/509): un solo costo máximo y aviso de parámetros. Sustituye a 229. PRIMERO y SEGUNDO pidieron CAMBIOS; tras una ronda, DELTA y SEGUNDO CONFORME sobre `155b15e`.
  - 237 [#513](https://github.com/jlpulido107-bit/PROJECT-OS/pull/513), el 29: foto del día 2, la cotización cambia el veredicto y EC-018 llega a EN_VENTA. Sustituye a 233 y 236. Tras una ronda, el DELTA sobre `b3de26e` quedó en CAMBIOS solo porque el issue pide 400 y 409 y la app da 422.
- Espacio de proyecto (DEC-POS-061, POS-086):
  - 234 [#505](https://github.com/jlpulido107-bit/PROJECT-OS/pull/505): pestañas Resumen y Lista. Tras una ronda, DELTA y SEGUNDO CONFORME sobre `b3f36d3`.
  - 235 [#510](https://github.com/jlpulido107-bit/PROJECT-OS/pull/510): pestaña Tablero. Dos rondas de corrección: la 1 arregló los enlaces `/tareas/<id>`, que daban 404, y la 2, el desborde de la página. DELTA y SEGUNDO CONFORME sobre `8f06269`.
- Estado del PR [#497](https://github.com/jlpulido107-bit/PROJECT-OS/pull/497), tras 222 a 226, el 25 por la noche.
- Salen de «Siguiente» de ese estado:
  - la confirmación de POS-083, hecha con `00078` y `00079`;
  - los cuatro BAJA de 226, que cierra 227;
  - la copia de `planear-proyecto` con un modelo fijo como segundo revisor. Ya no lo nombra ni en SIGSAH (ORD-SIG-097, [#201](https://github.com/jlpulido107-bit/SIGSAH/pull/201)) ni en RADAROS (ORD-ECO-063, [#132](https://github.com/jlpulido107-bit/RADAROS/pull/132)), fusionadas entre el 2026-11-26 y el 2026-12-03, según el bloque de ese periodo.

### 2026-12-13 a 2026-12-22 (fechas de fusión, hora de Mérida)

- /eco y RADAROS (DEC-ECO-020 y 021):
  - 222 [#488](https://github.com/jlpulido107-bit/PROJECT-OS/pull/488) (POS-080): pestaña «Ficha de decisión» por idea, calculada del libro de RADAROS. El primer dictamen fue INCONCLUSO; DELTA CONFORME sobre `cb63769`.
  - 223 [#490](https://github.com/jlpulido107-bit/PROJECT-OS/pull/490) (POS-081): ficha v2 con cantidad, tope de IVA y riesgo con la cotización. PRIMERO CONFORME, dos rondas de corrección y DELTA CONFORME sobre `481ab16`. Dejó tres BAJA.
  - 224 [#492](https://github.com/jlpulido107-bit/PROJECT-OS/pull/492) (POS-082): «La carta» de café y té. PRIMERO CONFORME sobre `5c52008`, con tres BAJA; dos de ellas las corrige 225.
  - 225 [#494](https://github.com/jlpulido107-bit/PROJECT-OS/pull/494) (POS-082): sin piezas cuando «No conviene» y enlace a la ficha seguro. PRIMERO CONFORME sobre `b65c22c`.
- Despliegue: 226 [#496](https://github.com/jlpulido107-bit/PROJECT-OS/pull/496) (POS-083): la plantilla fija el maxScale del servicio en 1. PRIMERO y SEGUNDO CONFORME sobre `59303fc`, con cuatro BAJA.
- Antigravity, Estudio y Marketing (POS-077 y POS-078): 201 a 209 y 211 a 221 ([#447](https://github.com/jlpulido107-bit/PROJECT-OS/pull/447) a [#486](https://github.com/jlpulido107-bit/PROJECT-OS/pull/486); títulos en el log de `main`). Cubren la skill de encargos, `pm-alta.sh`, el envoltorio `estudio-gemini`, la skill `editar-video`, el candado de «taller» y cinco skills de producción por pieza. Sin estado registrado aquí; **hipótesis:** sus dictámenes constan en cada PR.

### 2026-12-12 (fechas de fusión, hora de Mérida)

- Antigravity y Estudio de Producción (POS-077):
  - 194 [#431](https://github.com/jlpulido107-bit/PROJECT-OS/pull/431): lista blanca con `eco` e `investigar`, y proyecto BOT. Dos rondas de corrección; DELTA y SEGUNDO CONFORME sobre `ee7d55c`.
  - 195 [#434](https://github.com/jlpulido107-bit/PROJECT-OS/pull/434): enmienda de DEC-POS-054 en operación, enlaces y notaciones del tope.
  - 196 [#435](https://github.com/jlpulido107-bit/PROJECT-OS/pull/435): `pm-alta.sh` rechaza encargos fuera de la convención.
  - 197 [#438](https://github.com/jlpulido107-bit/PROJECT-OS/pull/438): corrida manual con ID nombrado, tope antes de cada generación, llave con nombre y suma del mes en las entregas.
  - 198 [#441](https://github.com/jlpulido107-bit/PROJECT-OS/pull/441): caracteres invisibles, un solo `modo:`, botillería con BOT, investigación solo en Drive y topes acotados.
  - 199 [#439](https://github.com/jlpulido107-bit/PROJECT-OS/pull/439): `director-marketing` con BOT y prueba de coherencia.
  - 200 [#443](https://github.com/jlpulido107-bit/PROJECT-OS/pull/443): repeticiones, costo variable marcado en el documento y pruebas más firmes. Fusionada sin dictamen.
- Estado del PR [#430](https://github.com/jlpulido107-bit/PROJECT-OS/pull/430), tras 190 a 193.
- NOTAS [#31](https://github.com/jlpulido107-bit/NOTAS/pull/31), del propietario: la skill de encargos en la versión de 194, y dos ideas.
- Simulaciones de POS · Ideas, solo lectura, con Fable: ronda 1 sobre 196 (las correcciones de 197 a 199) y ronda 2 sobre `de8e95e` (PAQ-2026-12-12-05).
- Estado en la hoja (PM, 2026-12-12): ORD-POS-194 a 199, CERRADA.

### 2026-12-04 a 2026-12-11 (fechas de fusión, hora de Mérida)

- Supervisión: 190 [#422](https://github.com/jlpulido107-bit/PROJECT-OS/pull/422) (`FAMILIA_IMPLEMENTADOR` = `opus`, el 2026-12-04; POS-076) y [#420](https://github.com/jlpulido107-bit/PROJECT-OS/pull/420) (estado tras 188 y 189).
- Estudio de Producción (DEC-POS-054, POS-077), el 2026-12-11 por la noche: 191 [#424](https://github.com/jlpulido107-bit/PROJECT-OS/pull/424) (contrato de encargos: destinos Canva, Figma y Drive, lista blanca, copia nueva, botillería y tres topes de gasto; dos rondas de corrección, CONFORME de DELTA y SEGUNDO sobre `dc23b75`), 192 [#426](https://github.com/jlpulido107-bit/PROJECT-OS/pull/426) (Director de Marketing con el Estudio, QUEDANA y resumen en `AGENTS.md` y operación; dos rondas, CONFORME sobre `26a215b`) y 193 [#428](https://github.com/jlpulido107-bit/PROJECT-OS/pull/428) (`pm-escribir-api` al día; CONFORME de PRIMERO y SEGUNDO sobre `12cc509`).
- Estado en la hoja: ORD-POS-190 CERRADA (ORDENES_CODEX, 2026-12-12); 191 y 192 CERRADA según el propietario en POS · Ideas; POS-075 y POS-076 COMPLETADO (TAREAS, 2026-12-12).
- Sin despliegue en el periodo: el último del botón sigue siendo `00071-pfn` con `a3ccabf` (2026-12-01).

### 2026-11-26 a 2026-12-03 (fechas de fusión, hora de Mérida)

- Documentos y agentes: 175 [#387](https://github.com/jlpulido107-bit/PROJECT-OS/pull/387) (estado e historial al 25-nov), 188 [#419](https://github.com/jlpulido107-bit/PROJECT-OS/pull/419) (`AGENTS.md` en 70 líneas; el texto completo de cada decisión pasa a operación; guía de `CLAUDE_CODE_SUBAGENT_*`) y 189 [#418](https://github.com/jlpulido107-bit/PROJECT-OS/pull/418) (barandales como hook `PreToolUse` y `blockWritesOutsideWorkingDirectories`; dos rondas de corrección, CONFORME de DELTA y SEGUNDO sobre `f0efed2`). Las dos últimas, el 2026-12-03, de POS-075 (PAQ-2026-12-03-01).
- Colector: 174 [#388](https://github.com/jlpulido107-bit/PROJECT-OS/pull/388) y [#389](https://github.com/jlpulido107-bit/PROJECT-OS/pull/389), del propietario (sincronización con WIF), 176 [#391](https://github.com/jlpulido107-bit/PROJECT-OS/pull/391) (binding por repositorio), 183 [#405](https://github.com/jlpulido107-bit/PROJECT-OS/pull/405) y [#406](https://github.com/jlpulido107-bit/PROJECT-OS/pull/406), del propietario (registra el día anterior; horario a las 00:17), y 184 [#409](https://github.com/jlpulido107-bit/PROJECT-OS/pull/409) (sin clave JSON y textos al día).
- NOTAS a Drive: 177 [#393](https://github.com/jlpulido107-bit/PROJECT-OS/pull/393) (permiso `drive.file`) y 178 [#398](https://github.com/jlpulido107-bit/PROJECT-OS/pull/398) (cliente de OAuth propio opcional).
- Antigravity: 179 [#400](https://github.com/jlpulido107-bit/PROJECT-OS/pull/400) y 182 [#403](https://github.com/jlpulido107-bit/PROJECT-OS/pull/403) (skills solo por PR), 180 [#401](https://github.com/jlpulido107-bit/PROJECT-OS/pull/401) (encargos como TAREAS), 181 [#399](https://github.com/jlpulido107-bit/PROJECT-OS/pull/399) (inicio y planificación no cuentan sus tareas como del propietario), 185 [#410](https://github.com/jlpulido107-bit/PROJECT-OS/pull/410) (ruta de lectura de encargos, DEC-POS-052) y 187 [#415](https://github.com/jlpulido107-bit/PROJECT-OS/pull/415) (el token sin pasar por la línea de comandos).
- Dependencias y botón: 186 [#412](https://github.com/jlpulido107-bit/PROJECT-OS/pull/412) (`cross-spawn` 7.1.2) y [#413](https://github.com/jlpulido107-bit/PROJECT-OS/pull/413), del propietario (copia de la fuente del botón, ORD-POS-184).
- Despliegue: `00071-pfn` con `a3ccabf`, por el botón, la noche del 2026-12-01, humo 77/77 ([ejecución 46792431656](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/46792431656)); antes fallaron tres intentos por `maxScale` 5 contra 1 (PM, por POS · Ideas). Sustituye a `00070-587` con `145afcd` (2026-11-22).
- SIGSAH y RADAROS en ese periodo, según ORDENES_CODEX: ORD-SIG-096 ([#199](https://github.com/jlpulido107-bit/SIGSAH/pull/199)), ORD-SIG-097 ([#201](https://github.com/jlpulido107-bit/SIGSAH/pull/201)), ORD-ECO-062 ([#130](https://github.com/jlpulido107-bit/RADAROS/pull/130)) y ORD-ECO-063 ([#132](https://github.com/jlpulido107-bit/RADAROS/pull/132)).
- Estado en la hoja (ORDENES_CODEX, leída por el PM el 2026-12-04): CERRADA de ORD-POS-172 a 189, con ORD-SIG-096 y 097 y ORD-ECO-062 y 063.

### 2026-11-21 a 2026-11-25 (fechas de fusión, hora de Mérida)

- Supervisión: 165 [#367](https://github.com/jlpulido107-bit/PROJECT-OS/pull/367) (modelo real de cada sesión, DEC-POS-039; apagado sin `SUPERVISION_MODELO_SESION`).
- Botón de despliegue: [#369](https://github.com/jlpulido107-bit/PROJECT-OS/pull/369), del propietario (copió el workflow a `.github/workflows`, DEC-POS-036; el 21 por la noche); 167 [#373](https://github.com/jlpulido107-bit/PROJECT-OS/pull/373) (preflight P15:
  el botón es el único workflow manual autorizado, idéntico a su fuente) y 171 [#379](https://github.com/jlpulido107-bit/PROJECT-OS/pull/379) (`--solo-imagen` ignora `satisfiesPzs` y compara bien `maxScale`).
- La Mac y documentos: 166 [#368](https://github.com/jlpulido107-bit/PROJECT-OS/pull/368) (estado e historial tras 118 a 164; el 21 por la noche), 168 [#375](https://github.com/jlpulido107-bit/PROJECT-OS/pull/375) (`AGENTS.md`, operación y guía del botón con
  DEC-POS-033 a 040) y 169 [#374](https://github.com/jlpulido107-bit/PROJECT-OS/pull/374) (candados de la Mac: plantilla y verificación de solo lectura).
- Marketing: 170 [#377](https://github.com/jlpulido107-bit/PROJECT-OS/pull/377) (el Director de Marketing lee sus encargos, DEC-POS-038; apagado sin `DIRECTOR_MKT_LECTURA`).
- Colector: 172 [#381](https://github.com/jlpulido107-bit/PROJECT-OS/pull/381) (texto del horario diario), 173 [#383](https://github.com/jlpulido107-bit/PROJECT-OS/pull/383) (preflight P11 y P12: toleran ese horario solo si el workflow es
  idéntico a su fuente) y [#384](https://github.com/jlpulido107-bit/PROJECT-OS/pull/384), del propietario (el horario en `.github/workflows`, DEC-POS-044 y 045).
- SIGSAH, ORD-SIG-091 a 095, fusionadas (verificado en GitHub): 091 [#189](https://github.com/jlpulido107-bit/SIGSAH/pull/189) y 095 [#197](https://github.com/jlpulido107-bit/SIGSAH/pull/197) (SIGSAH simple), y 092 [#192](https://github.com/jlpulido107-bit/SIGSAH/pull/192), 093 [#193](https://github.com/jlpulido107-bit/SIGSAH/pull/193) y
  094 [#195](https://github.com/jlpulido107-bit/SIGSAH/pull/195) (app de almacén v2: especificaciones y guías).
- RADAROS, ORD-ECO-056 a 061: 056 [#118](https://github.com/jlpulido107-bit/RADAROS/pull/118) (del 2026-11-20), 057 [#120](https://github.com/jlpulido107-bit/RADAROS/pull/120), 058 [#124](https://github.com/jlpulido107-bit/RADAROS/pull/124), 059 [#123](https://github.com/jlpulido107-bit/RADAROS/pull/123), 060 [#126](https://github.com/jlpulido107-bit/RADAROS/pull/126) y 061 [#128](https://github.com/jlpulido107-bit/RADAROS/pull/128), fusionadas según el
  segundo revisor de ORD-POS-175 ([dictamen](https://github.com/jlpulido107-bit/PROJECT-OS/pull/387#issuecomment-7177300842)); desde aquí no hubo acceso a RADAROS.
- Estado en la hoja (ORDENES_CODEX, leída por el PM el 2026-11-26): CERRADA 165 a 172, ORD-SIG-091 a 095 y ORD-ECO-056 a 061; 173 sigue ENVIADA
  ([estado actual](estado-actual.md)).

### 2026-11-17 a 2026-11-21

- Despliegue: 162 [#363](https://github.com/jlpulido107-bit/PROJECT-OS/pull/363) (modo «solo imagen» y scripts de CI) y 163 [#364](https://github.com/jlpulido107-bit/PROJECT-OS/pull/364) (workflow del botón, guía y
  `wif-despliegue.sh`; apagado). Fusionadas el 21-nov según el PM (hoja, 2026-11-22).
- Roles y revisión: 158 [#356](https://github.com/jlpulido107-bit/PROJECT-OS/pull/356) (familia del implementador en un solo lugar), 161 [#358](https://github.com/jlpulido107-bit/PROJECT-OS/pull/358) (regla del SEGUNDO,
  DEC-POS-035) y 164 [#360](https://github.com/jlpulido107-bit/PROJECT-OS/pull/360) (Director de Marketing, DEC-POS-037).
- /eco: 159 [#353](https://github.com/jlpulido107-bit/PROJECT-OS/pull/353) (/eco/semana, solo lectura) y 160 [#354](https://github.com/jlpulido107-bit/PROJECT-OS/pull/354) (alta rápida con enlace de Amazon, DEC-ECO-017).

### 2026-11-04 a 2026-11-11

- Bandeja de Gemini (DEC-POS-031): 155 [#346](https://github.com/jlpulido107-bit/PROJECT-OS/pull/346) (inerte sin `ECO_BANDEJA_GEMINI`), 156 [#348](https://github.com/jlpulido107-bit/PROJECT-OS/pull/348) y 157 [#350](https://github.com/jlpulido107-bit/PROJECT-OS/pull/350).
- AUDITORIA: 143 [#325](https://github.com/jlpulido107-bit/PROJECT-OS/pull/325) (aviso al 80 % y 503 en el tope), 153 [#344](https://github.com/jlpulido107-bit/PROJECT-OS/pull/344) (rotación por periodo) y 154 [#343](https://github.com/jlpulido107-bit/PROJECT-OS/pull/343) (endurecimiento).
- /eco: 145 [#326](https://github.com/jlpulido107-bit/PROJECT-OS/pull/326) (tabulador con costo aterrizado), 146 [#328](https://github.com/jlpulido107-bit/PROJECT-OS/pull/328) (alta rápida de proveedores y cotizaciones),
  147 [#330](https://github.com/jlpulido107-bit/PROJECT-OS/pull/330) (precio por pieza o set, DDP), 148 [#332](https://github.com/jlpulido107-bit/PROJECT-OS/pull/332) (Trends K4), 149 [#334](https://github.com/jlpulido107-bit/PROJECT-OS/pull/334) (bandeja de cotizaciones),
  150 [#336](https://github.com/jlpulido107-bit/PROJECT-OS/pull/336), 151 [#338](https://github.com/jlpulido107-bit/PROJECT-OS/pull/338) y 152 [#340](https://github.com/jlpulido107-bit/PROJECT-OS/pull/340) (compras por producto y tablas cortas).
- CI: 144 [#324](https://github.com/jlpulido107-bit/PROJECT-OS/pull/324) (SIGSAH sale de `REPOS_SIN_CI`).

### 2026-10-31 a 2026-11-03

- Planificación v2: 118 [#274](https://github.com/jlpulido107-bit/PROJECT-OS/pull/274) (diseño), 120 [#278](https://github.com/jlpulido107-bit/PROJECT-OS/pull/278), 121 [#279](https://github.com/jlpulido107-bit/PROJECT-OS/pull/279), 122 [#280](https://github.com/jlpulido107-bit/PROJECT-OS/pull/280), 123 [#286](https://github.com/jlpulido107-bit/PROJECT-OS/pull/286),
  124 [#296](https://github.com/jlpulido107-bit/PROJECT-OS/pull/296) (commit desplegado) y 125 [#295](https://github.com/jlpulido107-bit/PROJECT-OS/pull/295) (columna BANDERA).
- Planificación editable (DEC-POS-029): 136 [#312](https://github.com/jlpulido107-bit/PROJECT-OS/pull/312), 137 [#311](https://github.com/jlpulido107-bit/PROJECT-OS/pull/311), 138 [#310](https://github.com/jlpulido107-bit/PROJECT-OS/pull/310) (contrato), 139 [#314](https://github.com/jlpulido107-bit/PROJECT-OS/pull/314),
  140 [#320](https://github.com/jlpulido107-bit/PROJECT-OS/pull/320), 141 [#319](https://github.com/jlpulido107-bit/PROJECT-OS/pull/319) y 142 [#318](https://github.com/jlpulido107-bit/PROJECT-OS/pull/318) (calendario ICS).
- Dashboard v3: 126 [#287](https://github.com/jlpulido107-bit/PROJECT-OS/pull/287) (menú), 127 [#294](https://github.com/jlpulido107-bit/PROJECT-OS/pull/294), 129 [#290](https://github.com/jlpulido107-bit/PROJECT-OS/pull/290) («Completar» en /tareas), 130 [#301](https://github.com/jlpulido107-bit/PROJECT-OS/pull/301) y 135 [#304](https://github.com/jlpulido107-bit/PROJECT-OS/pull/304).
- Finanzas: 128 [#300](https://github.com/jlpulido107-bit/PROJECT-OS/pull/300) (vacío ≠ 0) y 133 [#292](https://github.com/jlpulido107-bit/PROJECT-OS/pull/292) (cargo extra de Claude en MXN).
- Alta de ideas en RADAROS (DEC-ECO-007): 131 [#302](https://github.com/jlpulido107-bit/PROJECT-OS/pull/302) (inerte sin `ECO_IDEAS_ALTA`) y 132 [#306](https://github.com/jlpulido107-bit/PROJECT-OS/pull/306).
- Documentos: 119 [#273](https://github.com/jlpulido107-bit/PROJECT-OS/pull/273) (estado corto e historial aparte) y 134 [#297](https://github.com/jlpulido107-bit/PROJECT-OS/pull/297) (excepción de lectura de SIG, DEC-SIG-003).
- **Hipótesis:** el estado en la hoja de 118 a 164 (REVISADA o CERRADA) no se verificó aquí.

### 2026-10-30

- 115 [#270](https://github.com/jlpulido107-bit/PROJECT-OS/pull/270) (/eco: comisión de Amazon en porcentaje y fecha de tarifas legible;
  PRIMERO con CAMBIOS, DELTA CONFORME; según el PM se cerró sin pasar por REVISADA).
- 116 [#268](https://github.com/jlpulido107-bit/PROJECT-OS/pull/268) (estado actual tras 109 a 114) y 117
  [#269](https://github.com/jlpulido107-bit/PROJECT-OS/pull/269) (AGENTS.md: paquete sin ID de Tiempos y DEC-POS-023 a 025 APROBADA).

### 2026-10-29 (104 a 108 en el estado anterior)

- /eco pipeline: 109 [#254](https://github.com/jlpulido107-bit/PROJECT-OS/pull/254) (hallazgos de 104) y 110 [#256](https://github.com/jlpulido107-bit/PROJECT-OS/pull/256) (formularios de alta y edición).
- Tiempos: 111 [#259](https://github.com/jlpulido107-bit/PROJECT-OS/pull/259) (`planear-tiempo` v1.1) y 112 [#260](https://github.com/jlpulido107-bit/PROJECT-OS/pull/260) (lectura de /api/planificacion, inerte sin `TIEMPOS_AGENTE`).
- /eco y lector: 113 [#262](https://github.com/jlpulido107-bit/PROJECT-OS/pull/262) (nombres, títulos y unidades) y 114 [#264](https://github.com/jlpulido107-bit/PROJECT-OS/pull/264) (Sheets hasta la columna AZ).
- Según el PM (hoja, 2026-10-29), 109 a 114 están CERRADA, igual que ORD-ECO-014 a 017 (RADAROS [#34](https://github.com/jlpulido107-bit/RADAROS/issues/34),
  [#36](https://github.com/jlpulido107-bit/RADAROS/issues/36), [#39](https://github.com/jlpulido107-bit/RADAROS/issues/39), [#40](https://github.com/jlpulido107-bit/RADAROS/issues/40)).
- Hallazgo resuelto por 117: [`AGENTS.md`](../AGENTS.md) había perdido en la fusión de [#260](https://github.com/jlpulido107-bit/PROJECT-OS/pull/260) la redacción de 111 ([#259](https://github.com/jlpulido107-bit/PROJECT-OS/pull/259)).

## Despliegues anteriores

- 2026-12-22 a 2026-12-28, con el botón y todas al primer intento, con humo remoto correcto:
  - `00076-brj` (`710d910`, ORD-POS-226; [ejecución 51220232433](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/51220232433), el 22 por la noche);
  - `00077-rhj` (`93b7ae7`, 227; [ejecución 51981480481](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/51981480481), 2026-12-26);
  - `00078-s5b` (`aa5c91d`, 231 y 234; [ejecución 52388457436](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/52388457436), 2026-12-28). Después de esta, el propietario confirmó «1 1».
- 2026-12-20 a 2026-12-22, con el botón:
  - `00073-4st` (`cc66c90`, ORD-POS-222; ejecución 50713348092, tras dos fallos);
  - `00074-m57` (`f635157`, 223; ejecución 50904844905);
  - `00075-p29` (`ebc562c`, 224 y 225; ejecución 51202512656).
  
  Cada una salió después de que el intento anterior se detuviera por el maxScale de servicio (20 frente a 1) y de que el propietario corriera `alinear-max-servicio` (ejecuciones 50899584076 y 51191082071). Lo corrige ORD-POS-226.
- `00071-pfn` (`a3ccabf`), del 2026-12-01, con humo 77/77 ([ejecución 46792431656](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/46792431656)). ORD-POS-187 y 190 se desplegaron después, ya dentro de `00073`.
- 2026-11-22, antes de `00070-587` ([estado actual](estado-actual.md)): `00068-kh9` llevó la imagen de `d0abf15` (ORD-POS-170), a mano en Cloud Shell, después de que
  la ejecución 45065790263 del botón se detuviera por `maxScale` y `satisfiesPzs`; luego `00069-5rs` encendió `DIRECTOR_MKT_LECTURA`
  ([issue #378](https://github.com/jlpulido107-bit/PROJECT-OS/issues/378)). Lo corrigió ORD-POS-171 ([#379](https://github.com/jlpulido107-bit/PROJECT-OS/pull/379)).
- Primera ejecución del botón, [44971316184](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/44971316184) (commit `dc0ad18`, 4 intentos): terminó en fallo. La guía atribuye el primer intento a un 403 de
  `iam.serviceAccounts.getAccessToken` por propagación de IAM ([errores conocidos](despliegue-boton.md#errores-conocidos)).
- **Hipótesis:** las revisiones `00047` a `00067` son despliegues sin registro en el repositorio.
- `00046-ppl` (2026-10-30) con ORD-POS-115 (`f7c8a7c`), con vuelta atrás a `00045`; el PM no vio el smoke
  ([registro en #270](https://github.com/jlpulido107-bit/PROJECT-OS/pull/270#issuecomment-6532847729)). Fue la revisión en producción del estado del 2026-10-31 y el último registro del estado del 2026-11-22.
- `00045` (2026-10-29, según el propietario vía POS · Ideas): 105, 106, 112, 113 y 114; encendió `TAREAS_CIERRE_PROPIETARIO`
  y `TIEMPOS_AGENTE` (tarea POS-037) ([registro en #270](https://github.com/jlpulido107-bit/PROJECT-OS/pull/270#issuecomment-6532847729)).
- Registros de despliegue del PM (2026-10-29), smoke 52/52 en las cuatro revisiones:
  - `00041-r59` (commit `ef87895`, 109): variables nuevas `RADAROS_SHEET_ID`, `ECO_PIPELINE_WRITE_MODE`, `ECO_PIPELINE_WRITE_SERVICE_ACCOUNT`
    y `ECO_PIPELINE_WRITER_EMAIL`; /eco/pipeline activo ([registro del #254](https://github.com/jlpulido107-bit/PROJECT-OS/pull/254#issuecomment-6459739774)).
  - `00042-jt6` (`7e64bac`, 110, formularios; nota en [#256](https://github.com/jlpulido107-bit/PROJECT-OS/pull/256)); `00043-7px` (`3a0646c`, 111 y 112, sin variables; nota en [#260](https://github.com/jlpulido107-bit/PROJECT-OS/pull/260)).
  - `00044-ncz` (`4d5de3f`, 113 y 114, sin variables; nota en [#264](https://github.com/jlpulido107-bit/PROJECT-OS/pull/264)).

## Hitos y fechas pasadas

- Pruebas de `web/`: entre el [#384](https://github.com/jlpulido107-bit/PROJECT-OS/pull/384) (2026-11-25) y el [#388](https://github.com/jlpulido107-bit/PROJECT-OS/pull/388) (2026-11-26), `npm test` falló en `main` en 8 pruebas de `operacion-v1-6.test.ts`, que suponían el colector
  sin `schedule`; la CI no lo mostró porque `web-validation` solo corre con cambios en `web/`. Lo reprodujeron los dos revisores de ORD-POS-175
  ([PRIMERO](https://github.com/jlpulido107-bit/PROJECT-OS/pull/387#issuecomment-7177293593), [SEGUNDO](https://github.com/jlpulido107-bit/PROJECT-OS/pull/387#issuecomment-7177300842)) y lo corrigió ORD-POS-174: en `1c9814a` pasan.
- Pendientes del estado del 2026-11-22 que dejaron de serlo:
  - La incoherencia de nombres de DEC-POS-036 («project-os-deploy», «POS_DESPLIEGUE_ACTIVO»): DEC-POS-040, punto 1, dejó `project-os-despliegue` y
    `DESPLIEGUE_BOTON` ([guía](despliegue-boton.md)), y ORD-POS-168 corrigió los documentos que decían DEC-POS-036 PENDIENTE ([#375](https://github.com/jlpulido107-bit/PROJECT-OS/pull/375)).
  - «`actionlint` no corrió en #364»: el workflow corrió completo y con éxito el 2026-11-22
    ([ejecución 45071096152](https://github.com/jlpulido107-bit/PROJECT-OS/actions/runs/45071096152)). **Hipótesis:** `actionlint` sigue sin correr.
  - Decía que DEC-POS-033, 034 y 038 vivían «solo en DECISIONES»: desde ORD-POS-168 y 170 su contenido consta en [`AGENTS.md`](../AGENTS.md)
    ([#375](https://github.com/jlpulido107-bit/PROJECT-OS/pull/375), [#377](https://github.com/jlpulido107-bit/PROJECT-OS/pull/377)).
- Órdenes abiertas del estado del 2026-11-22 (PM, hoja): ORD-POS-165 y 166 se fusionaron ([#367](https://github.com/jlpulido107-bit/PROJECT-OS/pull/367), [#368](https://github.com/jlpulido107-bit/PROJECT-OS/pull/368)). ORD-ECO-057: fusionada (RADAROS
  [#120](https://github.com/jlpulido107-bit/RADAROS/pull/120), según el [dictamen](https://github.com/jlpulido107-bit/PROJECT-OS/pull/387#issuecomment-7177300842) del segundo revisor de ORD-POS-175) y CERRADA (PM, hoja, 2026-11-26).
- Fechas del estado del 2026-10-31 que ya pasaron, **sin resultado verificado aquí**: prueba real del agente de finanzas
  (2026-11-01, [`diseno-finanzas-v3.md`](diseno-finanzas-v3.md)); cierre de la prueba Gemini (2026-11-02, DEC-POS-020) y SEGUNDO
  gemini-supervisado desde el 2026-11-03 ([§8](prueba-gemini.md)); primera corrida de Tiempos en modo LUNES (2026-11-02);
  renovar `PROJECT_OS_GH_READ_TOKEN` antes del 2026-11-07 (propietario).
- Decisiones que el estado del 2026-10-31 daba por PENDIENTE (PM, 2026-10-30): DEC-POS-026 y 027 y DEC-SIG-002; ORD-POS-068
  en BORRADOR por cancelar. **Hipótesis:** sin dato nuevo. ORD-ECO-018 y 019 ya no están entre las abiertas (PM, hoja, 2026-11-22).
- Pipeline real al 2026-10-29 (PM, hoja): PRD-0003 (EC-006) en COTIZANDO con 3 cotizaciones SOLICITADA.
- Hitos POS-H1, POS-H2, SIG-H1 y SIG-H2: COMPLETADO (PM, orden ORD-POS-119, 2026-10-30).
- Último dato del PM (2026-10-28): SIG-H1 COMPLETADO; POS-H1 y SIG-H2 vencían el 2026-10-31; POS-H2 el 2026-11-14.
  Según el PM (orden ORD-POS-119, 2026-10-30), los cuatro quedaron COMPLETADO.
- ORD-POS-116 ([issue #266](https://github.com/jlpulido107-bit/PROJECT-OS/issues/266)) fue la última orden abierta del estado del 2026-10-29.
