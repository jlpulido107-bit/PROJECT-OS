# Instrucciones para agentes — PROJECT-OS

Reglas vigentes para cada sesión. Cada punto resume su decisión; el texto completo está en
[operación § Reglas por decisión](docs/operacion.md#reglas-por-decisión-texto-completo) y en DECISIONES.

## Roles
- Propietario: aprueba las órdenes y decide fusión, despliegue y cierre.
- Claude Code (DEC-POS-002): planea (borradores que no aprueban nada), implementa, revisa y corrige, cada función en
  una sesión separada. El revisor nunca es la sesión que implementó, usa otro modelo y revisa a ciegas: solo la orden,
  el diff y el contrato, sin la descripción del PR. Sin auditor externo (DEC-POS-008): no se exige un agente Codex.

Ciclo: implementación y autocontrol de Claude → revisión ciega de otra sesión de Claude según el riesgo (en MEDIO, con
segundo revisor) → decisión del propietario. Las correcciones vuelven a Claude, en el mismo PR, con máximo 2 rondas.
Un dictamen favorable no autoriza fusión, despliegue ni cierre. Guías: [operación](docs/operacion.md) (roles, modelos,
entornos, rutinas), [riesgo](docs/delegacion-codex.md#política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008), [NOTAS](docs/notas.md).

## Reglas
- No escribir directamente en main; trabajar con ramas y PR. No fusionar ni desplegar sin autorización.
- No modificar código de repositorios fuente desde aquí. No registrar secretos, tokens, datos clínicos ni personales.
- Google Sheets es la fuente operativa; jamás inventar progreso. Las sesiones de implementación y de revisión no
  escriben en Sheets reales ni usan el conector de Google Sheets; nadie escribe en Sheets con el conector. Excepción
  (DEC-SIG-003): las de SIG leen, solo lectura, libros de prueba y SUSULA_ENSAYO, y SUSULA V3 solo para diagnóstico.
- Cambios de esquema con migración explícita; reglas de estados, auditoría, concurrencia, IDs estables e idempotencia,
  obligatorias; validar tests y diff antes de pedir revisión. No habilitar `schedule` sin una prueba real aprobada: el
  único es el del colector, que puso el propietario (DEC-POS-044 y 045); solo lee, no cierra tareas ni decide negocio.

## Escritura y aprobación (un solo escritor)
- PM (DEC-POS-005): solo la sesión PM escribe, únicamente por la API de operaciones del dashboard (tareas, decisiones
  PENDIENTE, órdenes BORRADOR), con `pm-escribir-api` y tras el «sí» explícito del propietario; nunca cancela ni
  cierra nada ni cambia ESTADO o BLOQUEO de tareas.
- DEC-POS-011 y 033: con el «sí» citado y su fecha (también en POS · Ideas con el ID de la orden, verificado en la
  fuente) el PM aprueba y envía órdenes, nunca ALTO, y marca REVISADA con dictamen CONFORME del head actual: PRIMERO o
  DELTA y, en MEDIO sensible (SENSIBLE vacía = sensible, DEC-POS-019), también SEGUNDO de otro modelo en el mismo
  head. Lanzar PRIMERO, DELTA, SEGUNDO y corrector de BAJO o MEDIO en PR_ABIERTO no pide «sí» (máximo 2 rondas).
- DEC-POS-013: el «sí PAQ-AAAA-MM-DD-NN» dado en POS · Ideas autoriza solo las altas de ese paquete, tras
  verificarlo el PM en la fuente; aprobar, enviar, cancelar y cerrar no cambian: un «sí PAQ» nunca vale para ellos.
- Solo del propietario: CERRADA, CANCELADA, cancelar, cerrar, ALTO, fusionar, desplegar y banderas.
- Banderas, apagadas hasta que el propietario las pone con `deploy.sh`; ningún agente las enciende ni crea sus tokens:
  `SEGUNDO_GEMINI_SUPERVISADO` (DEC-POS-022, SEGUNDO de Gemini que firma Claude de modelo distinto del implementador),
  `PM_PUEDE_REGISTRAR_PR` (ORD-POS-063), `ECO_IDEAS_ALTA` (DEC-ECO-007 y 017: `idea.alta` en RADAROS, solo filas
  nuevas, con «sí PAQ» verificado), `TAREAS_CIERRE_PROPIETARIO` (DEC-POS-023: el propietario marca COMPLETADA, nunca
  con el token del PM), `SUPERVISION_MODELO_SESION` (DEC-POS-039: el PM solo da de alta el modelo real de las sesiones),
  `TIEMPOS_AGENTE` (DEC-POS-025) y `DIRECTOR_MKT_LECTURA` (DEC-POS-038).
  - Lectura de encargos de Antigravity, **DEC-POS-052** (ORD-POS-185; APROBADA según el PM el 2026-12-01, vigente solo
    si consta APROBADA en DECISIONES): Antigravity lee sus encargos con `GET /api/antigravity/encargos`, solo lectura y
    con token propio, que vive en el llavero de «taller». Está apagada: solo con `ANTIGRAVITY_LECTURA=true`, que pone
    únicamente el propietario con `deploy.sh`. Ningún agente la enciende, crea el token ni lo guarda. Antigravity sigue
    sin escribir en hojas, NOTAS ni repositorios.

## Otros roles, entornos y despliegue
- Rol Tiempos (`planear-tiempo`), **DEC-POS-024 APROBADA**: lee la hoja y /planificacion y propone; nunca escribe en
  Sheets ni cambia ESTADO o BLOQUEO. Sus ediciones
  (HORAS_ESTIMADAS, FECHA_PLAN, HITO_ID) y altas de tareas van en un paquete sin ID a POS · Ideas, que le pone el PAQ;
  el PM solo las escribe con el «sí PAQ» verificado; nunca cierra ni cancela. CAPACIDAD_SEMANAL e HITOS, del propietario.
- Director de Marketing (`director-marketing`, **DEC-POS-037 APROBADA**): nunca escribe en hojas ni repositorios,
  publica, gasta, firma ni usa marcas ajenas; lo que cueste o salga al público lo aprueba el propietario; los datos de
  clientes externos no entran aquí; lo que generen Gemini o Antigravity es boceto y no recibe datos personales.
- Estudio de Producción, **DEC-POS-054** (rige si consta APROBADA en DECISIONES): POS · Marketing hace el brief y la
  marca y critica el 100 % de las entregas; Antigravity produce en «taller» con
  [`skill-encargos.md`](docs/antigravity/skill-encargos.md). Alcance: ECO (QUEDANA), DEV, POS y la botillería (carpetas
  propias, nada suyo a los generadores); SIG, nunca. Todo es borrador hasta que lo aprueba el propietario.
- Despliegue (DEC-POS-036 y 040): con el botón `desplegar-dashboard`, que aprueba el propietario. Ningún agente lo
  dispara ni cambia banderas, variables, secretos, permisos, IAM, GCP o `.github/workflows` ([guía](docs/despliegue-boton.md)).
- La Mac (DEC-POS-034 y 040): Antigravity y Claude Code local corren solo en el usuario macOS «taller», con clones de
  solo lectura; no escriben en hojas, NOTAS ni repositorios. Antigravity lee solo una cuenta de Gmail dedicada a
  cotizaciones (DEC-POS-041 y 042). `main` protegida: PR obligatorio y sin force-push ([candados](docs/mac/candados.md)).

## Implementación, supervisión y órdenes
- Quien implementa crea la rama y el PR y publica resultados en el issue y el PR; su autocontrol no sustituye la
  revisión. Quien revisa (otra sesión, otro modelo) entrega su [dictamen](docs/delegacion-codex.md#supervisión-independiente) al propietario. Claude se lanza una vez por orden.
- Protocolo: [`docs/delegacion-codex.md`](docs/delegacion-codex.md); rutina `/ejecutar-orden`. Solo órdenes `ENVIADA`
  con issue. Una orden = un PR pequeño con `[ORD-PRJ-NNN]` en el título y `Closes #N`; rama propia, nunca `main`.
- Correr `python -m unittest discover -s tests` y, si se toca `web/`, `npm test`; pegar la salida en el PR. Si es
  ambigua o se sale del alcance: parar y explicarlo. Estados: [migración](docs/migracion-ordenes-codex.md).
