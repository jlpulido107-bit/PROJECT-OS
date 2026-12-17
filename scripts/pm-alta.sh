#!/usr/bin/env bash
# Alta del PM por la API de operaciones del dashboard (pm-escribir-api, DEC-POS-005).
# Uso: bash scripts/pm-alta.sh <tareas|decisiones|ordenes|tiempos> <archivo.json> [--repetir]
# El host y la ruta son fijos. El token lo añade el proxy del entorno: aquí no se lee ni se envía ninguna cabecera Authorization.
set -euo pipefail

DASHBOARD=https://project-os-dashboard-235975889400.northamerica-south1.run.app
uso() { echo "Uso: bash scripts/pm-alta.sh <tareas|decisiones|ordenes|tiempos> <archivo.json> [--repetir]" >&2; exit 2; }

[ $# -ge 2 ] && [ $# -le 3 ] || uso
tipo=$1; archivo=$2; repetir=${3:-}
[ -z "$repetir" ] || [ "$repetir" = "--repetir" ] || uso

# Límites de longitud por tipo (web/src/lib/operations/constants.ts, LIMITS).
case "$tipo" in
  tareas) limites='{"titulo":160,"descripcion":2000,"criterioTerminado":1000,"responsable":80,"instrucciones":4000}' ;;
  decisiones) limites='{"asunto":200,"decision":2000,"justificacion":2000,"responsable":80,"evidenciaUrl":500}' ;;
  ordenes) limites='{"titulo":160,"objetivo":2000,"criterios":2000,"fueraDeAlcance":2000,"comoProbar":2000,"contexto":2000}' ;;
  # ORD-POS-112: alta de TIEMPOS (tiempo.crear); la API la rechaza (403) sin TIEMPOS_AGENTE=true.
  tiempos) limites='{"responsable":80,"notas":1000}' ;;
  *) echo "Tipo no permitido: $tipo (solo tareas, decisiones, ordenes o tiempos)" >&2; exit 2 ;;
esac

[ -f "$archivo" ] || { echo "No existe el archivo: $archivo" >&2; exit 2; }
enviado="${archivo%.enviado.json}"; enviado="${enviado%.json}.enviado.json"
skill_doc="$(dirname "$0")/../docs/antigravity/skill-encargos.md"

# Encargos de Antigravity (ORD-POS-180, docs/encargos-antigravity.md). Es encargo la tarea cuyo responsable contiene
# «antigravity» o cuyas instrucciones traen «skill:» o «entregar_en:» al principio de sus dos primeras líneas, con
# cualquier combinación de mayúsculas, viñetas o caracteres que no se ven. Se comprueba antes de enviar porque el PM no
# puede editar después `responsable` ni `instrucciones` (403) y el servidor no conoce la convención.
# Historia: ORD-POS-196 (DEC-POS-054: destino, proyecto, lista blanca y topes), 198 (Cf, un solo modo, botillería,
# investigación solo en Drive, topes acotados) y 200 (repeticiones; el costo variable lo marca el documento).
# ORD-POS-202: en vez de perseguir disfraces uno por uno, una gramática estricta:
# - el texto se limpia como lo guarda la API (cleanText de web/src/lib/operations/sanitize.ts) y pasa a NFKC; cualquier
#   carácter fuera del conjunto permitido rechaza el encargo, y también lo que NFKC cambia (ancho completo, «：»);
# - desde la línea 3 de las instrucciones, cada línea es `clave: valor` con una clave conocida, en minúsculas y con «:»
#   ASCII, o texto libre que no nombra ninguna clave conocida seguida de «:», «=» o «：»; lo mismo, sin excepción, en
#   titulo y criterioTerminado, y en descripcion salvo una sola línea «Origen:»;
# - «Botillería» se reconoce como palabra completa, y el destino no lleva «/», «\», «:», «%», «@» ni «..»;
# - limite_generaciones va de 1 a 50 y duracion_max_seg de 1 a 600;
# - la lista blanca, la marca «De costo variable:», las skills de costo fijo y las de solo Drive (los párrafos «Un
#   encargo con `…`:» de «Skills permitidas») y el tope mensual (sección «Gasto») se leen de
#   docs/antigravity/skill-encargos.md; nunca se copian aquí. Si no se pueden leer, todo encargo se rechaza;
# - --repetir comprueba el .enviado.json igual que un alta nueva antes de reenviarlo.
# ORD-POS-207 (ronda 3): «Botillería» seguida de espacio o guion; destino «Estudio…» reservado; Figma solo «Marketing >
# Para revisar» y nunca BOT; `Origen:` sin IDs de otro proyecto; BOT sin skills de la API de Gemini; temas de SIG en título,
# descripción, criterio y destino; claves no reservadas y tablas desde la línea 3; tramos del destino; costos con Decimal.
# ORD-POS-217 (DEC-POS-060): BOT puede usar la skill de video de Gemini que nombra la viñeta DEC-POS-060 del documento,
# solo con destino Drive «Botillería …» y un prompt abstracto, una sola vez entre «», en la línea `Objetivo:`.
# El script solo rechaza: lo que cumple se envía tal cual, con el mismo cuerpo.
# ORD-POS-207: un JSON inválido (sintaxis, raíz que no es objeto, «\ud800» suelto) sale con el código 2 y un mensaje
# propio, antes de que jq lo lea.
# ORD-POS-211: JSON estricto; NaN, Infinity y -Infinity (que json.load acepta) salen con el código 2 y su propio mensaje.
# Ronda 1 (H2): un número que desborda a infinito («1e999», «-1e999») también sale con el código 2 y su propio mensaje.
json_valido() {  # $1: el archivo
  local error=0
  python3 -I - "$1" <<'PY' 2>/dev/null || error=$?
import json, sys
import math
def no_estricto(c):
    sys.exit(3)
def decimal_finito(c):
    v = float(c)
    if not math.isfinite(v):
        sys.exit(4)
    return v
with open(sys.argv[1], encoding="utf-8") as f:
    datos = json.load(f, parse_constant=no_estricto, parse_float=decimal_finito)
assert isinstance(datos, dict)
json.dumps(datos, ensure_ascii=False).encode("utf-8")  # falla con un sustituto suelto (\ud800)
PY
  [ "$error" -ne 4 ] || { echo "JSON con un número que desborda en $1 (como 1e999): no cabe en un número finito; no se envió" >&2; exit 2; }
  [ "$error" -ne 3 ] || { echo "JSON no estricto en $1: NaN, Infinity y -Infinity no son JSON; no se envió" >&2; exit 2; }
  [ "$error" -eq 0 ] || { echo "JSON inválido en $1: debe ser un objeto JSON en UTF-8 válido; no se envió" >&2; exit 2; }
}

validar() {  # $1: el cuerpo que se comprueba (el JSON nuevo o el .enviado.json que se repite)
  local excedidos fuera
  json_valido "$1"
  excedidos=$(jq -r --argjson l "$limites" '. as $b | $l | to_entries[]
    | select(($b[.key] | type) == "string" and ($b[.key] | length) > .value) | "\(.key) excede \(.value) caracteres"' "$1")
  [ -z "$excedidos" ] || { echo "$excedidos" >&2; exit 2; }
  [ "$tipo" = tareas ] || return 0
  fuera=$(python3 -I - "$1" "$skill_doc" <<'PY'
import json, re, sys, unicodedata
from decimal import Decimal

with open(sys.argv[1], encoding="utf-8") as f:
    datos = json.load(f)
if not isinstance(datos, dict):
    print("el JSON debe ser un objeto"); sys.exit()
PARAMETROS = ("modo", "limite_generaciones", "duracion_max_seg", "costo_max_usd")
TOPES = PARAMETROS[1:]
CLAVES = ("skill", "entregar_en", "origen") + PARAMETROS
RANGOS = {"limite_generaciones": (1, 50), "duracion_max_seg": (1, 600)}
NOMBRE = r"[a-z0-9]+(?:[_-][a-z0-9]+)*"
# Letras latinas con acento: las de Latin-1 que son una letra ASCII más un acento (á, é, ñ, ü…; no ø, ß ni ×).
ACENTOS = {chr(c) for c in range(0xC0, 0x100) if re.fullmatch(r"[0-9A-F]{4} [0-9A-F]{4}", unicodedata.decomposition(chr(c)))
           and chr(int(unicodedata.decomposition(chr(c))[:4], 16)).isascii()}
# Punto medio: lo llevan los nombres de las sesiones («POS · Marketing») en los ejemplos válidos de la convención.
PERMITIDOS = ACENTOS | {"\n", "«", "»", "·"} | {chr(c) for c in range(32, 127)}


def limpio(t):
    # Lo que guarda la API (cleanText multilínea): NFC, \r y tabuladores, sin controles ni separadores, sin espacios extremos.
    t = unicodedata.normalize("NFC", t).replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    t = re.sub("[\x00-\x09\x0b-\x1f\x7f-\x9f  ]", "", t)
    return re.sub("\n{3,}", "\n\n", t).strip()


def nfkc(t):
    return unicodedata.normalize("NFKC", limpio(t)) if isinstance(t, str) else ""


def esqueleto(t):
    # Para reconocer claves: NFKC, sin acentos, sin lo que no está permitido (invisibles, otras escrituras) y en minúsculas.
    t = unicodedata.normalize("NFKD", nfkc(t))
    return "".join(c for c in t if c in PERMITIDOS and not unicodedata.combining(c)).casefold()


# ORD-POS-202, ronda 2: enfoque general en vez de una lista de adornos. Se lee solo el rastro de letras (minúsculas, sin
# acentos) del texto tras NFKC; cada «:», «=» o «：» del texto nombra una clave si las letras que lo preceden terminan en
# ella. Así no la protegen dígitos ni letras pegadas («1modo:», «xmodo:», «2origen:») ni adornos entre la clave y el
# separador («modo.:», «modo\:», «-modo-:», «costo\_max\_usd:»). Las etiquetas HTML («<b>modo</b>:») se leen también
# sin ellas. Rechaza también palabras que terminan en una clave («Acomodo:»); el texto libre sin separador tras la clave
# sigue valiendo.
LETRAS_CLAVE = {re.sub("[^a-z]", "", k): k for k in CLAVES}


def nombra_clave(t):
    s = esqueleto(t)
    for variante in (s, re.sub(r"<[^<>\n]*>", "", s)):
        letras = ""
        for c in variante:
            if c in ":=":
                k = next((k for l, k in LETRAS_CLAVE.items() if letras.endswith(l)), None)
                if k:
                    return k
            elif "a" <= c <= "z":
                letras += c
    return None


def clave(linea, k, numeradas=True):
    # Una línea de la clave k, con viñeta («-», «*», «+», «•», «>» y, si numeradas, «1.»), sangría, mayúsculas o invisibles.
    vinetas = r"(?:[-*+>]\s*|\d+[.)]\s*)*" if numeradas else r"[-*+>\s]*"
    return re.match(r"^\s*" + vinetas + "(?:" + k + r")\s*[:=]", esqueleto(linea)) is not None


def lineas(k):
    return nfkc(datos.get(k)).split("\n") if isinstance(datos.get(k), str) else []


instr = lineas("instrucciones")
responsable = datos.get("responsable")
if not ((isinstance(responsable, str) and "antigravity" in esqueleto(responsable))
        or any(clave(l, "skill|entregar_en", numeradas=False) for l in instr[:2])):
    sys.exit()
faltas = []
falta = faltas.append

# Criterio 1: NFKC y un conjunto de caracteres permitido, en todo el texto del encargo.
for k, v in datos.items():
    if k == "requestId" or not isinstance(v, str):
        continue
    if any(unicodedata.category(c) == "Cf" for c in v):
        falta(f"{k}: lleva caracteres de formato invisibles (Unicode Cf, como U+200B o U+FEFF); quítalos")
    if nfkc(v) != unicodedata.normalize("NFC", limpio(v)):
        falta(f"{k}: lleva caracteres que NFKC cambia (de ancho completo, «：», ligaduras o similares); escríbelos normales")
    otros = sorted({c for c in nfkc(v) if c not in PERMITIDOS and unicodedata.category(c) != "Cf"})
    if otros:
        falta(f"{k}: lleva caracteres fuera de los permitidos ({', '.join(f'U+{ord(c):04X}' for c in otros[:5])}): solo "
              "letras latinas, con o sin acento, dígitos, espacio, puntuación ASCII, «», « > », «·» y salto de línea")

if responsable != "Antigravity":
    falta("responsable: debe ser exactamente «Antigravity»")
PROYECTOS = ("ECO", "DEV", "POS", "BOT")
if datos.get("proyectoId") not in PROYECTOS:
    falta("proyectoId: ECO, DEV, POS o BOT, en MAYÚSCULAS; nunca SIG")
for k in ("horasEstimadas", "fechaPlan"):
    if datos.get(k) not in (None, ""):
        falta(f"{k}: un encargo va sin horas ni fecha de plan")

# Lo que se lee del documento: lista blanca, marca «De costo variable:», skills de costo fijo y de solo Drive, tope mensual.
lista, variable, fijas, solo_drive, tope_mes, gemini = {}, [], None, None, None, []
try:
    with open(sys.argv[2], encoding="utf-8") as f:
        documento = f.read()
except OSError:
    documento = ""
renglones_doc = documento.split("\n")
if "## Skills permitidas" in renglones_doc:
    seccion = renglones_doc[renglones_doc.index("## Skills permitidas") + 1:]
    seccion = seccion[:next((i for i, l in enumerate(seccion) if l.startswith("## ")), len(seccion))]
    a = next((i for i, l in enumerate(seccion) if l.startswith("- ")), None)
    if a is not None:
        bloque = seccion[a:]
        bloque = bloque[:next((i for i, l in enumerate(bloque) if not l.startswith(("- ", "  "))), len(bloque))]
        renglones = []
        for l in bloque:
            if l.startswith("- "):
                renglones.append(l[2:])
            else:
                renglones[-1] += " " + l[2:]
        for r in renglones:
            m = re.match(r"^([^:]+):(.*)$", r)
            if m:
                lista[m[1]] = re.findall(f"`({NOMBRE})`", m[2])
                if re.search(r"(^|\. )De costo variable:", m[2]):
                    variable += lista[m[1]]
                    if "API de Gemini" in m[2]:  # ORD-POS-207: la categoría que la lista marca así, no su nombre
                        gemini += lista[m[1]]
    # Las skills de costo fijo y las de solo Drive: las que nombra cada párrafo «Un encargo con `a` o `b`:», según digan
    # sus viñetas «Es de costo fijo» o «Solo entrega en `Drive». Las marca el documento, no el nombre de su categoría.
    # ORD-POS-219: se leen todos los párrafos, no solo el primero, y cada marca vale por sí sola. Un párrafo sin ninguna
    # de las dos no se puede leer: todo encargo se rechaza, como sin ningún párrafo.
    for i, l in enumerate(seccion):
        m = re.fullmatch(f"Un encargo con (`{NOMBRE}`(?:(?:, | o | y )`{NOMBRE}`)*):", l)
        if m:
            resto = seccion[i + 1:]
            while resto and resto[0] == "":
                resto = resto[1:]
            vinetas = " ".join(resto[:next((j for j, x in enumerate(resto) if not x.startswith(("- ", "  "))), len(resto))])
            nombres = re.findall(f"`({NOMBRE})`", m[1])
            if fijas is None:
                fijas, solo_drive = [], []
            if "Es de costo fijo" in vinetas:
                fijas += nombres
            if "Solo entrega en `Drive" in vinetas:
                solo_drive += nombres
            if "Es de costo fijo" not in vinetas and "Solo entrega en `Drive" not in vinetas:
                fijas = solo_drive = None
                break
gasto = documento.split("\n## Gasto\n")
if len(gasto) > 1:
    m = re.search(r"US\$ ([0-9]+(?:\.[0-9]+)?)", gasto[1].split("\n## ")[0])
    tope_mes = Decimal(m[1]) if m else None

if not variable:
    falta("no se pudo leer de docs/antigravity/skill-encargos.md qué categoría es «De costo variable»")
if fijas is None:
    falta("no se pudo leer de docs/antigravity/skill-encargos.md qué skills son de costo fijo y solo Drive "
          "(los párrafos «Un encargo con `…`:» de «Skills permitidas»)")
fijas, solo_drive = fijas or [], solo_drive or []
for k in ("skill", "entregar_en"):
    if sum(clave(l, k) for l in instr) > 1:
        falta(f"instrucciones: una sola línea «{k}:»; hay más de una")
if not lista:
    falta("no se pudo leer la lista blanca de docs/antigravity/skill-encargos.md («Skills permitidas»)")

primera = instr[0] if instr else ""
skill = primera[len("skill: "):] if primera.startswith("skill: ") else ""
if re.fullmatch(f"skill: {NOMBRE}", primera):
    if skill not in [n for v in lista.values() for n in v]:
        falta(f"instrucciones: la skill «{skill}» no está en la lista blanca (docs/antigravity/skill-encargos.md, «Skills permitidas»)")
else:
    falta("instrucciones: la línea 1 debe ser «skill: <nombre>» (minúsculas, números y guiones; sin ruta)")

segunda = instr[1] if len(instr) > 1 else ""
destino = re.fullmatch(r"entregar_en: (Canva|Figma|Drive) «([^«»]*[^«»\s][^«»]*)»\s*", segunda)
if not re.match(r"entregar_en: \S", segunda):
    falta("instrucciones: la línea 2 debe ser «entregar_en: <destino>»")
elif not destino:
    falta("instrucciones: el destino debe ser Canva «carpeta», Figma «proyecto» o Drive «carpeta»")
elif any(not t.strip() or re.search(r"[/\\:%@<>]|\.\.", t) for t in destino[2].split(" > ")):
    falta("instrucciones: el destino no lleva «/», «..» ni una URL entre las comillas; las subcarpetas van con « > »"
          " y ninguna va vacía (tampoco «\\», «:», «%», «@» ni «<», como en mailto: o %2F)")
elif esqueleto(destino[2]).lstrip().startswith("estudio"):
    falta("instrucciones: un destino «Estudio…» es solo del registro de gasto y del reporte, nunca de un encargo")
elif destino[1] == "Figma" and destino[2] != "Marketing > Para revisar":
    falta("instrucciones: en Figma el único destino es Figma «Marketing > Para revisar»")

# Botillería: proyecto BOT y destino «Botillería…» van juntos (skill-encargos.md, sección «Botillería»). La palabra se
# reconoce entera tras NFKC, seguida de espacio, guion o nada (DEC-POS-056, punto 4): «Botilleríax» no es la botillería,
# y en otro proyecto no cabe en ninguna parte del destino. La botillería nunca va en Figma (ORD-POS-207).
if destino:
    if datos.get("proyectoId") == "BOT" and destino[1] == "Figma":
        falta("instrucciones: un encargo de BOT nunca entrega en Figma: solo en Canva o Drive «Botillería…»")
    elif datos.get("proyectoId") == "BOT" and not re.match(r"Botillería(?:[ -]|$)", destino[2]):
        falta("instrucciones: un encargo de BOT entrega en un destino que empieza por «Botillería»")
    elif datos.get("proyectoId") != "BOT" and "botilleria" in esqueleto(destino[2]):
        falta("proyectoId: un destino «Botillería…» es solo de BOT")

# ORD-POS-207: la botillería no usa las skills de la API de Gemini: las de la categoría de costo variable que «usan la API de
# Gemini», según la lista blanca del documento (no se copia aquí su nombre).
# ORD-POS-217 (DEC-POS-060): la única excepción es la skill que nombra la viñeta «DEC-POS-060» de la sección «Botillería»
# del documento, si además es de esa categoría; con destino Drive «Botillería …» y su prompt completo, abstracto y una
# sola vez entre «» en la única línea `Objetivo:`. Sin esa viñeta, no hay excepción.
botilleria_doc = documento.split("\n## Botillería\n")
botilleria_doc = botilleria_doc[1].split("\n## ")[0] if len(botilleria_doc) > 1 else ""
vineta_060 = next((v for v in re.split(r"\n(?=- )", botilleria_doc) if v.startswith("- ") and "DEC-POS-060" in v), "")
video_bot = [n for n in re.findall(f"`({NOMBRE})`", vineta_060) if n in gemini][:1]
PROHIBIDAS_PROMPT = ("botell", "bottl", "etiquet", "label", "caj", "box", "botiller", "mezcal", "tequila", "marca", "brand")
if datos.get("proyectoId") == "BOT" and (not gemini or skill in gemini) and skill not in video_bot:
    falta("instrucciones: un encargo de BOT no usa una skill de la API de Gemini"
          + ("" if gemini else "; no se pudo leer cuáles son de docs/antigravity/skill-encargos.md"))
elif datos.get("proyectoId") == "BOT" and skill in video_bot:
    dec = f"instrucciones: un encargo de BOT con {skill} (DEC-POS-060)"
    if not (destino and destino[1] == "Drive"):
        falta(f"{dec} entrega solo en Drive «Botillería …»")
    objetivos = [l for l in instr[2:] if clave(l, "objetivo")]
    otras = [l for l in instr[2:] if not clave(l, "objetivo") and ("«" in l or "»" in l)]
    prompt = re.fullmatch(r"Objetivo: [^«»]*«([^«»]*)»[^«»]*", objetivos[0]) if len(objetivos) == 1 else None
    if len(objetivos) != 1:
        falta(f"{dec} lleva una sola línea «Objetivo:», con el prompt entre «»")
    elif not prompt:
        falta(f"{dec} lleva el prompt en la línea «Objetivo:», una sola vez entre «»: ni sin «» ni con dos textos")
    elif not prompt[1].strip():
        falta(f"{dec} lleva un prompt entre «» que no está vacío")
    if otras:
        falta(f"{dec} lleva «» solo en la línea «Objetivo:»: el prompt no va en otra línea")
    if prompt:
        malas = sorted({p for p in re.findall("[a-z]+", esqueleto(prompt[1])) if p.startswith(PROHIBIDAS_PROMPT)})
        if malas:
            falta(f"{dec}: el prompt entre «» no nombra botellas, etiquetas, cajas, la botillería, su marca ni sus "
                  f"productos, en español ni en inglés ({', '.join(malas)})")

parametros = instr[2:]
con_topes = any(clave(l, "|".join(TOPES)) for l in parametros)
modos = [l for l in parametros if clave(l, "modo")]
# ORD-POS-219: cada marca de su párrafo por separado; el mensaje nombra la skill.
if skill in solo_drive and destino and destino[1] != "Drive":
    falta(f"instrucciones: la skill «{skill}» solo entrega en Drive «carpeta»")
if skill in fijas:
    if con_topes:
        falta(f"instrucciones: la skill «{skill}» es de costo fijo: sin limite_generaciones, duracion_max_seg ni costo_max_usd")
    if modos:
        falta(f"instrucciones: la skill «{skill}» es de costo fijo: no lleva «modo: manual»")
else:
    if len(modos) > 1 or any(not re.fullmatch(r"\s*modo: manual\s*", l) for l in modos):
        falta("instrucciones: a lo sumo una línea de modo, y solo «modo: manual»")
    if skill in variable or con_topes:
        if not any(re.fullmatch(r"\s*modo: manual\s*", l) for l in parametros):
            falta("instrucciones: un encargo de costo variable lleva la línea «modo: manual»")
        if tope_mes is None:
            falta("no se pudo leer el tope mensual de docs/antigravity/skill-encargos.md («Gasto»)")
        for k in TOPES:
            v = [l for l in parametros if clave(l, k)]
            numero = r"[0-9]+(\.[0-9]+)?" if k == "costo_max_usd" else "[0-9]+"
            m = re.fullmatch(rf"\s*{k}: ({numero})\s*", v[0]) if len(v) == 1 else None
            if k == "costo_max_usd":
                if not (m and Decimal(m[1]) > 0 and tope_mes is not None and Decimal(m[1]) <= tope_mes):
                    falta("instrucciones: un encargo de costo variable lleva una sola línea «costo_max_usd: <número mayor "
                          f"que cero y no mayor que el tope mensual de US$ {'?' if tope_mes is None else f'{tope_mes:g}'}>»")
            elif not (m and RANGOS[k][0] <= int(m[1]) <= RANGOS[k][1]):
                falta(f"instrucciones: un encargo de costo variable lleva una sola línea «{k}: <entero de {RANGOS[k][0]} a {RANGOS[k][1]}>»")

# ORD-POS-211: lista blanca desde la línea 3, en vez de la lista negra de ORD-POS-202 y 207 (texto libre sin claves).
# Tras NFKC, cada línea es exactamente una de estas, sin viñetas ni espacios de más; cualquier otra se rechaza:
# - «Objetivo: <texto>», «Alcance: <texto>» o «Límite: <texto>», con la etiqueta tal cual. El texto no lleva «:», «_», «=»
#   ni «：» (ronda 1, H1: así no cabe «Objetivo: xmodo: diario»), ni el nombre de una clave conocida, aunque sus letras vayan separadas por otros signos («costo max usd»);
# - «modo: manual»;
# - «limite_generaciones: <entero>», «duracion_max_seg: <entero>» o «costo_max_usd: <número>», con los rangos de hoy.
# Ronda 1, decisión del propietario: una línea vacía o con solo espacios se permite y se ignora.
ETIQUETAS = ("Objetivo", "Alcance", "Límite")
LINEA = (f"instrucciones: la línea {{}} no es «clave: valor» ni «Etiqueta: texto»: desde la línea 3 solo van "
         f"{', '.join(e + ': <texto>' for e in ETIQUETAS)}, modo: manual, "
         + ", ".join(f"{k}: <entero de {a} a {b}>" for k, (a, b) in RANGOS.items()) + " y costo_max_usd: <número>")


def clave_en_texto(t):
    # La clave conocida cuyas letras forman palabras seguidas del texto, separadas o no por otros signos o dígitos.
    palabras = re.findall("[a-z]+", esqueleto(t))
    for i in range(len(palabras)):
        juntas = ""
        for p in palabras[i:]:
            juntas += p
            if juntas in LETRAS_CLAVE:
                return LETRAS_CLAVE[juntas]
            if not any(l.startswith(juntas) for l in LETRAS_CLAVE):
                break
    return None


crudas = limpio(datos.get("instrucciones")).split("\n") if isinstance(datos.get("instrucciones"), str) else []
for n, l in enumerate(parametros, start=3):
    if not l.strip():
        continue
    if "|" in l:
        falta(f"instrucciones: la línea {n} lleva «|»: los parámetros no van en tabla, sino como «clave: valor»")
        continue
    etiqueta = re.fullmatch(f"({'|'.join(ETIQUETAS)}): (\\S.*)", l)
    # Los rangos y el tope mensual de cada número los comprueba la regla del costo variable, que toda línea de tope activa.
    numero = re.fullmatch(r"(?:limite_generaciones|duracion_max_seg): [0-9]+|costo_max_usd: [0-9]+(?:\.[0-9]+)?", l)
    if etiqueta:
        texto = etiqueta[2] + (crudas[n - 1] if n - 1 < len(crudas) else "")
        if any(c in texto for c in "_=：") or ":" in etiqueta[2]:
            falta(f"instrucciones: la línea {n}: el texto de «{etiqueta[1]}:» no lleva «:», «_», «=» ni «：»")
        elif clave_en_texto(etiqueta[2]):
            falta(f"instrucciones: la línea {n}: el texto de «{etiqueta[1]}:» nombra la clave «{clave_en_texto(etiqueta[2])}»,"
                  " aunque vaya escrita con otros signos")
    elif l != "modo: manual" and not numero:
        falta(LINEA.format(n))

# Criterio 3: titulo y criterioTerminado sin claves; descripcion, con una sola línea «Origen:» y ninguna otra clave.
for k in ("titulo", "criterioTerminado"):
    if nombra_clave(datos.get(k)):
        falta(f"{k}: no nombra «{nombra_clave(datos.get(k))}» seguida de «:», «=» o «：»: las claves van solo en las instrucciones")
descripcion = lineas("descripcion")
origenes = [l for l in descripcion if clave(l, "origen")]
if len(origenes) > 1 or any(not re.match(r"Origen: \S", l) for l in origenes):
    falta("descripcion: una sola línea «Origen: <entrega>»")
for l in descripcion:
    resto = l[len("Origen: "):] if l in origenes and l.startswith("Origen: ") else l
    if l not in origenes or resto != l:
        if nombra_clave(resto):
            falta(f"descripcion: no nombra «{nombra_clave(resto)}» seguida de «:», «=» o «：», salvo la línea «Origen:»")

# ORD-POS-207: `Origen:` no nombra el ID de una tarea de otro proyecto (skill-encargos.md, comprobación 13).
# ORD-POS-211: con cualquier separador, de cualquier largo, o sin ninguno («BOT028», «BOT 028», «BOT.028», «BOT  -  028»);
# ORD-POS-219 (decisión del propietario sobre el H1 del SEGUNDO de 211): solo eximen las formas reales, completas y
# separadas de lo demás: DEC-PRY-NNN y ORD-PRY-NNN (PRY: POS, SIG o ECO, los de DECISIONES y ORDENES_CODEX; tres o más
# dígitos) y PAQ-AAAA-MM-DD-NN. Se quitan antes de buscar tareas; «ORD-BOT-028», «PAQ-BOT-028», «8ORD-BOT-028» u
# «ORD-ORD-BOT-028» no son ninguna de ellas, y su «BOT-028» cuenta. Lo que no eximen no esconde nada.
# atajo: lee como tarea cualquier «ECO 3» o «POS. 2» de la prosa de «Origen:»; si molesta, pedir el ID con guion.
PRY = "|".join(p.casefold() for p in ("POS", "SIG", "ECO"))
EXENTOS = rf"(?<![a-z0-9-])(?:(?:dec|ord)-(?:{PRY})-[0-9]{{3,}}|paq-[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}-[0-9]{{2}})(?![a-z0-9-])"
for l in origenes:
    prefijos = "|".join(p.casefold() for p in PROYECTOS + ("SIG",))
    ids = {m[1].upper() for m in re.finditer(rf"(?<![a-z])({prefijos})[^a-z0-9]*[0-9]+",
                                             re.sub(EXENTOS, " ", esqueleto(l)))}
    if ids - {datos.get("proyectoId")}:
        falta(f"descripcion: «Origen:» nombra una tarea de otro proyecto ({', '.join(sorted(ids - {datos.get('proyectoId')}))})")

# ORD-POS-207: SIG, nunca (skill-encargos.md, comprobación 3): sea cual sea el proyecto, ningún tema de SIG en el
# título, la descripción, el criterio de terminado ni el destino.
# ORD-POS-211: también en todas las líneas de las instrucciones, con dígitos pegados («SIGSAH2»), con las letras separadas
# por espacios, puntos o guiones («S.I.G.S.A.H.», «S I G S A H») y con «hospital» al principio de otra palabra
# («hospitalario»), salvo «hospitalidad» escrita junta y como palabra completa: «hospital idad» o «hospital-idad» cuentan.
def letras_sueltas(palabra):
    return r"[\s.\-]*".join(palabra)


TEMAS_SIG = (r"(?<![a-z])(?:" + "|".join(letras_sueltas(p) for p in ("sigsah", "sig", "susula", "issste")) + r")(?![a-z])"
             + r"|(?<![a-z])(?!hospitalidad(?![a-z]))" + letras_sueltas("hospital"))
for k, v in (("titulo", datos.get("titulo")), ("descripcion", datos.get("descripcion")),
             ("criterioTerminado", datos.get("criterioTerminado")), ("destino", segunda),
             ("instrucciones", "\n".join(instr))):
    if isinstance(v, str) and re.search(TEMAS_SIG, esqueleto(v)):
        falta(f"{k}: habla de SIG (SIG, SIGSAH, SUSULA, ISSSTE, el hospital o la alimentación hospitalaria): nunca es un encargo")
print("\n".join(dict.fromkeys(faltas)))
PY
) || fuera="no se pudo comprobar el encargo (falló python3)"
  [ -z "$fuera" ] || {
    echo "Encargo de Antigravity fuera de la convención (docs/encargos-antigravity.md); no se envió:" >&2
    echo "$fuera" >&2
    echo "Si no es un encargo, quita a Antigravity de responsable y «skill:» o «entregar_en:» del inicio de las instrucciones." >&2
    exit 2
  }
}

if [ "$repetir" = "--repetir" ]; then
  [ -f "$enviado" ] || { echo "No hay $enviado que repetir" >&2; exit 2; }
  json_valido "$enviado"
  # ORD-POS-202: se comprueba igual que un alta nueva; solo se reenvía el mismo cuerpo, con su requestId.
  jq -e '.requestId | type == "string" and test("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")' \
    "$enviado" > /dev/null || { echo "$enviado no trae un requestId válido: no se repite" >&2; exit 2; }
  validar "$enviado"
  cuerpo=$enviado
else
  [ ! -e "$enviado" ] || { echo "Ya existe $enviado: usa --repetir para reenviar el mismo cuerpo" >&2; exit 2; }
  json_valido "$archivo"
  if jq -e 'has("requestId")' "$archivo" > /dev/null; then
    echo "El JSON no debe traer requestId: el script lo genera" >&2; exit 2
  fi
  validar "$archivo"
  requestId=$(python3 -c 'import uuid; print(uuid.uuid4())')
  jq --arg r "$requestId" '. + {requestId: $r}' "$archivo" > "$enviado"
  cuerpo=$enviado
fi
bytes=$(wc -c < "$cuerpo")
# Tope del cuerpo de la API (LIMITS.bodyBytes, 16 KiB).
[ "$bytes" -le 16384 ] || {
  [ "$repetir" = "--repetir" ] || rm -f "$enviado"
  echo "El cuerpo ocupa $bytes bytes: excede 16 KiB (16384); no se envió" >&2; exit 2
}

echo "requestId=$(jq -r .requestId "$cuerpo") cuerpo=$cuerpo"
respuesta=$(mktemp); trap 'rm -f "$respuesta"' EXIT
codigo=$(curl -sS --max-time 60 -o "$respuesta" -w '%{http_code}' -X POST "$DASHBOARD/api/operaciones/$tipo" \
  -H 'Content-Type: application/json' --data-binary @"$cuerpo") || { echo "Fallo de transporte: el resultado es incierto" >&2; exit 1; }
echo "HTTP $codigo"; cat "$respuesta"; echo
case "$codigo" in
  2??) ;;
  3??) echo "Error: redirección inesperada (HTTP $codigo)" >&2; exit 1 ;;
  # 409 también llega tras escribir (verificacion-fallida, auditoria-inconsistente, estado-divergente).
  409) echo "HTTP 409: resultado incierto: relee la hoja antes de repetir; si no hay fila, usa --repetir (mismo requestId). Se conserva $enviado" >&2; exit 1 ;;
  4??) rechazado="${enviado%.enviado.json}.rechazado.json"; mv -f "$enviado" "$rechazado"
    echo "Rechazada (HTTP $codigo): no se escribió nada. $enviado pasó a $rechazado; corrige $archivo y reenvíalo (requestId nuevo)" >&2; exit 1 ;;
  *) echo "Error HTTP $codigo: se conserva $enviado para --repetir" >&2; exit 1 ;;
esac
