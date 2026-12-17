# Instalar `estudio-gemini` — pasos del propietario

El envoltorio [`estudio-gemini.sh`](estudio-gemini.sh) es la única puerta de la llave de Gemini hacia
`generate_video.py` de `gemini-omni-flash-api` (DEC-POS-058, orden ORD-POS-214,
[issue #471](https://github.com/jlpulido107-bit/PROJECT-OS/issues/471); la ajusta ORD-POS-218,
[issue #478](https://github.com/jlpulido107-bit/PROJECT-OS/issues/478), y ORD-POS-221,
[issue #485](https://github.com/jlpulido107-bit/PROJECT-OS/issues/485)). Si ya lo tenías instalado, al fusionar
ORD-POS-218 repite los pasos 2, 3 y 6 con la versión nueva y fija la huella nueva, que ya cubre toda la skill. Al
fusionar ORD-POS-221, repítelos otra vez: la skill no cambia, así que la huella es la misma que ya tenías, pero el
envoltorio nuevo trae la constante `VERSION_API` (ver «La versión de la API», abajo). Hasta que lo copies a `~/bin/estudio-gemini`
en «taller», nada cambia: sin envoltorio, el encargo es «sin envoltorio».

Todo lo de esta guía lo haces tú. Ningún agente instala el envoltorio, toca el llavero, define `GEMINI_API_KEY` ni
entra a Google Cloud. Aquí no va ninguna llave: ni en esta guía, ni en un issue, PR o NOTAS.

## Qué hace

```text
estudio-gemini video <prompt> [--duration 3..10] [--resolution 360p|720p] [--aspect-ratio 9:16|16:9]
                              [--output <ruta dentro de ~/estudio-salida>] [--strip-audio]
```

| Código | Cuándo | ¿Lee la llave? |
| --- | --- | --- |
| 2 | Cualquier otro uso: otra palabra en vez de `video`, otra opción (`--model`, `--batch`, `-i`…), `--opcion=valor`, un valor fuera de la lista o una ruta fuera de `~/estudio-salida` o con `..` | No |
| 4 | «skill cambió»: la huella de los `.py` de la carpeta `scripts` de la skill no es `HUELLA` (cambió, se añadió o se quitó cualquiera de ellos), `generate_video.py` no está entre ellos, `find`, `sort` o `shasum` fallan o no dan nada, o `HUELLA` no son 64 hexadecimales (vacía, por ejemplo) | No |
| 5 | «tope diario del envoltorio»: ya hubo 3 llamadas lanzadas hoy según la bitácora | No |
| 6 | «sin bitácora»: no pudo crear `~/estudio-gasto-bitacora/`, leer la fecha o anotar la llamada; no lanza Python (ver abajo) | No, salvo si falla al anotar la llamada, que va después de leerla |
| 3 | «sin llave»: `security` falló o devolvió vacío | Lo intenta |
| 7 | «falló la generación»: lanzó `generate_video.py` y este salió con un código distinto de 0. **Puede haber gasto**: la llamada ya quedó anotada con `0` en la bitácora | Sí |
| 0 | Lanzó `generate_video.py` y este salió con 0 | Sí |

El envoltorio ya no se convierte en Python: lo corre y espera su código (ORD-POS-218). Así un 2 a 6 siempre es un
rechazo del envoltorio, y nunca el código de Python, que llega como 7.

Las comprobaciones van en ese orden: argumentos, huella, tope y llave. Antes de todo, el envoltorio se reejecuta a sí
mismo con `exec -c /bin/bash -p` (interno de bash, también en el bash 3.2 de macOS): un bash nuevo con el entorno
vacío y sin trazas, que además apaga `-x`, `-v` y `allexport` (`set +x +v +a`). Así no le llega nada del que llama: ni variables con nombres raros
(`A-B`, `x.y`), ni funciones exportadas (`BASH_FUNC_…`), ni `SHELLOPTS`, `BASHOPTS`, `BASH_ENV`, `-x` o `-v`, y
`bash -x estudio-gemini …` no imprime la llave. Para no repetirse en bucle, la reejecución lleva como primer argumento
la marca fija `--estudio-gemini-entorno-vacio`, que el segundo proceso quita antes de validar los argumentos. Si
alguien la pone a mano, se quita igual toda variable exportada con nombre normal (o se deja de exportar, si es de solo
lectura como `SHELLOPTS`), y con `SHELLOPTS=allexport` tampoco se exportan las variables del envoltorio, porque
`set +a` lo apaga antes de todo; quien la ponga a propósito podría
pasar nombres raros (riesgo aceptado, DEC-POS-058 punto 7: el envoltorio frena errores, no a un adversario).

Después fija `HOME=/Users/taller` (la constante `CASA`), `PATH` (la constante `RUTA_FIJA`), `LANG` y
`GOOGLE_GENAI_API_VERSION` (la constante `VERSION_API`, `v1beta`), de modo que
`security`, `shasum`, `find`, `sort`, `date`, `mkdir` y Python corren con ese `HOME` y no con el del que llama. Al
final pone con `export` `GEMINI_API_KEY` y corre Python en un subproceso, con `exec` solo dentro de él, y espera su
código. `export` y `exec` son comandos internos de bash: ningún proceso recibe la llave en sus argumentos, y un `ps` no
la ve. Python arranca exactamente con `HOME`, `PATH`, `LANG`, `GOOGLE_GENAI_API_VERSION` y `GEMINI_API_KEY`, más
`SHLVL`, que bash pone solo: no trae nada del que llama. Aunque el que llama traiga `GOOGLE_GENAI_API_VERSION=v1`,
Python recibe `v1beta`. La llave nunca se imprime
ni se escribe en un archivo.

**Código 6, «sin bitácora».** La orden no lo nombra: lo añade el envoltorio para no lanzar nada que no quede anotado.
Sale con 6 si no puede crear `~/estudio-gasto-bitacora/`, si `date` falla o si no puede anotar la línea de la llamada
justo antes de lanzarla. Ese último caso ya leyó la llave, pero no la usa. Si aparece, revisa el dueño y los permisos
de `~/estudio-gasto-bitacora/` (debe poder escribir «taller») y el espacio en disco, y vuelve a probar con el paso 6.

**La bitácora** es `~/estudio-gasto-bitacora/llamadas.tsv`, una línea por decisión, separada por tabuladores: fecha y
hora, duración, resolución (`-` si no se dio) y código (`0` lanzada, `3` sin llave, `5` tope). Los usos rechazados
con 2 no se anotan, y una llamada que sale con 7 queda con su `0`, porque se lanzó. No lleva la llave ni el prompt. El
tope cuenta solo las líneas de hoy con código `0`, también una última línea sin salto final y las líneas con CRLF (por
si alguien la editó a mano); si la última no tenía salto, el envoltorio lo pone antes de anotar.

El envoltorio es compatible con el bash 3.2 de macOS (`/bin/bash`): no usa nada de bash 4 o posterior, y una prueba lo
vigila.

## 1. Antes: ¿«taller» es administrador?

En «taller»:

```bash
id -Gn
```

- **Si la lista trae `admin`** (así estaba el 2026-12-16, según DEC-POS-058): los procesos de «taller» pueden saltarse
  el envoltorio. Es un barandal contra errores, y el control real del gasto es el del paso 5 (punto 7 de DEC-POS-058).
  El candado 2a de [`candados.md`](../mac/candados.md) pide una cuenta estándar: cuando la corrijas, repite el paso 3.
- **Si no trae `admin`:** instálalo con dueño root, como en el paso 3, para que «taller» no lo pueda cambiar.

En los dos casos el paso 3 es el mismo; lo que cambia es cuánto protege.

## 2. Ajustar las constantes

Descarga la versión fusionada de [`estudio-gemini.sh`](estudio-gemini.sh), léela entera y ajusta solo el bloque de
constantes del inicio. Todas son rutas absolutas: el envoltorio no busca nada en `PATH`.

| Constante | Valor |
| --- | --- |
| `CASA` | La carpeta de «taller», `/Users/taller`. Es el `HOME` fijo con el que corren `security`, `shasum`, `date`, `mkdir` y Python; el `HOME` del que llama no cuenta. |
| `PYTHON` | El intérprete con el que corre la skill, con ruta absoluta. Búscalo en «taller» con `command -v python3` y comprueba que es el que tiene sus dependencias. Con `-E`, Python ignora `PYTHONPATH`. |
| `SCRIPTS` | La carpeta `scripts` de la skill: `/Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts`, si está ahí. La huella cubre todos sus `.py`. |
| `SCRIPT` | `generate_video.py`, dentro de `SCRIPTS`: `/Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts/video/generate_video.py`, si está ahí. |
| `SALIDA` | `/Users/taller/estudio-salida` (`~/estudio-salida`). |
| `BITACORA` | `/Users/taller/estudio-gasto-bitacora` (`~/estudio-gasto-bitacora`). |
| `HUELLA` | La huella de todos los `.py` de `SCRIPTS`, de abajo. |
| `SECURITY`, `SHASUM`, `DATE`, `MKDIR`, `FIND`, `SORT` | `/usr/bin/security`, `/usr/bin/shasum`, `/bin/date`, `/bin/mkdir`, `/usr/bin/find`, `/usr/bin/sort`: ya traen las de macOS. |
| `VERSION_API` | `v1beta`. Es la versión de la API de Gemini que usa `generate_video.py`; va a Python como `GOOGLE_GENAI_API_VERSION`. No es una ruta. Déjala así salvo que la comprobación de abajo diga otra cosa. |
| `RUTA_FIJA` | El `PATH` de todo lo que lanza, Python incluido: `/usr/bin:/bin:/opt/homebrew/opt/ffmpeg-full/bin`. El último es el `ffmpeg` completo de Homebrew que hay en «taller» (POS · Ideas, 2026-12-16), por si un script de la skill lo llama por su nombre. Compruébalo abajo. |

**¿La skill llama a `ffmpeg`?** Antes de fijar la huella, busca en todos sus scripts, no solo en
`generate_video.py`, porque la skill de medios trae más:

```bash
grep -rn -E "ffmpeg|ffprobe|subprocess|os\.system|shutil\.which" /Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts --include='*.py'
ls -l /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg
```

- Si el `grep` no imprime nada, ningún script lanza programas: `RUTA_FIJA` puede quedarse así.
- Si llama `ffmpeg` (o `ffprobe`) por su nombre, lo encuentra en `/opt/homebrew/opt/ffmpeg-full/bin`, que el `ls`
  confirma. Si el `ls` dice que no existe, busca la ruta real con `ls -d /opt/homebrew/opt/ffmpeg*/bin` y ponla en
  `RUTA_FIJA` en lugar de esa; sin ella, una llamada con `--strip-audio` podría fallar **después** de gastar (sale
  con 7).
- Si lo llama con una ruta absoluta, comprueba que esa ruta existe en «taller».
- Si lanza otro programa, comprueba que está en una carpeta de `RUTA_FIJA`, o añádela.

**La versión de la API (ORD-POS-221).** `generate_video.py` crea el cliente de `google-genai` sin `api_version`, y
`google-genai` la toma de la variable `GOOGLE_GENAI_API_VERSION`; sin ella usa `v1`. El 2026-12-17, BOT-042 salió con 7
por un 404 de Gemini: «Model 'gemini-omni-1.2-flash' not found… set the API version to 'v1beta'». Ese modelo hoy solo
existe en `v1beta`. Por eso el envoltorio fija `GOOGLE_GENAI_API_VERSION` desde la constante `VERSION_API`, sin
tocar el script de la skill (lo protege la huella) y sin tomarla nunca del que llama.

Para comprobar en qué versión está el modelo, en «taller». Listar modelos no genera nada ni gasta; la llave va por la
entrada estándar de `curl`, así que no se imprime ni aparece en `ps`:

```bash
for version in v1beta v1; do
  printf '%s: ' "$version"
  security find-generic-password -s antigravity-estudio-gemini -w \
    | sed 's/^/x-goog-api-key: /' \
    | curl -sS -H @- "https://generativelanguage.googleapis.com/$version/models?pageSize=1000" \
    | grep -c '"models/gemini-omni-1.2-flash"'
done
```

Cada línea dice cuántas veces aparece el modelo en esa versión: `v1beta: 1` y `v1: 0` es lo que había el 2026-12-17,
y entonces `VERSION_API` se queda en `v1beta`. Si un día aparece en `v1` y quieres usarla, cambia la constante y
reinstala (paso 3). Si las dos dicen `0`, el modelo cambió de nombre: no reinstales y revisa la skill.

**La huella**, después de leer todos los `.py` de la carpeta `scripts` y estar conforme con ellos. Es el sha256 de las
líneas «sha256  ruta» de cada `.py`, en orden fijo de ruta; el envoltorio hace lo mismo. En «taller», este comando
exacto:

```bash
find /Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts -name '*.py' \( -type f -o -type l \) | LC_ALL=C sort | while IFS= read -r archivo; do shasum -a 256 "$archivo"; done | shasum -a 256
```

Copia solo la primera columna (64 hexadecimales; la segunda es `-`) en `HUELLA`. La ruta de la carpeta tiene que ser
la misma que pones en `SCRIPTS`, letra por letra, porque entra en la huella. Si cambia, se añade o se quita
cualquier `.py` de la carpeta, el envoltorio dirá «skill cambió» (sale con 4) hasta que vuelvas a leerlos y fijes la
huella nueva.

## 3. Instalar con dueño root y `chmod 755`

Desde tu cuenta de propietario, con el archivo ya ajustado (aquí, `estudio-gemini.sh` en la carpeta actual):

```bash
sudo mkdir -p /Users/taller/bin
sudo chown root:wheel /Users/taller/bin
sudo chmod 755 /Users/taller/bin
sudo cp estudio-gemini.sh /Users/taller/bin/estudio-gemini
sudo chown root:wheel /Users/taller/bin/estudio-gemini
sudo chmod 755 /Users/taller/bin/estudio-gemini
```

La carpeta también va con dueño root: si fuera de «taller», «taller» podría borrar el archivo y poner otro con el mismo
nombre. Si `~/bin` ya tenía otros scripts de «taller» (como el del `git pull` horario), siguen funcionando: root solo
le quita a «taller» el poder de cambiar lo que hay ahí.

**Qué protege y qué no.** El dueño root impide que «taller» edite `~/bin/estudio-gemini` o lo cambie por otro archivo
*dentro* de esa carpeta. No impide más: `/Users/taller` es de «taller», así que «taller» puede renombrar `~/bin`
entera y crear otra `~/bin` suya con otro `estudio-gemini`; tampoco protege los scripts de la skill (ahí avisa la
huella, con 4) ni la bitácora, que «taller» puede borrar; y si «taller» es administrador, nada de esto lo frena. Es un
barandal contra errores, no contra un proceso de «taller» que quiera saltárselo. **El freno real del gasto es la llave
restringida con su cuota** (paso 5), más la conciliación del paso 7.

Para que la llame Antigravity, `~/bin/estudio-gemini` es la ruta que usa la skill de encargos (la cambia ORD-POS-215).

## 4. `GEMINI_API_KEY` fuera de los perfiles de la shell

La llave solo debe existir en el llavero y en el proceso que lanza el envoltorio. En «taller», esto no debe imprimir
nada:

```bash
grep -n GEMINI_API_KEY ~/.zshrc ~/.zprofile ~/.zshenv ~/.bashrc ~/.bash_profile ~/.profile /etc/zshrc /etc/profile 2> /dev/null
launchctl getenv GEMINI_API_KEY
env | grep -c GEMINI_API_KEY
```

El último debe decir `0`. Si algo aparece, bórralo de ese perfil y abre una Terminal nueva.

## 5. La llave restringida y la cuota en Google Cloud

Antes de la primera corrida (punto 5 de DEC-POS-058), en la consola de Google Cloud, con tu cuenta:

1. En *APIs y servicios → Credenciales*, abre la llave del Estudio y, en *Restricciones de API*, restringe la llave
   solo a la API de Gemini (Generative Language API).
2. En *IAM y administración → Cuotas*, pon una cuota diaria de solicitudes a esa API con una cifra concreta, y anota
   la cifra y la fecha en la hoja «Estudio > Gasto».
3. Si tienes presupuesto con alertas en la facturación, que avise por debajo del tope del mes del Estudio.

Esto es lo que frena el gasto aunque algo se salte el envoltorio: la llave restringida con su cuota es el freno real,
no `~/bin` ni el tope diario del envoltorio.

## 6. Probar sin gastar

En «taller», después de instalar:

```bash
~/bin/estudio-gemini otra; echo $?
~/bin/estudio-gemini video prueba --duration 11; echo $?
~/bin/estudio-gemini video prueba --model otro; echo $?
```

Cada una sale con 2 y el mensaje «uso no permitido», sin leer el llavero (no aparece el aviso de acceso al llavero).
Ninguna llama a Gemini ni gasta. La primera llamada válida ya es una corrida con gasto: hazla solo dentro de un
encargo, con los topes de la [skill de encargos](skill-encargos.md).

Si quieres ver la huella sin gastar: cambia un carácter de `HUELLA` en una copia del envoltorio fuera de `~/bin`,
córrela con `video prueba` y debe salir con 4, «skill cambió». Con la huella correcta no lo pruebes así: ya lanzaría.

## 7. Conciliar después de cada corrida

Tras cada corrida, concilia tres cosas:

- las líneas con código `0` de `~/estudio-gasto-bitacora/llamadas.tsv`, también las de llamadas que salieron con 7
  («falló la generación»), que Antigravity registra en «Estudio > Gasto» con su costo estimado;
- lo que marca la consola de Google Cloud (solicitudes y costo del día);
- lo anotado en «Estudio > Gasto».

Si no cuadran, no hay otra corrida hasta aclararlo (DEC-POS-058, punto 5).

## Revertir

Para quitar el envoltorio, desde tu cuenta:

```bash
sudo rm /Users/taller/bin/estudio-gemini
```

Sin él, ningún encargo de video corre: quedan «sin envoltorio». Para cortar el gasto del todo, además deshabilita la
llave en Google Cloud o borra la entrada `antigravity-estudio-gemini` del llavero. La bitácora
`~/estudio-gasto-bitacora/` se queda: es el registro de lo que ya se gastó.
