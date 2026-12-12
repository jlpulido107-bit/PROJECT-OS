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

if [ "$repetir" = "--repetir" ]; then
  [ -f "$enviado" ] || { echo "No hay $enviado que repetir" >&2; exit 2; }
  cuerpo=$enviado
else
  [ ! -e "$enviado" ] || { echo "Ya existe $enviado: usa --repetir para reenviar el mismo cuerpo" >&2; exit 2; }
  if jq -e 'has("requestId")' "$archivo" > /dev/null; then
    echo "El JSON no debe traer requestId: el script lo genera" >&2; exit 2
  fi
  excedidos=$(jq -r --argjson l "$limites" '. as $b | $l | to_entries[]
    | select(($b[.key] | type) == "string" and ($b[.key] | length) > .value) | "\(.key) excede \(.value) caracteres"' "$archivo")
  [ -z "$excedidos" ] || { echo "$excedidos" >&2; exit 2; }
  # Encargos de Antigravity (ORD-POS-180, docs/encargos-antigravity.md). Es encargo la tarea cuyo responsable contiene
  # «antigravity» o cuyas instrucciones traen «skill:» o «entregar_en:» en sus dos primeras líneas, con cualquier
  # combinación de mayúsculas. Se comprueba antes de enviar porque el PM no puede editar después `responsable` ni
  # `instrucciones` (403); el servidor no conoce la convención. `limpio` hace lo que la API al guardar (cleanText de
  # web/src/lib/operations/sanitize.ts) en lo que cambia esas líneas: \r, tabuladores, caracteres de control y espacios
  # del principio. Así el script cuenta las mismas líneas que quedarán en la hoja.
  # ORD-POS-196 (DEC-POS-054): además, destino, proyecto, skill de la lista blanca y topes del costo variable. La lista
  # se lee de docs/antigravity/skill-encargos.md, sección «Skills permitidas» (su primera lista: «- Categoría: `skill`, …»),
  # nunca se copia aquí; si no se puede leer, queda vacía y todo encargo se rechaza.
  # ORD-POS-198: también caracteres de formato invisibles (Unicode Cf, que la API no quita), un solo `modo: manual`,
  # botillería con BOT y al revés, «Investigación» solo en Drive y de costo fijo, topes acotados y destino sin `/` ni
  # `..`. El tope mensual se lee de la misma skill (primer «US$ <n>» de la sección «Gasto»); si no se puede leer, todo
  # encargo de costo variable se rechaza.
  # ORD-POS-200: el costo variable lo marca el documento, no el nombre de la categoría: es de costo variable la skill de
  # una categoría cuyo renglón dice «De costo variable:» (al principio o tras un punto); si ninguno lo dice, todo
  # encargo se rechaza. Además, una sola línea «skill:» y una sola «entregar_en:», y un tope repetido se cuenta aunque
  # lleve viñeta, sangría o mayúsculas.
  if [ "$tipo" = tareas ]; then
    skill_doc="$(dirname "$0")/../docs/antigravity/skill-encargos.md"
    permitidas=$(jq -Rsc '
      split("\n")
      | (index(["## Skills permitidas"]) // error("sin sección")) as $s | .[$s+1:]
      | (map(startswith("## ")) | index(true)) as $f | .[:$f]
      | (map(startswith("- ")) | index(true) // error("sin lista")) as $a | .[$a:]
      | (map(startswith("- ") or startswith("  ") | not) | index(true)) as $z | .[:$z]
      | reduce .[] as $l ([]; if ($l | startswith("- ")) then . + [$l[2:]] else .[-1] += " " + ($l | ltrimstr("  ")) end)
      | map(capture("^(?<cat>[^:]+):(?<resto>.*)$")
          | {cat, variable: (.resto | test("(^|\\. )De costo variable:")), skills: [.resto | scan("`([a-z0-9]+(?:[_-][a-z0-9]+)*)`")[0]]})
      | {lista: (map({(.cat): .skills}) | add // {}), variable: [.[] | select(.variable) | .skills[]]}
    ' "$skill_doc" 2>/dev/null) || permitidas='{"lista":{},"variable":[]}'
    tope_mes=$(jq -Rsc '(split("\n## Gasto\n")[1] // error("sin sección")) | split("\n## ")[0]
      | [scan("US\\$ ([0-9]+(?:\\.[0-9]+)?)")[0]][0] // error("sin tope") | tonumber' "$skill_doc" 2>/dev/null) || tope_mes=null
    fuera=$(jq -r --argjson lista "$(jq -c .lista <<< "$permitidas")" --argjson variable "$(jq -c .variable <<< "$permitidas")" \
      --argjson tope_mes "$tope_mes" '
      def limpio: gsub("\r\n?"; "\n") | gsub("\t"; " ")
        | explode | map(select(. == 10 or (. > 31 and (. < 127 or . > 159) and . != 8232 and . != 8233))) | implode
        | sub("\\A\\s+"; "");
      def visible: gsub("\\p{Cf}"; "");
      def lineas($k): .[$k] | if type == "string" then limpio | split("\n") else [] end;
      # Una línea de la clave $k, con o sin viñeta («-», «*», «+», «•»), sangría o mayúsculas, sin caracteres Cf.
      def clave($k): visible | test("^\\s*([-*+\u2022]\\s*)?(\($k))\\s*:"; "i");
      lineas("instrucciones") as $i
      | [lineas("descripcion")[] | select(test("^\\s*origen\\s*:"; "i"))] as $o
      | ($i[0] // "" | ltrimstr("skill: ")) as $skill
      # Sin forma válida, $destino es null (capture no da nada y `first` de [] es null).
      | ([$i[1] // "" | capture("^entregar_en: (?<sitio>Canva|Figma|Drive) «(?<ruta>[^«»]*[^«»\\s][^«»]*)»\\s*$")] | first) as $destino
      | ($i[2:]) as $p
      | ["limite_generaciones", "duracion_max_seg", "costo_max_usd"] as $topes
      | ($p | any(clave("limite_generaciones|duracion_max_seg|costo_max_usd"))) as $con_topes
      | ($skill | IN($lista["Investigación"] // [] | .[])) as $investigacion
      # Un carácter Cf no oculta un encargo: «Anti\u200bgravity» o «\u200bskill:» también son encargos.
      | select((.responsable | type == "string" and (limpio | visible | test("antigravity"; "i")))
          or ($i[0:2] | map(visible) | any(test("^\\s*(skill|entregar_en)\\s*:"; "i"))))
      | (if .responsable == "Antigravity" then empty else "responsable: debe ser exactamente «Antigravity»" end),
        (if (.proyectoId | IN("ECO", "DEV", "POS", "BOT")) then empty
          else "proyectoId: ECO, DEV, POS o BOT, en MAYÚSCULAS; nunca SIG" end),
        (("responsable", "proyectoId", "instrucciones") as $k
          | if (.[$k] | type == "string" and test("\\p{Cf}"))
            then "\($k): lleva caracteres de formato invisibles (Unicode Cf, como U+200B o U+FEFF); quítalos" else empty end),
        (("horasEstimadas", "fechaPlan") as $k
          | if .[$k] == null or .[$k] == "" then empty else "\($k): un encargo va sin horas ni fecha de plan" end),
        (if $variable == [] then "no se pudo leer de docs/antigravity/skill-encargos.md qué categoría es «De costo variable»"
          else empty end),
        (("skill", "entregar_en") as $k
          | if ([$i[] | select(clave($k))] | length) > 1
            then "instrucciones: una sola línea «\($k):»; hay más de una" else empty end),
        (if $lista == {} then "no se pudo leer la lista blanca de docs/antigravity/skill-encargos.md («Skills permitidas»)"
          else empty end),
        (if ($i[0] // "" | test("^skill: [a-z0-9]+([_-][a-z0-9]+)*$")) then
          (if ($skill | IN($lista[][])) then empty
            else "instrucciones: la skill «\($skill)» no está en la lista blanca (docs/antigravity/skill-encargos.md, «Skills permitidas»)" end)
          else "instrucciones: la línea 1 debe ser «skill: <nombre>» (minúsculas, números y guiones; sin ruta)" end),
        (if ($i[1] // "" | test("^entregar_en: \\S")) | not
          then "instrucciones: la línea 2 debe ser «entregar_en: <destino>»"
          elif $destino == null then "instrucciones: el destino debe ser Canva «carpeta», Figma «proyecto» o Drive «carpeta»"
          elif ($destino.ruta | test("/|\\.\\."))
          then "instrucciones: el destino no lleva «/», «..» ni una URL entre las comillas; las subcarpetas van con « > »"
          else empty end),
        # Botillería: proyecto BOT y destino «Botillería…» van juntos (skill-encargos.md, sección «Botillería»).
        (if $destino == null then empty
          elif .proyectoId == "BOT" and ($destino.ruta | test("^Botiller(í|i\\x{301})a") | not)
          then "instrucciones: un encargo de BOT entrega en un destino que empieza por «Botillería»"
          elif .proyectoId != "BOT" and ($destino.ruta | test("^\\s*botiller"; "i"))
          then "proyectoId: un destino «Botillería…» es solo de BOT"
          else empty end),
        # «Investigación»: costo fijo, solo Drive y sin modo manual (skill-encargos.md, «Skills permitidas»).
        (if $investigacion then
          (if $destino != null and $destino.sitio != "Drive"
            then "instrucciones: una skill de «Investigación» solo entrega en Drive «carpeta»" else empty end),
          (if $con_topes then "instrucciones: una skill de «Investigación» es de costo fijo: sin limite_generaciones, duracion_max_seg ni costo_max_usd"
            else empty end),
          (if ($p | any(test("^\\s*modo\\s*:"; "i")))
            then "instrucciones: una skill de «Investigación» no lleva «modo: manual»" else empty end)
          else empty end),
        # Una sola línea «modo:», y solo «modo: manual».
        (if $investigacion then empty
          else [$p[] | select(test("^\\s*modo\\s*:"; "i"))] as $m
            | if ($m | length) > 1 or ($m | any(test("^\\s*modo: manual\\s*$") | not))
              then "instrucciones: a lo sumo una línea de modo, y solo «modo: manual»" else empty end end),
        # Costo variable: skill de una categoría marcada «De costo variable» o alguno de los tres parámetros en la línea 3
        # o después.
        (if ($investigacion | not) and (($skill | IN($variable[])) or $con_topes)
          then (if ($p | any(test("^\\s*modo: manual\\s*$"))) then empty
                else "instrucciones: un encargo de costo variable lleva la línea «modo: manual»" end),
               (if $tope_mes == null then "no se pudo leer el tope mensual de docs/antigravity/skill-encargos.md («Gasto»)" else empty end),
               ($topes[] as $k
                | [$p[] | select(clave($k))] as $v
                | (if $k == "costo_max_usd" then "[0-9]+(\\.[0-9]+)?" else "[0-9]+" end) as $num
                | if ($v | length) == 1 and ($v[0] | test("^\\s*\($k): \($num)\\s*$"))
                     and ($v[0] | capture(": (?<n>[0-9.]+)").n | tonumber | . > 0
                          and ($k != "costo_max_usd" or ($tope_mes != null and . <= $tope_mes)))
                  then empty
                  elif $k == "costo_max_usd"
                  then "instrucciones: un encargo de costo variable lleva una sola línea «costo_max_usd: <número mayor que cero y no mayor que el tope mensual de US$ \($tope_mes // "?")>»"
                  else "instrucciones: un encargo de costo variable lleva una sola línea «\($k): <entero mayor que cero>»" end)
          else empty end),
        (if ($o | length) > 1 or ($o | any(test("^Origen: \\S") | not)) then "descripcion: una sola línea «Origen: <entrega>»"
          else empty end)
    ' "$archivo")
    [ -z "$fuera" ] || {
      echo "Encargo de Antigravity fuera de la convención (docs/encargos-antigravity.md); no se envió:" >&2
      echo "$fuera" >&2
      echo "Si no es un encargo, quita a Antigravity de responsable y «skill:» o «entregar_en:» del inicio de las instrucciones." >&2
      exit 2
    }
  fi
  requestId=$(python3 -c 'import uuid; print(uuid.uuid4())')
  jq --arg r "$requestId" '. + {requestId: $r}' "$archivo" > "$enviado"
  bytes=$(wc -c < "$enviado")
  # Tope del cuerpo de la API (LIMITS.bodyBytes, 16 KiB).
  [ "$bytes" -le 16384 ] || { rm -f "$enviado"; echo "El cuerpo ocupa $bytes bytes: excede 16 KiB (16384); no se envió" >&2; exit 2; }
  cuerpo=$enviado
fi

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
