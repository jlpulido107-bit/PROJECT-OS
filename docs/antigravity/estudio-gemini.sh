#!/bin/bash -p
# estudio-gemini — envoltorio de generate_video.py (DEC-POS-058, ORD-POS-214).
#
# La llave de Gemini llega a generate_video.py solo por aquí: se lee del llavero y va únicamente en el entorno del
# proceso de Python. Argumentos cerrados, máximo 3 llamadas al día, bitácora sin llave ni prompt y huella del script.
# Lo instala el propietario en «taller» (docs/antigravity/instalar-estudio-gemini.md); ningún agente lo instala.
#
# Uso:    estudio-gemini video <prompt> [--duration 3..10] [--resolution 360p|720p] [--aspect-ratio 9:16|16:9]
#                                       [--output <ruta dentro de SALIDA>] [--strip-audio]
# Salida: 2 uso no permitido · 3 sin llave · 4 skill cambió · 5 tope diario del envoltorio · 6 sin bitácora ·
#         7 falló la generación (Python salió con otro código que 0: puede haber gasto) · 0 si Python sale con 0.
#         El envoltorio corre Python y espera su salida (ORD-POS-218): sus códigos no se confunden con los de Python.
#
# Compatible con bash 3.2, el de macOS: sin arreglos asociativos, mapfile, ${v,,}, declare -n, |& ni coproc.

# --- Entorno vacío (H1 y H2 de la revisión). Lo primero, antes de leer la llave, calcular la huella o tocar la
# bitácora: el script se reejecuta con `exec -c` (entorno vacío, interno de bash y presente en 3.2) en un bash nuevo
# con `-p` y sin trazas. Así no llega nada del que llama: ni variables con nombres que no son identificadores (A-B,
# x.y), ni funciones exportadas (BASH_FUNC_*), ni SHELLOPTS, BASHOPTS, BASH_ENV, -x o -v. La marca fija
# MARCA_LIMPIO, como primer argumento, evita el bucle; el segundo proceso la quita antes de validar los argumentos.
# `exec` conserva el PID, así que no hay proceso intermedio. El segundo proceso apaga además allexport (+a,
# ORD-POS-218): con la marca puesta a mano y SHELLOPTS=allexport, ninguna variable propia se exporta a Python. ---
MARCA_LIMPIO="--estudio-gemini-entorno-vacio"
if [ "${1-}" != "$MARCA_LIMPIO" ]; then
  exec -c /bin/bash -p "$0" "$MARCA_LIMPIO" "$@"
  exit 2
fi
set +x +v +a
shift

# En el proceso limpio, bash solo exporta PWD y SHLVL (y OLDPWD si existe); se quita toda otra variable exportada,
# por si alguien puso la marca a mano con su propio entorno. Las que no se pueden quitar, como SHELLOPTS (de solo
# lectura), se dejan de exportar. Límite aceptado (DEC-POS-058, punto 7): quien ponga la marca a mano a propósito
# puede pasar nombres que no son identificadores; la marca evita errores, no a un adversario.
IFS=' 	
'
for variable in $(compgen -e); do
  case "$variable" in
    PWD | OLDPWD | SHLVL) ;;
    *) unset "$variable" 2> /dev/null || export -n "$variable" 2> /dev/null ;;
  esac
done
unset PWD OLDPWD

# --- Constantes: las ajusta el propietario al instalar. Todas son rutas absolutas, salvo VERSION_API; nada se busca
# en PATH. ---
CASA="/Users/taller"
PYTHON="/usr/bin/python3"
SCRIPTS="/Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts"
SCRIPT="/Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts/video/generate_video.py"
SALIDA="/Users/taller/estudio-salida"
BITACORA="/Users/taller/estudio-gasto-bitacora"
HUELLA="PONER_AQUI_LA_HUELLA_DE_SCRIPTS"
SECURITY="/usr/bin/security"
SHASUM="/usr/bin/shasum"
DATE="/bin/date"
MKDIR="/bin/mkdir"
FIND="/usr/bin/find"
SORT="/usr/bin/sort"
# PATH de todo lo que se lanza, Python incluido: el ffmpeg completo de Homebrew va al final (ORD-POS-218).
RUTA_FIJA="/usr/bin:/bin:/opt/homebrew/opt/ffmpeg-full/bin"
# Versión de la API de Gemini que usa google-genai en Python (ORD-POS-221): va como GOOGLE_GENAI_API_VERSION. Sin ella
# usa v1, y el 2026-12-17 gemini-omni-1.2-flash dio 404 ahí: hoy solo existe en v1beta. Nunca se toma del que llama.
VERSION_API="v1beta"
# --- Fin de las constantes. ---

SERVICIO="antigravity-estudio-gemini"
TOPE_DIARIO=3
IDIOMA="en_US.UTF-8"

set -u
umask 077

# Todo proceso que se lanza desde aquí (security, shasum, find, sort, date, mkdir y Python) corre con este HOME fijo,
# este PATH, este LANG y esta GOOGLE_GENAI_API_VERSION (la constante VERSION_API, ORD-POS-221): nada viene del que
# llama (H5). Python recibe además GEMINI_API_KEY y nada más, salvo SHLVL, que bash exporta solo.
export HOME="$CASA" PATH="$RUTA_FIJA" LANG="$IDIOMA" GOOGLE_GENAI_API_VERSION="$VERSION_API"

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

# 2. Huella de la skill (código 4), antes de leer la llave: cubre todos los .py de SCRIPTS, no solo generate_video.py
# (ORD-POS-218). Es el sha256 de las líneas «sha256  ruta» de cada .py, en orden fijo de ruta (sort con LC_ALL=C); la
# guía da el mismo comando. Falla cerrada: si HUELLA no son 64 hexadecimales, si find, sort o shasum fallan o no dan
# nada, o si SCRIPT no está entre los .py de SCRIPTS, también sale con 4 (H4).
# atajo: una ruta con salto de línea rompería la lista; basta mientras la skill no tenga nombres así.
# atajo: entre esta comprobación y Python los archivos podrían cambiar; ver qué protege ~/bin en la guía.
huella_valida="si"
case "$HUELLA" in
  *[!0-9a-f]*) huella_valida="" ;;
esac
[ "${#HUELLA}" -eq 64 ] || huella_valida=""
archivos="$("$FIND" "$SCRIPTS" -name '*.py' \( -type f -o -type l \) 2> /dev/null)" || archivos=""
archivos="$(printf '%s\n' "$archivos" | LC_ALL=C "$SORT")" || archivos=""
sumas=""
con_script=""
while IFS= read -r archivo; do
  [ -n "$archivo" ] || continue
  [ "$archivo" = "$SCRIPT" ] && con_script="si"
  linea="$("$SHASUM" -a 256 "$archivo" 2> /dev/null)" || linea=""
  if [ -z "$linea" ]; then
    con_script=""
    break
  fi
  sumas="$sumas$linea
"
done <<< "$archivos"
suma=""
if [ -n "$con_script" ]; then
  suma="$(printf '%s' "$sumas" | "$SHASUM" -a 256 2> /dev/null)" || suma=""
fi
suma="${suma%% *}"
if [ -z "$huella_valida" ] || [ -z "$suma" ] || [ "$suma" != "$HUELLA" ]; then
  echo "estudio-gemini: skill cambió (la huella de los .py de la skill no coincide); no se lee la llave." >&2
  exit 4
fi

# 3. Bitácora y tope diario (códigos 6 y 5), antes de leer la llave.
"$MKDIR" -p "$BITACORA" 2> /dev/null || { echo "estudio-gemini: sin bitácora en $BITACORA." >&2; exit 6; }
REGISTRO="$BITACORA/llamadas.tsv"
hoy="$("$DATE" '+%Y-%m-%d')" || { echo "estudio-gemini: sin fecha." >&2; exit 6; }
ahora="$("$DATE" '+%Y-%m-%dT%H:%M:%S%z')" || { echo "estudio-gemini: sin fecha." >&2; exit 6; }

anota() {
  if [ -n "$sin_salto" ]; then
    printf '\n' >> "$REGISTRO" || return 1
    sin_salto=""
  fi
  printf '%s\t%s\t%s\t%s\n' "$ahora" "${duracion:--}" "${resolucion:--}" "$1" >> "$REGISTRO"
}

# Cuenta solo las llamadas lanzadas (código 0) de hoy. Un rechazo no gasta. También cuenta una última línea sin salto
# final y las líneas con CRLF (ORD-POS-218); si la última no tenía salto, `anota` lo pone antes de su línea.
# atajo: sin candado entre llamadas simultáneas; Antigravity corre los encargos en serie. Añadirlo si eso cambia.
TAB="$(printf '\t')"
CR="$(printf '\r')"
sin_salto=""
llamadas=0
if [ -f "$REGISTRO" ]; then
  while IFS="$TAB" read -r fecha _dur _res codigo || { [ -n "$fecha" ] && sin_salto="si"; }; do
    codigo="${codigo%"$CR"}"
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

# 6. La llave va solo en el entorno de Python (DEC-POS-058, punto 2): `export` es interno de bash, así que ningún
# proceso la recibe en sus argumentos. Python arranca con HOME, PATH, LANG, GOOGLE_GENAI_API_VERSION y GEMINI_API_KEY,
# más SHLVL, que bash exporta solo; nada viene del que llama, por la reejecución con entorno vacío del inicio. El
# envoltorio ya no se convierte en Python (ORD-POS-218): lo corre en un subproceso y espera su código; si no es 0, sale
# con 7, que no se confunde con sus rechazos. El `exec` va solo dentro del subproceso, para que bash no añada `_` al entorno de Python.
export GEMINI_API_KEY="$llave"
( exec "$PYTHON" -E "$SCRIPT" "${argumentos[@]}" )
codigo_python=$?
if [ "$codigo_python" -ne 0 ]; then
  echo "estudio-gemini: falló la generación (generate_video.py salió con $codigo_python); puede haber gasto." >&2
  exit 7
fi
exit 0
