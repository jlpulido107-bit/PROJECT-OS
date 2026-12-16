#!/bin/bash -p
# estudio-gemini — envoltorio de generate_video.py (DEC-POS-058, ORD-POS-214).
#
# La llave de Gemini llega a generate_video.py solo por aquí: se lee del llavero y va únicamente en el entorno del
# proceso de Python. Argumentos cerrados, máximo 3 llamadas al día, bitácora sin llave ni prompt y huella del script.
# Lo instala el propietario en «taller» (docs/antigravity/instalar-estudio-gemini.md); ningún agente lo instala.
#
# Uso:    estudio-gemini video <prompt> [--duration 3..10] [--resolution 360p|720p] [--aspect-ratio 9:16|16:9]
#                                       [--output <ruta dentro de SALIDA>] [--strip-audio]
# Salida: 2 uso no permitido · 3 sin llave · 4 skill cambió · 5 tope diario del envoltorio · 6 sin bitácora.
#         Si todo pasa, el proceso se convierte en generate_video.py y su código es el de Python.
#
# `-p` (modo privilegiado): no lee BASH_ENV ni ENV ni importa funciones o SHELLOPTS del entorno.
# Compatible con bash 3.2, el de macOS: sin arreglos asociativos, mapfile, ${v,,}, declare -n, |& ni coproc.

# --- Entorno mínimo, solo con comandos internos de bash: se quita toda variable exportada salvo HOME y LANG, antes
# de las constantes, para que nada del que llama (ni una variable con el nombre de una constante) llegue a Python.
# Las de solo lectura no se pueden quitar: `unset` falla en silencio y siguen. ---
IFS=' 	
'
for variable in $(compgen -e); do
  case "$variable" in
    HOME | LANG) ;;
    *) unset "$variable" 2> /dev/null ;;
  esac
done

# --- Constantes: las ajusta el propietario al instalar. Todas son rutas absolutas; nada se busca en PATH. ---
CASA="/Users/taller"
PYTHON="/usr/bin/python3"
SCRIPT="/Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts/video/generate_video.py"
SALIDA="/Users/taller/estudio-salida"
BITACORA="/Users/taller/estudio-gasto-bitacora"
HUELLA="PONER_AQUI_EL_SHA256_DE_SCRIPT"
SECURITY="/usr/bin/security"
SHASUM="/usr/bin/shasum"
DATE="/bin/date"
MKDIR="/bin/mkdir"
# --- Fin de las constantes. ---

SERVICIO="antigravity-estudio-gemini"
TOPE_DIARIO=3
RUTA_FIJA="/usr/bin:/bin"
IDIOMA="en_US.UTF-8"

set -u
umask 077
unset TZ

uso() {
  echo "estudio-gemini: uso no permitido. Solo: estudio-gemini video <prompt> [--duration 3..10]" \
       "[--resolution 360p|720p] [--aspect-ratio 9:16|16:9] [--output <ruta en $SALIDA>] [--strip-audio]" >&2
  exit 2
}

# 1. Argumentos (código 2). Nada de lo que sigue se ejecuta si sobra o falta algo.
[ "$#" -ge 2 ] || uso
[ "$1" = "video" ] || uso
shift
prompt="$1"
shift
case "$prompt" in
  "" | -* ) uso ;;
esac

duracion=""
resolucion=""
aspecto=""
salida=""
sin_audio=""
while [ "$#" -gt 0 ]; do
  opcion="$1"
  case "$opcion" in
    --duration | --resolution | --aspect-ratio | --output)
      [ "$#" -ge 2 ] || uso
      valor="$2"
      shift 2
      ;;
    --strip-audio)
      [ -z "$sin_audio" ] || uso
      sin_audio="si"
      shift
      continue
      ;;
    *) uso ;;
  esac
  case "$opcion" in
    --duration)
      [ -z "$duracion" ] || uso
      case "$valor" in
        3 | 4 | 5 | 6 | 7 | 8 | 9 | 10) duracion="$valor" ;;
        *) uso ;;
      esac
      ;;
    --resolution)
      [ -z "$resolucion" ] || uso
      case "$valor" in
        360p | 720p) resolucion="$valor" ;;
        *) uso ;;
      esac
      ;;
    --aspect-ratio)
      [ -z "$aspecto" ] || uso
      case "$valor" in
        9:16 | 16:9) aspecto="$valor" ;;
        *) uso ;;
      esac
      ;;
    --output)
      [ -z "$salida" ] || uso
      # atajo: no resuelve enlaces simbólicos dentro de SALIDA; basta mientras nadie cree enlaces ahí.
      case "$valor" in
        *..* | *"
"*) uso ;;
        "$SALIDA"/?*) salida="$valor" ;;
        *) uso ;;
      esac
      ;;
  esac
done

# 2. Huella del script (código 4), antes de leer la llave.
# atajo: entre esta comprobación y el exec el archivo podría cambiar; lo cubre el dueño root de la guía.
suma="$("$SHASUM" -a 256 "$SCRIPT" 2> /dev/null)" || suma=""
if [ "${suma%% *}" != "$HUELLA" ]; then
  echo "estudio-gemini: skill cambió (la huella de generate_video.py no coincide); no se lee la llave." >&2
  exit 4
fi

# 3. Bitácora y tope diario (códigos 6 y 5), antes de leer la llave.
"$MKDIR" -p "$BITACORA" 2> /dev/null || { echo "estudio-gemini: sin bitácora en $BITACORA." >&2; exit 6; }
REGISTRO="$BITACORA/llamadas.tsv"
hoy="$("$DATE" '+%Y-%m-%d')" || { echo "estudio-gemini: sin fecha." >&2; exit 6; }
ahora="$("$DATE" '+%Y-%m-%dT%H:%M:%S%z')" || { echo "estudio-gemini: sin fecha." >&2; exit 6; }

anota() {
  printf '%s\t%s\t%s\t%s\n' "$ahora" "${duracion:--}" "${resolucion:--}" "$1" >> "$REGISTRO"
}

# Cuenta solo las llamadas lanzadas (código 0) de hoy. Un rechazo no gasta.
# atajo: sin candado entre llamadas simultáneas; Antigravity corre los encargos en serie. Añadirlo si eso cambia.
llamadas=0
if [ -f "$REGISTRO" ]; then
  while IFS="$(printf '\t')" read -r fecha _dur _res codigo; do
    case "$fecha" in
      "$hoy"T*) [ "$codigo" = "0" ] && llamadas=$((llamadas + 1)) ;;
    esac
  done < "$REGISTRO"
fi
if [ "$llamadas" -ge "$TOPE_DIARIO" ]; then
  anota 5 2> /dev/null
  echo "estudio-gemini: tope diario del envoltorio ($TOPE_DIARIO llamadas hoy); no se lee la llave." >&2
  exit 5
fi

# 4. Llave (código 3). Nunca se imprime, ni se escribe en un archivo, ni va en los argumentos de Python.
llave="$("$SECURITY" find-generic-password -s "$SERVICIO" -w 2> /dev/null)" || llave=""
if [ -z "$llave" ]; then
  anota 3 2> /dev/null
  echo "estudio-gemini: sin llave (no se pudo leer $SERVICIO del llavero)." >&2
  exit 3
fi

# 5. Se anota antes de lanzar, sin la llave ni el prompt; si no se puede anotar, no se lanza.
anota 0 2> /dev/null || { echo "estudio-gemini: sin bitácora en $REGISTRO." >&2; exit 6; }

argumentos=("$prompt")
[ -n "$duracion" ] && argumentos+=(--duration "$duracion")
[ -n "$resolucion" ] && argumentos+=(--resolution "$resolucion")
[ -n "$aspecto" ] && argumentos+=(--aspect-ratio "$aspecto")
[ -n "$salida" ] && argumentos+=(--output "$salida")
[ -n "$sin_audio" ] && argumentos+=(--strip-audio)

# 6. La llave va solo en el entorno de Python (DEC-POS-058, punto 2): `export` y `exec` son internos de bash, así que
# ningún proceso la recibe en sus argumentos. Python arranca con HOME, PATH, LANG y GEMINI_API_KEY, más SHLVL, que
# bash crea al hacer `exec` (no trae nada del que llama).
export HOME="$CASA" PATH="$RUTA_FIJA" LANG="$IDIOMA" GEMINI_API_KEY="$llave"
exec "$PYTHON" -E "$SCRIPT" "${argumentos[@]}"
