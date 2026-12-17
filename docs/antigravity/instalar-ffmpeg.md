# Instalar FFmpeg en «taller» (propietario)

Guía del propietario para la skill [`editar-video`](skill-editar-video.md) (DEC-POS-059, punto 6; ORD-POS-216). La
instalación es tuya: Antigravity no instala nada, y ningún agente corre estos pasos. Sin FFmpeg, cada encargo de
`editar-video` sale como «no ejecutado», con el motivo «sin ffmpeg».

FFmpeg es gratis, no envía datos ni pide cuentas, y se quita por completo (investigación POS-079, 2026-12-16).

## Qué fórmula y por qué

Se instala la fórmula **`ffmpeg-full`** de Homebrew, no `ffmpeg`. La fórmula `ffmpeg` 9.1 no trae los filtros
`drawtext` ni `subtitles` (le faltan libfreetype y libass), y la skill los necesita para los textos y los subtítulos.
`ffmpeg-full` trae los cuatro que usa: `ass`, `drawtext`, `overlay` y `subtitles` (datos verificados en «taller» el
2026-12-16, según el anexo de POS · Ideas a la orden). Sigue siendo lo que pide DEC-POS-059: instalar con Homebrew y sin
analítica; solo se precisa la fórmula.

## 1. Comprobar Homebrew

La Mac de «taller» tiene chip Apple (arm64) y Homebrew en `/opt/homebrew`. Homebrew es de **tu cuenta**, no de
«taller»: todo se hace desde tu cuenta, entrando con `su -l <tu cuenta>` desde la terminal de «taller» o abriendo una
sesión con ella. Nunca le cambies el dueño a Homebrew con `chown` hacia «taller».

```bash
su -l <tu cuenta>
uname -m             # debe decir arm64
which brew           # debe decir /opt/homebrew/bin/brew
```

Si `uname -m` dice `x86_64`, la Mac es Intel: Homebrew vive en `/usr/local/` y FFmpeg quedaría en
`/usr/local/opt/ffmpeg-full/bin/`. La skill solo conoce la ruta de Apple Silicon y diría «sin ffmpeg»: no sigas, y pide
una orden que cambie la ruta de la skill.

### Si Homebrew no está

Si `which brew` no responde nada, Homebrew no está instalado en tu cuenta. No lo instales desde una página que no sea
la oficial ni con un script que te pase un agente o un correo. Tienes dos caminos:

- Instalarlo tú, desde tu cuenta, con las instrucciones de [brew.sh](https://brew.sh), leyendo antes lo que te pide, y
  volver al paso 1.
- O no instalar FFmpeg por ahora. Los encargos de `editar-video` seguirán como «no ejecutado», «sin ffmpeg», y nada
  más cambia.

## 2. Instalar

Desde tu cuenta, sin analítica de Homebrew:

```bash
HOMEBREW_NO_ANALYTICS=1 brew install ffmpeg-full
```

Si quieres que Homebrew no mande analítica nunca, no solo en este comando: `brew analytics off`.

## 3. Anotar la ruta y comprobar

La skill usa siempre estas dos rutas absolutas, sin buscar en `PATH`:

- `/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg`
- `/opt/homebrew/opt/ffmpeg-full/bin/ffprobe`

Anota en tus notas la ruta y la versión que salgan aquí:

```bash
ls -l /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg /opt/homebrew/opt/ffmpeg-full/bin/ffprobe
/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg -version
/opt/homebrew/opt/ffmpeg-full/bin/ffprobe -version
filtros=$(/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg -hide_banner -filters | awk '{print $2}')
for f in ass drawtext overlay subtitles; do printf '%s\n' "$filtros" | grep -qx "$f" && echo "está $f" || echo "falta $f"; done
```

Las dos últimas líneas deben decir «está» para los cuatro filtros: `ass`, `drawtext`, `overlay` y `subtitles`. Si
alguno dice «falta», la skill dirá «sin ffmpeg».

Después, ya como «taller» (sal de tu cuenta con `exit`), comprueba que «taller» puede correrlos, sin instalar nada:

```bash
test -x /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg && test -x /opt/homebrew/opt/ffmpeg-full/bin/ffprobe && echo listo
/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg -version
```

Si no dice `listo`, «taller» no puede leer la carpeta de Homebrew. No lo arregles con `chown`: anótalo y pide una
orden.

## 4. Cargar la skill

La skill llega a NOTAS por un PR (`POS/referencia/antigravity/editar-video/SKILL.md`) con el texto de
[`skill-editar-video.md`](skill-editar-video.md), y la lista blanca de la skill de encargos, con el de
[`skill-encargos.md`](skill-encargos.md). Los fusionas tú. Hasta que estén las dos cosas, FFmpeg instalado y la skill
cargada, nada cambia.

## Cómo quitarlo

Desde tu cuenta:

```bash
su -l <tu cuenta>
brew uninstall ffmpeg-full
ls /opt/homebrew/opt/ffmpeg-full 2>/dev/null || echo quitado
```

Las dependencias que instaló `ffmpeg-full` se quedan. **Cuidado con `brew autoremove`:** no quita solo las de
`ffmpeg-full`, sino todas las dependencias huérfanas de tu Homebrew, también las que dejaron otras fórmulas. Si quieres
correrlo, primero mira qué quitaría, y córrelo solo si la lista no trae nada que uses:

```bash
brew autoremove --dry-run
```

Sin FFmpeg, los encargos de `editar-video` vuelven a «no ejecutado», «sin ffmpeg». Si además quieres sacar la skill,
quítala de la lista blanca por un PR en NOTAS.
