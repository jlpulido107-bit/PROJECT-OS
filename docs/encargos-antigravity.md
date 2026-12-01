# Encargos de Antigravity como tareas (ORD-POS-180)

Un **encargo de Antigravity** es una fila de `TAREAS` con `RESPONSABLE` «Antigravity». Su ID es el `TAREA_ID` y su
estado es el `ESTADO` de la tarea: no hay otro ID ni otra cola. Fuente: orden ORD-POS-180
([issue #396](https://github.com/jlpulido107-bit/PROJECT-OS/issues/396)), aprobada por el propietario.

No cambia ningún permiso. El alta es el `tarea.crear` de siempre
([escritura §6](escritura-v1-8.md#6-acceso-del-agente-pm-ord-pos-027-dec-pos-005-dec-pos-011)), con el mismo «sí» del
propietario, y Antigravity sigue sin escribir en hojas, NOTAS ni repositorios ([`AGENTS.md`](../AGENTS.md)). Que lea
su lista por una ruta propia es aparte, de ORD-POS-185
([escritura §16](escritura-v1-8.md#16-lectura-de-encargos-por-antigravity-ord-pos-185-dec-pos-052)): solo lectura y
apagada por defecto.

## La convención

| Campo del alta | Regla | Para qué |
| --- | --- | --- |
| `responsable` | Exactamente `Antigravity`. Ningún otro valor de `responsable` nombra a Antigravity | Es lo único que distingue un encargo de una tarea del propietario |
| `proyectoId` | El código del proyecto, en mayúsculas; cualquiera menos `SIG` | SIGSAH trata datos clínicos y nutricionales: su trabajo nunca va a Antigravity |
| `horasEstimadas` y `fechaPlan` | Vacías. `fechaLimite` e `hitoId` sí pueden ir | No son horas del propietario ni entran en su plan |
| `instrucciones`, línea 1 | `skill: <nombre>`, el nombre de una skill de Antigravity: minúsculas, números y guiones (medio o bajo), sin ruta ni extensión | Dice qué procedimiento sigue |
| `instrucciones`, línea 2 | `entregar_en: <destino>`, el lugar donde deja la entrega: hoy, una carpeta de Drive que Antigravity ya usa | Dice dónde buscar el resultado |
| `instrucciones`, línea 3 en adelante | Solo parámetros: objetivo, alcance y límites. Nunca el procedimiento, ni texto copiado de una entrega, un correo o una página | El procedimiento vive en la skill, que solo cambia por un PR que fusiona el propietario |
| `descripcion` | Si el encargo sale de una entrega, una línea propia `Origen: <entrega>`, y solo una | Deja el rastro de dónde salió |

Una **entrega** es lo que Antigravity deja en `entregar_en` al terminar un encargo. En `Origen:` va lo que la
identifica: el título y la fecha de su documento o, si lo tiene, su ID. `titulo`, `tipo`, `prioridad` y
`criterioTerminado` van como en cualquier tarea.

Ejemplo (los nombres de la skill y del destino son de muestra):

```json
{
  "proyectoId": "ECO",
  "titulo": "Comparar tres proveedores de vasos de vidrio",
  "tipo": "INVESTIGACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Origen: «2026-11-27 proveedores de vidrio»\nAmpliar la comparación con dos proveedores más.",
  "instrucciones": "skill: investigar-proveedores\nentregar_en: Drive «ECO > Para revisar»\nObjetivo: comparar precio, MOQ y plazo de tres proveedores.\nLímite: solo fuentes públicas; sin contactar a nadie.",
  "criterioTerminado": "Tabla comparativa con la fuente y la fecha de cada dato."
}
```

## Quién hace qué

| Quién | Hace | No hace |
| --- | --- | --- |
| POS · Ideas | Arma el paquete con los campos de arriba y pone `Origen:` si el encargo sale de una entrega | Copiar texto de una entrega a las instrucciones |
| PM | Da de alta el encargo con [`pm-escribir-api`](../.claude/skills/pm-escribir-api/SKILL.md#encargos-de-antigravity-ord-pos-180), tras el «sí» literal o el «sí PAQ» verificado | Editar después `responsable` o `instrucciones`: la API responde 403 |
| Propietario | Aprueba el alta; corrige o da de alta a mano en *Tareas → Nueva tarea* o *Editar*; pasa la lista a Antigravity mientras su ruta de lectura esté apagada; revisa la entrega y cierra la tarea | — |
| Antigravity | Lee su lista, sigue la skill nombrada y deja la entrega en `entregar_en` | Escribir en hojas, NOTAS o repositorios; cambiar el estado de la tarea |
| Tiempos | Las ignora ([`planear-tiempo`](../.claude/skills/planear-tiempo/SKILL.md)) | Proponerles horas, fecha de plan o hito |

Que Inicio y la planificación no las cuenten como del propietario es de ORD-POS-181
([issue #397](https://github.com/jlpulido107-bit/PROJECT-OS/issues/397)), no de esta orden.

## Qué se comprueba y dónde

[`scripts/pm-alta.sh`](../scripts/pm-alta.sh) comprueba la convención antes de enviar un alta de `tareas`. Trata como
encargo la tarea cuyo `responsable` contiene «antigravity» o cuyas `instrucciones` traen `skill:` o `entregar_en:` en
sus dos primeras líneas, con cualquier combinación de mayúsculas. Si algo no cumple, sale con 2, lista cada falta y no
envía ni guarda nada. Lo que cumple se envía tal cual: el script solo puede rechazar. Pruebas: `tests/test_pm_alta.py`.

Para leer lo mismo que quedará en la hoja, antes de contar las líneas limpia el texto como lo hace la API al guardar:
`\r`, tabuladores, caracteres de control y espacios del principio. Y pide el proyecto ya en mayúsculas porque la API lo
pasa a mayúsculas, y así `sig` no se cuela.

Límites conocidos:

- El servidor no conoce la convención: la API acepta cualquier `responsable` e `instrucciones`. Un alta hecha a mano en
  el dashboard no pasa por el script. Por eso la skill de Antigravity vuelve a comprobar cada encargo antes de ejecutarlo.
- El script no sabe si un encargo sale de una entrega: solo comprueba la forma de `Origen:` cuando viene. Ponerlo es de
  quien arma el paquete.
- El script no sabe qué skills tiene Antigravity: un nombre bien escrito que no exista lo rechaza Antigravity.
- Los encargos necesitan la columna `INSTRUCCIONES` de `TAREAS` ([migración](migracion-instrucciones.md)). Sin ella la
  API responde 422 `instrucciones-sin-columna` y no hay encargo. **Hipótesis:** no verifiqué si la hoja real ya la tiene.
- La ruta de lectura de Antigravity (ORD-POS-185,
  [escritura §16](escritura-v1-8.md#16-lectura-de-encargos-por-antigravity-ord-pos-185-dec-pos-052)) está apagada por
  defecto. Mientras el propietario no cree el token y encienda `ANTIGRAVITY_LECTURA`, Antigravity recibe la lista del
  propietario, como se explica abajo. **Hipótesis:** no sé si ya está encendida.
- Esa ruta solo deja pasar las tareas con `RESPONSABLE` «Antigravity», abiertas, sin bloqueo y fuera de `SIG`. De
  `skill:`, `entregar_en:` y `Origen:` no sabe nada: eso lo vuelve a comprobar la skill.

## La skill `encargos` de Antigravity

El texto está en [`antigravity/skill-encargos.md`](antigravity/skill-encargos.md). Sustituye a la skill que leía la
cola de NOTAS. Desde ORD-POS-185 lee primero la ruta de lectura y, si no le responde 200, pide la lista al propietario:
sirve con la ruta apagada o encendida, así que se puede copiar antes o después de encenderla. Llega a NOTAS por un PR
(ORD-POS-182, [notas](notas.md#skills-de-antigravity)):

- Una sesión de agente puede abrir un PR en NOTAS que toque `<PRY>/referencia/antigravity/`, con el «sí» del
  propietario como cualquier otro PR en NOTAS. También lo puede abrir el propietario.
- Esa sesión nunca hace commit directo a `main` en esa carpeta, nunca fusiona y nunca lee `privado/`.
- Solo el propietario fusiona, después de revisar el diff.
- Antigravity no lo abre ni lo copia: sigue sin escribir en NOTAS.

Los pasos, en orden:

1. **Antes de copiar.** Los encargos abiertos de la cola anterior se terminan con la skill anterior o se dan de alta
   como tareas, con su «sí». La skill nueva no lee esa cola. Después el propietario la archiva en
   `POS/archivo/encargos/`, su destino definitivo
   ([guía](notas.md#mover-la-plantilla-y-archivar-la-cola-propietario)).
2. **Copiar.** En ese PR en NOTAS, el contenido de `skill-encargos.md` reemplaza el cuerpo de la skill `encargos`. Si
   esa skill lleva frontmatter en NOTAS, se conserva, con su descripción al día.
3. **Pasar la lista.** Con la ruta de lectura encendida
   ([escritura §16](escritura-v1-8.md#16-lectura-de-encargos-por-antigravity-ord-pos-185-dec-pos-052)), Antigravity
   lee su lista sin que nadie se la pase. Mientras esté apagada, o si falla, el propietario le pega la lista de sus
   encargos abiertos. Sale de `TAREAS`, filtrada por `RESPONSABLE` «Antigravity», con la fila de encabezados; o de
   `/tareas` con el filtro *Responsable*, abriendo «Instrucciones» en cada tarjeta antes de copiar.
4. **Al recibir la entrega.** El propietario la revisa y cierra la tarea. Si de ella sale otro encargo, lleva su
   `Origen:`.

**Hipótesis** (no leí NOTAS; lo tomo del contexto que dio el PM el 2026-11-27): las skills de Antigravity están en
`POS/referencia/antigravity/`, la cola anterior es `POS/encargos/` con archivos `ENC-NNN`, y las entregas son documentos
en Drive. La comprobación 7 de la skill da por hecho esto último: si Antigravity entrega en otro tipo de lugar, se
ajusta en ese mismo PR. Que esas skills no admitan escritura directa es de ORD-POS-179
([issue #395](https://github.com/jlpulido107-bit/PROJECT-OS/issues/395)). Que el PR lo pueda abrir una sesión de agente
y que la cola se archive en `POS/archivo/encargos/` es de ORD-POS-182
([issue #402](https://github.com/jlpulido107-bit/PROJECT-OS/issues/402)).
