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
| `proyectoId` | El código del proyecto, en mayúsculas; cualquiera menos `SIG`. Desde ORD-POS-194, la skill solo ejecuta `ECO`, `DEV`, `POS` y `BOT`; `BOT` es la botillería, que se reconoce también por su destino «Botillería …». Un encargo que hable del hospital, de SIGSAH o de alimentación hospitalaria tampoco, sea cual sea su proyecto (ORD-POS-201) | SIGSAH trata datos clínicos y nutricionales: su trabajo nunca va a Antigravity |
| `horasEstimadas` y `fechaPlan` | Vacías. `fechaLimite` e `hitoId` sí pueden ir | No son horas del propietario ni entran en su plan |
| `instrucciones`, línea 1 | `skill: <nombre>`, el nombre de una skill de Antigravity: minúsculas, números y guiones (medio o bajo), sin ruta ni extensión | Dice qué procedimiento sigue |
| `instrucciones`, línea 2 | `entregar_en: <destino>`, el lugar donde deja la entrega: `Canva «carpeta»`, `Figma «proyecto»` o `Drive «carpeta»`, que ya exista (ORD-POS-191). El separador de subcarpetas es «>», con un espacio a cada lado: `Drive «Marketing > Para revisar»` (ORD-POS-197). Figma tiene un solo proyecto, «Marketing > Para revisar», donde cada encargo deja una página nueva con el ID de la tarea; la botillería nunca va en Figma, solo en Canva o Drive «Botillería …» (ORD-POS-204), y con `gemini-omni-flash-api`, solo en Drive «Botillería …» (DEC-POS-060). Ningún destino que empiece por «Estudio» vale para un encargo: «Estudio > Gasto» y «Estudio > Reportes» son del registro de gasto y de los reportes (ORD-POS-205) | Dice dónde buscar el resultado |
| `instrucciones`, línea 3 en adelante | Solo parámetros: objetivo, alcance y límites. Nunca el procedimiento, ni texto copiado de una entrega, un correo o una página | El procedimiento vive en la skill, que solo cambia por un PR que fusiona el propietario |
| `instrucciones`, `modo: manual` | Una línea de parámetros, y una sola: ningún otro valor de `modo:` (ORD-POS-198). Obligatoria en los encargos de costo variable; en uno de costo fijo, lo saca de la corrida diaria; uno de investigación no la lleva | Solo corre en una corrida manual; uno de costo variable, solo si el propietario nombra su ID en la conversación, en una frase aparte de la lista: los ID de una lista pegada no cuentan (ORD-POS-197 y 201) |
| `instrucciones`, gasto variable | Tres líneas de parámetros, obligatorias si el encargo usa la API de Gemini, la generación con IA de Canva o `figma-weave-workflows` (estas dos, por DEC-POS-056: un encargo que diga que no gastan créditos no cuenta; ORD-POS-201 y 205): `limite_generaciones: <n>`, `duracion_max_seg: <n>` y `costo_max_usd: <n>`: los dos primeros, enteros mayores que cero; el costo, mayor que cero y no mayor que el tope mensual (ORD-POS-198). Según DEC-POS-056, generar imágenes o video con IA, sea en Canva, en Figma o con Gemini, es de costo variable, y, según DEC-POS-057 (ORD-POS-212), también lo es crear un diseño en Canva desde un texto, como `create-design`, y toda función de Canva que gaste créditos de IA o de la que no se sepa si los gasta. Un encargo de Canva de costo fijo parte de una base: la entrega que nombra `Origen:` o un diseño que nombra entre «» en una línea `Alcance:` y que ya está en su carpeta de destino; la duplica y edita solo la copia. Sin base, es «no ejecutado» | El tope por encargo, que se comprueba antes de cada generación; el mensual (US$ 20), el envoltorio y la suma del mes (el `costo_real_usd` de los documentos de Drive «Estudio > Gasto», ORD-POS-201) los revisa la skill; solo cuentan los registros con el formato de la skill y un costo mayor o igual que 0 (ORD-POS-205) |
| `instrucciones`, investigación | Con `skill: eco` o `skill: investigar` (ORD-POS-194): costo fijo, sin los parámetros del gasto variable ni `modo: manual`, y la línea 2 solo `Drive «carpeta»`. Con `eco`, solo investigación y borradores: nunca el Gmail de «taller» ni `enviar.sh` dentro de un encargo. Solo corre en una corrida manual: en la diaria es «no ejecutado» (ORD-POS-205) | Investigar no gasta, no lee correo ni manda filas a RADAROS |
| `descripcion` | Si el encargo sale de una entrega, una línea propia `Origen: <entrega>`, y solo una. Si nombra el ID de una tarea, es del mismo proyecto que el encargo: uno de otro proyecto es «no ejecutado» (ORD-POS-205) | Deja el rastro de dónde salió |

Una **entrega** es lo que Antigravity deja en `entregar_en` al terminar un encargo. En `Origen:` va lo que la
identifica: el título y la fecha de su documento o, si lo tiene, su ID. `titulo`, `tipo`, `prioridad` y
`criterioTerminado` van como en cualquier tarea.

Todos los ejemplos usan skills de la lista blanca, y sus destinos son de muestra. Uno de costo fijo con destino en
Drive, que sale de una entrega anterior:

```json
{
  "proyectoId": "ECO",
  "titulo": "Crítica de diseño de los posts del lanzamiento",
  "tipo": "OPERACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Origen: «2026-11-27 posts del lanzamiento»\nRevisar las tres piezas antes de la crítica de POS · Marketing.",
  "instrucciones": "skill: canva-design-feedback\nentregar_en: Drive «ECO > Para revisar»\nObjetivo: legibilidad, jerarquía y contraste de cada pieza.\nLímite: solo leer los diseños; sin editarlos.",
  "criterioTerminado": "Un documento nuevo con el ID de la tarea, un apartado por pieza y su «Qué falta verificar»."
}
```

Uno de costo fijo en Canva, que parte de una base que ya está en su carpeta de destino y puede ir en la corrida
diaria (DEC-POS-057):

```json
{
  "proyectoId": "ECO",
  "titulo": "Tres posts de Instagram para el lanzamiento",
  "tipo": "OPERACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Piezas de redes para la semana de lanzamiento.",
  "instrucciones": "skill: canva-instagram-post\nentregar_en: Canva «ECO > Para revisar»\nObjetivo: tres posts cuadrados con el mensaje del brief.\nAlcance: duplicar «Post base del lanzamiento» y editar solo la copia.\nLímite: solo la paleta y las tipografías del brief; sin personas reales ni funciones que gasten créditos de IA.",
  "criterioTerminado": "Tres copias con el ID de la tarea en el nombre, 0 créditos de IA en su ficha y su «Qué falta verificar»."
}
```

Uno en Figma que sale de una entrega anterior, así que Antigravity duplica esa entrega y edita solo la copia, en una
página nueva del único proyecto de Figma:

```json
{
  "proyectoId": "POS",
  "titulo": "Ajustar el boceto de la portada",
  "tipo": "OPERACION",
  "prioridad": "BAJA",
  "responsable": "Antigravity",
  "descripcion": "Origen: «POS-090 boceto de portada»\nAplicar la crítica de POS · Marketing.",
  "instrucciones": "skill: figma-use\nentregar_en: Figma «Marketing > Para revisar»\nObjetivo: aplicar los tres cambios de la crítica.\nLímite: no tocar el maestro de la marca.",
  "criterioTerminado": "Una copia nueva con el ID de la tarea, con los tres cambios."
}
```

Uno de costo variable, que solo corre a mano y con los tres topes:

```json
{
  "proyectoId": "ECO",
  "titulo": "Clip de fondo para la ficha del producto",
  "tipo": "OPERACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Un fondo abstracto en movimiento; sin producto ni personas.",
  "instrucciones": "skill: gemini-omni-flash-api\nentregar_en: Drive «Marketing > Para revisar»\nObjetivo: un clip vertical de fondo abstracto con la paleta del brief.\nmodo: manual\nlimite_generaciones: 2\nduracion_max_seg: 8\ncosto_max_usd: 1",
  "criterioTerminado": "Un video nuevo, el costo estimado y el real en el reporte con las líneas de la bitácora del envoltorio, y su «Qué falta verificar»."
}
```

Dos de la botillería, de costo fijo: su proyecto es `BOT` y su destino es una carpeta propia cuyo nombre empieza por
«Botillería»; el de Canva parte de una base que ya está en esa carpeta (los nombres son de muestra y no traen datos de clientes ni de personas):

```json
{
  "proyectoId": "BOT",
  "titulo": "Portada del video de la botillería",
  "tipo": "OPERACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Portada para el video del catálogo.",
  "instrucciones": "skill: canva-thumbnail-maker\nentregar_en: Canva «Botillería > Para revisar»\nObjetivo: dos portadas con la paleta del brief.\nAlcance: duplicar «Portada base del catálogo» y editar solo la copia.\nLímite: sin botellas ni etiquetas hechas con IA; sin personas ni funciones que gasten créditos de IA.",
  "criterioTerminado": "Dos copias con el ID de la tarea en el nombre, 0 créditos de IA en su ficha y su «Qué falta verificar»."
}
```

```json
{
  "proyectoId": "BOT",
  "titulo": "Investigación de requisitos para vender en línea",
  "tipo": "OPERACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Qué piden la ley y las plataformas para vender bebidas alcohólicas en línea.",
  "instrucciones": "skill: investigar\nentregar_en: Drive «Botillería > Para revisar»\nObjetivo: requisitos vigentes, cada uno con su fuente oficial y la fecha de consulta.\nLímite: solo fuentes públicas; sin datos de la botillería ni de personas.",
  "criterioTerminado": "Un documento nuevo con el ID de la tarea, las fuentes citadas y su «Qué falta verificar»."
}
```

**Video con Gemini** (DEC-POS-058, ORD-POS-215). La única skill de «Medios» es `gemini-omni-flash-api`, de video, y
sigue siendo de costo variable; `gemini-api-cli` salió de la lista blanca y vuelve solo con otra decisión. Antigravity
la usa solo a través del envoltorio `~/bin/estudio-gemini`, que el propietario instala en «taller»
([guía](antigravity/instalar-estudio-gemini.md)) y es el único que lee del llavero la entrada
`antigravity-estudio-gemini`. Antigravity comprueba que existe con `test -x ~/bin/estudio-gemini` y lo llama
con `~/bin/estudio-gemini video …` y solo sus opciones permitidas. Nunca lee la entrada `antigravity-estudio-gemini` ni
ninguna otra llave de Gemini del llavero: su único acceso al llavero es el comando fijo de la ruta de lectura de
encargos, que no cambia. Nunca define `GEMINI_API_KEY` y nunca llama `generate_video.py` directo. Sin el envoltorio, el encargo es «no ejecutado», con el
motivo «sin envoltorio»; si el envoltorio sale con 4, «skill cambió», y con 5, «tope diario del envoltorio». Si
sale con 7, «falló la generación»: puede haber gasto, así que registra en «Estudio > Gasto» el costo estimado de esa
llamada y lo dice en el reporte, para conciliarlo. Con 2 es «argumento no
permitido», y con 6, «sin bitácora». Cada llamada lleva `--output` dentro de `~/estudio-salida/`, con el ID de la tarea en el nombre. El
reporte de un encargo de video trae las líneas de la bitácora del envoltorio de esa corrida, para conciliarlas con
«Estudio > Gasto».

**Video de la botillería** (DEC-POS-060, ORD-POS-217). DEC-POS-060 enmienda la regla de ORD-POS-207 que impedía a todo
encargo de `BOT` usar una skill de la API de Gemini: puede usar `gemini-omni-flash-api`, solo para video, por el
envoltorio y con todas las reglas del gasto variable, y ninguna otra skill de la API de Gemini. Su destino es solo
`Drive «Botillería …»`. El prompt va completo en el encargo, en una sola línea `Objetivo:` y una sola vez entre «», que
no va vacío; Antigravity manda al envoltorio exactamente ese texto, y así el propietario lo ve antes de su «sí PAQ».
Es abstracto: solo texturas, luz, materiales y ambientes; ninguna de sus palabras empieza por botell, bottl, etiquet,
label, caj, box, botiller, mezcal, tequila, marca o brand (sin contar mayúsculas ni acentos), ni siquiera para
negarlas, y no lleva nada de la tienda. Lo generado es boceto, y nada se publica hasta resolver la consulta de COFEPRIS
(BOT-014). `scripts/pm-alta.sh` rechaza el alta si falla algo de esto, y dice qué; la skill lo deja «no ejecutado»,
con el motivo «botillería sin cumplir».

**Edición de video en local** (DEC-POS-059, ORD-POS-216). La skill `editar-video`, de la categoría «Edición local»,
edita en «taller» con FFmpeg, sin IA ni red ([skill](antigravity/skill-editar-video.md)). Es de costo fijo, solo corre en
una corrida manual y solo entrega en `Drive «…»`: la carpeta del encargo, que es también la de sus insumos. No lleva
los tres parámetros del gasto y no necesita `modo: manual`. Antigravity copia los insumos a
`~/estudio-edicion/<ID>/`, corre `ffmpeg` con `-protocol_whitelist file,pipe` y sin URLs, sube un MP4 nuevo con el ID
de la tarea y borra la copia. Sin el `ffmpeg-full` que instala el propietario
([guía](antigravity/instalar-ffmpeg.md)), el encargo es «no ejecutado», con el motivo «sin ffmpeg». Un ejemplo:

```json
{
  "proyectoId": "POS",
  "titulo": "Video vertical del piloto con subtítulos",
  "tipo": "OPERACION",
  "prioridad": "MEDIA",
  "responsable": "Antigravity",
  "descripcion": "Postproducción de los clips propios del piloto.",
  "instrucciones": "skill: editar-video\nentregar_en: Drive «Marketing > Video piloto»\nObjetivo: un video vertical con los clips en el orden del guion, los subtítulos del .srt y una tarjeta final.\nAlcance: solo los clips, el .srt y la pista de audio que ya están en la carpeta del encargo.\nLímite: sin IA, sin URLs y sin fuentes que no vengan en la carpeta o en el sistema.",
  "criterioTerminado": "Un MP4 nuevo con el ID de la tarea en la carpeta, el comando, la duración y el sha256 en el reporte, y su «Qué falta verificar»."
}
```

## Quién hace qué

| Quién | Hace | No hace |
| --- | --- | --- |
| POS · Ideas | Arma el paquete con los campos de arriba y pone `Origen:` si el encargo sale de una entrega | Copiar texto de una entrega a las instrucciones |
| PM | Da de alta el encargo con [`pm-escribir-api`](../.claude/skills/pm-escribir-api/SKILL.md#encargos-de-antigravity-ord-pos-180), tras el «sí» literal o el «sí PAQ» verificado | Editar después `responsable` o `instrucciones`: la API responde 403 |
| Propietario | Aprueba el alta; corrige o da de alta a mano en *Tareas → Nueva tarea* o *Editar*; pasa la lista a Antigravity mientras su ruta de lectura esté apagada; revisa la entrega y cierra la tarea | — |
| Antigravity | Lee su lista, sigue la skill nombrada y deja la entrega en `entregar_en`, como pieza nueva o copia con el ID de la tarea | Escribir en hojas, NOTAS o repositorios; cambiar el estado de la tarea; sobrescribir entregas o editar maestros; abrir en edición, comentar o mover un diseño ajeno; crear, compartir o publicar carpetas, archivos o enlaces; gastar fuera de los tres topes |
| POS · Marketing | Critica las piezas de marketing que entrega Antigravity antes de que decida el propietario: qué sirve, qué no y qué sigue ([`director-marketing`](../.claude/skills/director-marketing/SKILL.md)); lo que deba corregirse va como encargo nuevo con `Origen:` | Cerrar la tarea, publicar o gastar |
| Tiempos | Las ignora ([`planear-tiempo`](../.claude/skills/planear-tiempo/SKILL.md)) | Proponerles horas, fecha de plan o hito |

Que Inicio y la planificación no las cuenten como del propietario es de ORD-POS-181
([issue #397](https://github.com/jlpulido107-bit/PROJECT-OS/issues/397)), no de esta orden.

## Qué se comprueba y dónde

[`scripts/pm-alta.sh`](../scripts/pm-alta.sh) comprueba la convención antes de enviar un alta de `tareas`. Trata como
encargo la tarea cuyo `responsable` contiene «antigravity» o cuyas `instrucciones` traen `skill:` o `entregar_en:` en
sus dos primeras líneas, con cualquier combinación de mayúsculas. Si algo no cumple, sale con 2, lista cada falta y no
envía ni guarda nada. Lo que cumple se envía tal cual: el script solo puede rechazar. Pruebas: `tests/test_pm_alta.py`.

Desde ORD-POS-196 ([issue #433](https://github.com/jlpulido107-bit/PROJECT-OS/issues/433), DEC-POS-054) también
rechaza lo que Antigravity no ejecutaría:

- el destino de la línea 2 no es `Canva «…»`, `Figma «…»` o `Drive «…»`, con algo entre las comillas y nada después;
- el proyecto no es `ECO`, `DEV`, `POS` o `BOT`;
- la skill de la línea 1 no está en la lista blanca. La lista no se copia en el script: la lee de la primera lista de
  la sección «Skills permitidas» de [`antigravity/skill-encargos.md`](antigravity/skill-encargos.md), con un
  renglón ``- Categoría: `skill`, …`` por categoría. Si no la puede leer, rechaza todo encargo;
- el encargo es de costo variable (su skill es de una categoría que la lista marca «De costo variable», hoy «Medios» y «Figma con IA», o trae `limite_generaciones`,
  `duracion_max_seg` o `costo_max_usd` en la línea 3 o después) y le falta la línea `modo: manual`, o alguno de los
  tres parámetros no está una sola vez como `<parámetro>: <número mayor que cero>`.

Desde ORD-POS-198 ([issue #440](https://github.com/jlpulido107-bit/PROJECT-OS/issues/440)) rechaza además lo que la
simulación del alta dejó pasar:

- caracteres de formato invisibles (Unicode Cf, como U+200B o U+FEFF) en `responsable`, `proyectoId` o
  `instrucciones`: la API no los quita y pueden esconder una línea, como un segundo `costo_max_usd`. Al decidir si una
  tarea es un encargo los ignora, así que tampoco esconden a Antigravity ni a `skill:`;
- más de una línea `modo:`, o una con un valor que no sea `manual`;
- un encargo de `BOT` cuyo destino no empieza por «Botillería», o un destino que empieza por «Botillería» (con
  cualquier combinación de mayúsculas) en otro proyecto;
- una skill de «Investigación» (`eco` o `investigar`, leídas de la lista blanca) con un destino que no es
  `Drive «…»`, con alguno de los tres parámetros del gasto o con una línea `modo:`;
- `limite_generaciones` o `duracion_max_seg` que no sean enteros mayores que cero, y un `costo_max_usd` que pase del
  tope mensual. El tope no se copia en el script: lo lee del primer «US$ <n>» de la sección «Gasto» de
  [`antigravity/skill-encargos.md`](antigravity/skill-encargos.md). Si no lo puede leer, rechaza todo
  encargo de costo variable;
- `/`, `..` o una URL (`://`) entre las comillas «» del destino: las subcarpetas van con « > ».

Desde ORD-POS-200 ([issue #442](https://github.com/jlpulido107-bit/PROJECT-OS/issues/442)) rechaza también:

- más de una línea `skill:` o `entregar_en:`, y un tope repetido, aunque la segunda línea lleve viñeta (`-`, `*`, `+`,
  `•`), sangría o mayúsculas;
- todo encargo si ningún renglón de la lista blanca dice «De costo variable:». Es esa marca, y no el nombre «Medios»,
  la que hace de costo variable a las skills de una categoría: si la categoría se renombra, sigue siéndolo.

Desde ORD-POS-202 ([issue #449](https://github.com/jlpulido107-bit/PROJECT-OS/issues/449)) no persigue disfraces uno
por uno: un encargo solo pasa si cumple una gramática estricta.

- Todo su texto pasa a NFKC antes de comprobarlo. Cualquier carácter fuera de este conjunto lo rechaza: letras
  latinas, con o sin acento (las de Latin-1 que son una letra más un acento), dígitos, espacio, puntuación ASCII, «»,
  el punto medio «·» de «POS · Marketing» y el salto de línea. Así caen los invisibles que no son Cf (U+3164, U+2800,
  U+034F, U+FE0F…), las letras cirílicas y signos como «¿» o «—». También rechaza lo que NFKC cambia, como «：» o
  letras de ancho completo, porque se enviaría distinto de como se comprobó.
- Hasta ORD-POS-211, desde la línea 3, cada línea de `instrucciones` era una de dos: `clave: valor`, con `modo`, `limite_generaciones`,
  `duracion_max_seg` o `costo_max_usd` en minúsculas y «:» ASCII, o texto libre que no nombra, en ninguna parte, una
  clave conocida (esas cuatro, `skill`, `entregar_en` y `origen`) seguida de «:», «=» o «：». Una viñeta `>` o `1.`
  ante una clave la vuelve texto libre con clave, y se rechaza. Tampoco la ocultan un `_` delante (`_modo:`) ni
  adornos entre la clave y el separador (`**modo**:`, `"modo":`, `` `modo`: ``).
- `titulo` y `criterioTerminado` tampoco nombran una clave conocida, y `descripcion` solo en una línea `Origen:`.
- Desde ORD-POS-211 ([issue #465](https://github.com/jlpulido107-bit/PROJECT-OS/issues/465)), lista blanca desde la línea 3: tras NFKC, cada línea es exactamente `Objetivo: <texto>`, `Alcance: <texto>` o `Límite: <texto>` (texto sin `:`, `_`, `=`, «：» ni el nombre de una clave, aunque lleve otros signos), `modo: manual`, `limite_generaciones: <entero>`, `duracion_max_seg: <entero>` o `costo_max_usd: <número>`, con los rangos de siempre; una línea vacía o con solo espacios se ignora y cualquier otra se rechaza. Además: JSON estricto (sin `NaN`, `Infinity` ni números que desbordan, como `1e999`), `Origen:` ve el ID de una tarea con cualquier separador o sin ninguno (`BOT028`; `DEC-`, `ORD-` y `PAQ-` no son tareas) y los temas de SIG se buscan también en las instrucciones y con letras separadas (`S.I.G.S.A.H.`, «hospitalario»).
- `--repetir` comprueba el `.enviado.json` igual que un alta nueva, y que traiga un `requestId` UUID, antes de
  reenviarlo sin cambios.
- «Botillería» se reconoce como palabra entera: un encargo de `BOT` entrega en un destino que empieza por esa palabra
  sola, y en otro proyecto no cabe en ninguna parte del destino. El destino tampoco lleva «\», «:», «%», «@» ni «<».
- Las skills de costo fijo y solo Drive no van fijas por el nombre de su categoría: son las que nombra el párrafo
  ``Un encargo con `…`:`` de «Skills permitidas», si sus viñetas dicen «Es de costo fijo» y «Solo entrega en
  `Drive». Si no lo puede leer, rechaza todo encargo.
- `limite_generaciones` va de 1 a 50 y `duracion_max_seg` de 1 a 600.

Para leer lo mismo que quedará en la hoja, antes de contar las líneas limpia el texto como lo hace la API al guardar:
`\r`, tabuladores, caracteres de control y espacios del principio. Y pide el proyecto ya en mayúsculas porque la API lo
pasa a mayúsculas, y así `sig` no se cuela.

Límites conocidos:

- El servidor no conoce la convención: la API acepta cualquier `responsable` e `instrucciones`. Un alta hecha a mano en
  el dashboard no pasa por el script. Por eso la skill de Antigravity vuelve a comprobar cada encargo antes de ejecutarlo.
- El script no sabe si un encargo sale de una entrega: solo comprueba la forma de `Origen:` cuando viene. Ponerlo es de
  quien arma el paquete.
- El script no sabe qué skills tiene Antigravity en «taller»: uno de la lista blanca que no exista ahí lo rechaza
  Antigravity.
- El script lee todos los párrafos ``Un encargo con `…`:`` de «Skills permitidas» (ORD-POS-219). A las skills que
  nombra cada uno les aplica sus marcas, cada una por sí sola: con «Es de costo fijo», nada de los tres parámetros del
  gasto ni `modo: manual`; con «Solo entrega en `Drive», nada de Canva ni Figma. Así, un encargo de `editar-video` con
  destino en Canva o Figma, o con los topes, se rechaza. Sin ningún párrafo, o con uno que no trae ninguna de las dos
  marcas, rechaza todo encargo.
- En `Origen:`, solo eximen los IDs reales, completos y separados del resto: `DEC-PRY-NNN` y `ORD-PRY-NNN` (POS,
  SIG o ECO) y `PAQ-AAAA-MM-DD-NN` (ORD-POS-219). `ORD-BOT-028`, `PAQ-BOT-028` u `ORD-ORD-BOT-028` no lo son: su
  `BOT-028` cuenta como tarea de BOT.
- El script no sabe si el destino existe, ni si un encargo habla de la botillería en el título, la descripción o los
  parámetros sin ser de `BOT`: los comprueba la skill.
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
`POS/referencia/antigravity/`, y la cola anterior es `POS/encargos/` con archivos `ENC-NNN`. Desde ORD-POS-191
([issue #423](https://github.com/jlpulido107-bit/PROJECT-OS/issues/423), DEC-POS-054) la comprobación 7 de la skill
acepta Canva, Figma o Drive. Según la orden ORD-POS-204
([issue #451](https://github.com/jlpulido107-bit/PROJECT-OS/issues/451)), el propietario confirmó en «taller» el
2026-12-13 las 10 skills de Canva, las 5 de Figma, `gemini-api-cli` y `gemini-omni-flash-api`, que van sin ❓ en la
skill (`gemini-api-cli` salió de la lista por DEC-POS-058, ORD-POS-215); `image-generator` no existe y salió de la lista. `canva-product-ad` y `canva-create-flyer` las pidió sumar el
propietario y llevan ❓ hasta que alguien confirme que existen en «taller»; su generación con IA es de costo variable,
como la del resto de Canva. Su plan de Figma solo admite un proyecto. `eco` e `investigar` van sin ❓: según la orden
ORD-POS-194 ([issue #429](https://github.com/jlpulido107-bit/PROJECT-OS/issues/429)) viven en NOTAS y con ellas se
entregaron ECO-040, POS-073 y POS-074; no leí NOTAS para confirmarlo. Que esas skills no admitan escritura directa es de ORD-POS-179
([issue #395](https://github.com/jlpulido107-bit/PROJECT-OS/issues/395)). Que el PR lo pueda abrir una sesión de agente
y que la cola se archive en `POS/archivo/encargos/` es de ORD-POS-182
([issue #402](https://github.com/jlpulido107-bit/PROJECT-OS/issues/402)).
