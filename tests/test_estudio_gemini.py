"""docs/antigravity/estudio-gemini.sh (ORD-POS-214, DEC-POS-058) con falsos: nunca toca el llavero ni Gemini.

Cada prueba corre una copia del envoltorio cuyas constantes apuntan a falsos en una carpeta temporal: `security`
devuelve una llave falsa, `shasum` calcula la huella con hashlib, `date` y `mkdir` delegan en los reales y `python`
solo anota sus argumentos y su entorno. Cada falso anota sus argumentos en `procesos.log`, para ver que ningún proceso
lanzado recibe la llave en ellos (DEC-POS-058, punto 2). El PATH del que llama es una carpeta vacía, así que cualquier
comando buscado en PATH fallaría.

Cada comprobación tiene además una mutación del envoltorio que la hace fallar (`MUTACIONES`): así se ve que la prueba
mira lo que dice mirar.

ORD-POS-218: la huella cubre todos los .py de la carpeta de scripts de la skill (`huella_de`), RUTA_FIJA es una
constante con el ffmpeg completo de Homebrew, la reejecución apaga allexport, el tope cuenta una última línea sin salto
y las líneas con CRLF, y el envoltorio ya no hace exec de Python: si Python sale con otro código que 0, sale con 7.

ORD-POS-221: Python recibe además GOOGLE_GENAI_API_VERSION=v1beta, de la constante VERSION_API, nunca del que llama
(el entorno del que llama trae GOOGLE_GENAI_API_VERSION=v1 en todas las pruebas).
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENVOLTORIO = ROOT / "docs" / "antigravity" / "estudio-gemini.sh"
GUIA = ROOT / "docs" / "antigravity" / "instalar-estudio-gemini.md"
BASH = shutil.which("bash")
LLAVE = "LLAVE-FALSA-7f3a9c"
PROMPT = "un vaso de agua sobre una mesa"
CONSTANTES = ("CASA", "PYTHON", "SCRIPTS", "SCRIPT", "SALIDA", "BITACORA", "HUELLA", "SECURITY", "SHASUM", "DATE",
              "MKDIR", "FIND", "SORT", "RUTA_FIJA")
RUTA_FIJA = "/usr/bin:/bin:/opt/homebrew/opt/ffmpeg-full/bin"
VERSION_API = "v1beta"
PERMITIDAS = {"HOME", "PATH", "LANG", "GOOGLE_GENAI_API_VERSION", "GEMINI_API_KEY"}
# bash crea SHLVL al hacer `exec` (adjust_shell_level), aunque se haya quitado: es la única que se tolera, numérica.
DE_BASH = {"SHLVL"}
# Construcciones de bash 4 o posterior que el bash 3.2 de macOS no tiene.
BASH4 = [
    (r"\b(declare|typeset|local)\s+-[a-zA-Z]*[AnN]", "arreglo asociativo o nameref (declare -A / -n)"),
    (r"\b(mapfile|readarray|coproc)\b", "mapfile, readarray o coproc"),
    (r"\$\{[^}]*(,,|\^\^|[^:],\}|\^\})", "${var,,} o ${var^^}"),
    (r"\$\{[^}]*@[QEPAaKkUuL]\}", "${var@Q}"),
    (r"\|&", "|&"),
    (r"&>>", "&>>"),
    (r";;&|;&", ";;& o ;&"),
    (r"\b(globstar|lastpipe)\b", "shopt globstar o lastpipe"),
    (r"\bdeclare\s+-g\b", "declare -g"),
    (r"\bwait\s+-n\b", "wait -n"),
    (r"\[\[?\s+-v\s", "test -v"),
    (r"%\(", "printf %(...)T"),
    (r"\$\{\w+\[-\d", "índice negativo"),
    (r"\bEPOCH(SECONDS|REALTIME)\b", "EPOCHSECONDS"),
    (r"\{[^{}\s]*\.\.[^{}\s]*\.\.[^{}\s]*\}", "{a..b..paso}"),
]

SECURITY_FALSO = f"""#!{BASH}
printf '%s\\n' "$*" >> "{{dir}}/security.llamadas"
printf '%s\\n' "${{HOME-SIN_HOME}}" > "{{dir}}/security.home"
printf 'security %s\\n' "$*" >> "{{dir}}/procesos.log"
modo=""
[ -f "{{dir}}/security.modo" ] && read -r modo < "{{dir}}/security.modo"
case "$modo" in
  falla) echo "security: no encontrada" >&2; exit 44 ;;
  vacia) exit 0 ;;
  *) printf '%s\\n' "{LLAVE}" ;;
esac
"""
SHASUM_FALSO = f"""#!{sys.executable}
import hashlib, os, sys
args = sys.argv[1:]
with open("{{dir}}/procesos.log", "a") as f:
    f.write("shasum " + " ".join(args) + "\\n")
if os.path.exists("{{dir}}/shasum.falla"):
    sys.exit(1)
assert args[:2] == ["-a", "256"] and len(args) in (2, 3), args
if len(args) == 2:
    print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest() + "  -")
else:
    with open(args[2], "rb") as f:
        print(hashlib.sha256(f.read()).hexdigest() + "  " + args[2])
"""
PYTHON_FALSO = f"""#!{sys.executable}
import json, os, sys
with open("{{dir}}/procesos.log", "a") as f:
    f.write("python " + " ".join(sys.argv[1:]) + "\\n")
# El entorno con el que arrancó el proceso: Python puede añadir LC_CTYPE al arrancar (PEP 538), el envoltorio no.
try:
    with open("/proc/self/environ", "rb") as f:
        env = dict(v.decode().split("=", 1) for v in f.read().split(b"\\0") if v)
except OSError:
    env = dict(os.environ)
with open("{{dir}}/python.json", "w") as f:
    json.dump({{"argv": sys.argv[1:], "env": env}}, f)
print("python falso: listo")
codigo = "0"
if os.path.exists("{{dir}}/python.codigo"):
    with open("{{dir}}/python.codigo") as f:
        codigo = f.read().strip()
sys.exit(int(codigo))
"""



def delegado(nombre, real):
    """Falso que anota sus argumentos y luego corre el comando real."""
    return f"""#!{BASH}
printf '{nombre} %s\\n' "$*" >> "{{dir}}/procesos.log"
exec {real} "$@"
"""


def huella_de(carpeta):
    """La huella de la guía: sha256 de las líneas «sha256  ruta» de cada .py de la carpeta, por ruta en orden de bytes."""
    rutas = sorted((str(r) for r in Path(carpeta).rglob("*.py")), key=lambda r: r.encode())
    lineas = "".join(f"{hashlib.sha256(Path(r).read_bytes()).hexdigest()}  {r}\n" for r in rutas)
    return hashlib.sha256(lineas.encode()).hexdigest()


def con_constantes(texto, valores):
    for nombre, valor in valores.items():
        texto, n = re.subn(rf'^{nombre}="[^"\n]*"$', f'{nombre}="{valor}"', texto, count=1, flags=re.M)
        assert n == 1, f"falta la constante {nombre}"
    return texto


class Banco:
    """Una copia del envoltorio con falsos, en su propia carpeta temporal."""

    def __init__(self, fuente, huella=None):
        self.dir = Path(tempfile.mkdtemp())
        self.casa = self.dir / "casa"
        self.salida = self.casa / "estudio-salida"
        self.bitacora = self.casa / "estudio-gasto-bitacora"
        self.registro = self.bitacora / "llamadas.tsv"
        # La carpeta de scripts de la skill: generate_video.py y otros .py, que también entran en la huella.
        self.scripts = self.dir / "scripts"
        self.script = self.scripts / "video" / "generate_video.py"
        self.otro = self.scripts / "image" / "generate_image.py"
        self.casa.mkdir()
        for ruta, texto in ((self.script, "print('generate_video real: no debe correr')\n"),
                            (self.otro, "print('generate_image')\n"), (self.scripts / "Comun.py", "X = 1\n"),
                            (self.scripts / "video" / "a_util.py", "Y = 2\n"), (self.scripts / "LEEME.md", "no\n")):
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(texto)
        falsos = {}
        for nombre, plantilla in (("security", SECURITY_FALSO), ("shasum", SHASUM_FALSO), ("python", PYTHON_FALSO),
                                  ("date", delegado("date", shutil.which("date"))),
                                  ("mkdir", delegado("mkdir", shutil.which("mkdir"))),
                                  ("find", delegado("find", shutil.which("find"))),
                                  ("sort", delegado("sort", shutil.which("sort")))):
            ruta = self.dir / f"{nombre}-falso"
            ruta.write_text(plantilla.replace("{dir}", str(self.dir)))
            ruta.chmod(0o755)
            falsos[nombre] = ruta
        self.vacio = self.dir / "path-vacio"
        self.vacio.mkdir()
        self.copia = self.dir / "estudio-gemini"
        self.copia.write_text(con_constantes(fuente, {
            "CASA": self.casa, "PYTHON": falsos["python"], "SCRIPTS": self.scripts, "SCRIPT": self.script,
            "SALIDA": self.salida, "BITACORA": self.bitacora,
            "HUELLA": huella_de(self.scripts) if huella is None else huella,
            "SECURITY": falsos["security"], "SHASUM": falsos["shasum"], "DATE": falsos["date"],
            "MKDIR": falsos["mkdir"], "FIND": falsos["find"], "SORT": falsos["sort"]}))
        self.copia.chmod(0o755)

    def fijar_huella(self, valor):
        self.copia.write_text(con_constantes(self.copia.read_text(), {"HUELLA": valor}))

    def limpiar(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def correr(self, *args, extra=None, directo=False, opciones=()):
        """Corre la copia con «bash [opciones] copia» o, con `directo`, por su shebang (#!/bin/bash -p).
        El entorno incluye variables con el nombre de constantes del envoltorio: no deben llegar a Python."""
        entorno = {"PATH": str(self.vacio), "HOME": "/tmp/home-del-que-llama", "GEMINI_API_KEY": "llave-del-que-llama",
                   "SECRETO_AJENO": "no-debe-pasar", "PYTHONPATH": str(self.dir), "SALIDA": "/tmp/fuera",
                   "SCRIPT": "/tmp/otro.py", "SHLVL": "7", "PWD": str(self.dir), "GOOGLE_GENAI_API_VERSION": "v1",
                   "VERSION_API": "v1"}
        entorno.update(extra or {})
        orden = [str(self.copia)] if directo else [BASH, *opciones, str(self.copia)]
        return subprocess.run([*orden, *map(str, args)], env=entorno, capture_output=True, text=True, timeout=30)

    def llamadas_security(self):
        ruta = self.dir / "security.llamadas"
        return ruta.read_text().splitlines() if ruta.exists() else []

    def procesos(self):
        ruta = self.dir / "procesos.log"
        return ruta.read_text().splitlines() if ruta.exists() else []

    def python(self):
        ruta = self.dir / "python.json"
        return json.loads(ruta.read_text()) if ruta.exists() else None

    def lineas_bitacora(self):
        return self.registro.read_text().splitlines() if self.registro.exists() else []

    def hoy(self, dias=0):
        return subprocess.run(["date", "-d", f"{dias} days", "+%Y-%m-%d"], capture_output=True, text=True,
                              env={"PATH": "/usr/bin:/bin"}, check=True).stdout.strip()


# --- Comprobaciones. Cada una recibe el texto del envoltorio y falla con AssertionError. ---

def lanzar_ok(fuente):
    """Con todo bien: Python recibe la llave solo en el entorno, con las 5 variables permitidas y nada más."""
    b = Banco(fuente)
    try:
        salida = b.salida / "encargo-1" / "video.mp4"
        r = b.correr("video", PROMPT, "--duration", "8", "--resolution", "720p", "--aspect-ratio", "9:16",
                     "--output", salida, "--strip-audio")
        assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
        p = b.python()
        assert p is not None, "no se lanzó Python"
        assert PERMITIDAS <= set(p["env"]) <= PERMITIDAS | DE_BASH, sorted(p["env"])
        assert p["env"].get("SHLVL", "0").isdigit() and p["env"].get("SHLVL") != "7", p["env"].get("SHLVL")
        assert p["env"]["GEMINI_API_KEY"] == LLAVE, "la llave del entorno no es la del llavero"
        assert p["env"]["HOME"] == str(b.casa) and p["env"]["PATH"] == RUTA_FIJA, p["env"]
        assert (b.dir / "security.home").read_text().strip() == str(b.casa), "security no corre con HOME fijo"
        assert p["env"]["LANG"] == "en_US.UTF-8", p["env"]
        assert p["env"]["GOOGLE_GENAI_API_VERSION"] == VERSION_API, p["env"]
        assert p["argv"] == ["-E", str(b.script), PROMPT, "--duration", "8", "--resolution", "720p",
                             "--aspect-ratio", "9:16", "--output", str(salida), "--strip-audio"], p["argv"]
        assert b.llamadas_security() == ["find-generic-password -s antigravity-estudio-gemini -w"], \
            b.llamadas_security()
        for donde, texto in (("argumentos", "\n".join(p["argv"])), ("stdout", r.stdout), ("stderr", r.stderr),
                             ("bitácora", b.registro.read_text() if b.registro.exists() else "")):
            assert LLAVE not in texto, f"la llave aparece en {donde}"
            assert "llave-del-que-llama" not in texto, f"la variable del que llama aparece en {donde}"
    finally:
        b.limpiar()


def sin_llave_en_argumentos(fuente):
    """Ningún proceso que lanza el envoltorio (security, shasum, find, sort, date, mkdir, python) recibe la llave en sus
    argumentos, y todos son los falsos: no se lanza nada más."""
    b = Banco(fuente)
    try:
        r = b.correr("video", PROMPT, "--duration", "4", "--output", b.salida / "a.mp4")
        assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
        procesos = b.procesos()
        nombres = [l.split(" ", 1)[0] for l in procesos]
        assert nombres[-1] == "python" and {"security", "shasum", "find", "sort", "date", "mkdir"} <= set(nombres), \
            procesos
        assert set(nombres) <= {"security", "shasum", "find", "sort", "date", "mkdir", "python"}, procesos
        for linea in procesos:
            assert LLAVE not in linea, f"la llave va en los argumentos de: {linea.split(' ', 1)[0]}"
        assert b.python()["env"]["GEMINI_API_KEY"] == LLAVE, "la llave no llegó a Python"
    finally:
        b.limpiar()


def compatible_bash_32(fuente):
    """Sin construcciones de bash 4 o posterior (fuera de comentarios): el de «taller» es el bash 3.2 de macOS."""
    codigo = "\n".join(l for l in fuente.splitlines() if not l.lstrip().startswith("#"))
    for patron, que in BASH4:
        hallado = re.search(patron, codigo)
        assert not hallado, f"{que}: {hallado.group(0)!r}"


def lanzar_minimo(fuente):
    """Solo el prompt: Python recibe solo el prompt y la bitácora anota «-» en duración y resolución."""
    b = Banco(fuente)
    try:
        r = b.correr("video", PROMPT)
        assert r.returncode == 0, (r.returncode, r.stderr)
        assert b.python()["argv"] == ["-E", str(b.script), PROMPT], b.python()["argv"]
        campos = b.lineas_bitacora()[0].split("\t")
        assert campos[1:] == ["-", "-", "0"], campos
    finally:
        b.limpiar()


def bitacora_sin_llave_ni_prompt(fuente):
    """La bitácora anota fecha, duración, resolución y código antes de lanzar, sin la llave ni el prompt."""
    b = Banco(fuente)
    try:
        r = b.correr("video", PROMPT, "--duration", "5", "--resolution", "360p")
        assert r.returncode == 0, (r.returncode, r.stderr)
        lineas = b.lineas_bitacora()
        assert len(lineas) == 1, lineas
        campos = lineas[0].split("\t")
        assert len(campos) == 4, campos
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{4}", campos[0]), campos
        assert campos[0].startswith(b.hoy()), campos
        assert campos[1:] == ["5", "360p", "0"], campos
        texto = b.registro.read_text()
        assert LLAVE not in texto and PROMPT not in texto and "vaso" not in texto, texto
    finally:
        b.limpiar()


def rechaza(fuente, args, codigo, mensaje=None, previo=None):
    """`args` sale con `codigo` sin lanzar Python; con 2, 4 o 5 sin llamar a `security`; la llave no sale."""
    b = Banco(fuente)
    try:
        if previo:
            previo(b)
        # «SALIDA» en un argumento se cambia por la carpeta de salida de esta copia.
        args = [a.replace("SALIDA", str(b.salida)) for a in args]
        r = b.correr(*args)
        assert r.returncode == codigo, (args, r.returncode, r.stdout, r.stderr)
        assert b.python() is None, f"{args}: se lanzó Python"
        if codigo in (2, 4, 5):
            assert b.llamadas_security() == [], f"{args}: llamó a security"
        if codigo == 2:
            assert not b.bitacora.exists(), f"{args}: un uso no permitido tocó la bitácora"
        if mensaje:
            assert mensaje in r.stderr, (mensaje, r.stderr)
        assert LLAVE not in r.stdout + r.stderr, "la llave aparece en la salida"
    finally:
        b.limpiar()


VALIDO = ["video", PROMPT]
USOS_NO_PERMITIDOS = [
    ["otra"], [], ["video"], ["video", ""], ["video", "--model", "x"], ["video", "-x"],
    VALIDO + ["--model", "veo"], VALIDO + ["--batch"], VALIDO + ["--batch", "x"], VALIDO + ["--prompts-file", "p"],
    VALIDO + ["--concurrency", "2"], VALIDO + ["-i", "foto.png"], VALIDO + ["-f", "a.png"], VALIDO + ["-l", "b.png"],
    VALIDO + ["-v", "v.mp4"], VALIDO + ["-e", "x"], VALIDO + ["-vr", "x"], VALIDO + ["--task", "x"],
    VALIDO + ["--timeout", "9"], VALIDO + ["--previous-interaction-id", "x"], VALIDO + ["-o", "SALIDA/a.mp4"],
    VALIDO + ["-a"], VALIDO + ["--output=/tmp/x"], VALIDO + ["--duration=5"], VALIDO + ["--duration", "11"],
    VALIDO + ["--duration", "2"], VALIDO + ["--duration", "15"], VALIDO + ["--duration", "08"],
    VALIDO + ["--duration", "5.5"], VALIDO + ["--duration"], VALIDO + ["--duration", "5", "--duration", "6"],
    VALIDO + ["--resolution", "1080p"], VALIDO + ["--resolution", "4k"], VALIDO + ["--aspect-ratio", "1:1"],
    VALIDO + ["--output", "/tmp/x"], VALIDO + ["--output", "SALIDA/../fuera.mp4"], VALIDO + ["--output", "SALIDA"],
    VALIDO + ["--output", "SALIDA/"], VALIDO + ["--output", "SALIDA-otra/a.mp4"], VALIDO + ["--output", "a.mp4"],
    VALIDO + ["--strip-audio", "--strip-audio"], VALIDO + ["otro prompt"], ["Video", PROMPT],
]


def usos_no_permitidos(fuente, casos=USOS_NO_PERMITIDOS):
    """Cada uso fuera de la lista cerrada sale con 2, sin llamar a `security` ni tocar la bitácora."""
    for caso in casos:
        rechaza(fuente, caso, 2, "uso no permitido")


def huella_cambiada(fuente):
    """Si generate_video.py cambió después de fijar la huella, sale con 4, «skill cambió», sin leer la llave."""
    rechaza(fuente, VALIDO, 4, "skill cambió", previo=lambda b: b.script.write_text("print('otro')\n"))


def script_ausente(fuente):
    """Sin generate_video.py entre los .py de la carpeta, sale con 4 sin leer la llave, aunque HUELLA sea la huella
    de los .py que quedan: el script que se lanza tiene que estar en la huella."""
    def previo(b):
        b.script.unlink()
        b.fijar_huella(huella_de(b.scripts))
    rechaza(fuente, VALIDO, 4, "skill cambió", previo=previo)


def huella_de_toda_la_skill(fuente):
    """ORD-POS-218, criterio 2: con la huella de toda la carpeta lanza; si cambia otro .py de la skill, o aparece uno
    nuevo en una subcarpeta, sale con 4 sin leer la llave. Un archivo que no es .py no cuenta."""
    b = Banco(fuente)
    try:
        (b.scripts / "LEEME.md").write_text("otro texto\n")
        r = b.correr(*VALIDO)
        assert r.returncode == 0, ("con la huella de toda la carpeta no lanza", r.returncode, r.stderr)
    finally:
        b.limpiar()
    rechaza(fuente, VALIDO, 4, "skill cambió", previo=lambda b: b.otro.write_text("print('cambiado')\n"))
    rechaza(fuente, VALIDO, 4, "skill cambió", previo=lambda b: b.scripts.joinpath("audio", "nuevo.py").parent.mkdir()
            or b.scripts.joinpath("audio", "nuevo.py").write_text("Z = 3\n"))


def _llena(b, lineas):
    b.bitacora.mkdir(parents=True, exist_ok=True)
    b.registro.write_text("".join("\t".join(l) + "\n" for l in lineas))


def tope_diario(fuente):
    """Con 3 llamadas lanzadas hoy en la bitácora, sale con 5, «tope diario del envoltorio», sin leer la llave."""
    def previo(b):
        _llena(b, [(f"{b.hoy()}T0{h}:00:00-0600", "5", "720p", "0") for h in (1, 2, 3)])
    rechaza(fuente, VALIDO, 5, "tope diario del envoltorio", previo=previo)


def tope_solo_cuenta_hoy_y_lanzadas(fuente):
    """Las llamadas de ayer y los rechazos de hoy no cuentan: con 2 lanzadas hoy, la tercera sí corre."""
    b = Banco(fuente)
    try:
        _llena(b, [(f"{b.hoy(-1)}T0{h}:00:00-0600", "5", "720p", "0") for h in (1, 2, 3)]
               + [(f"{b.hoy()}T04:00:00-0600", "-", "-", c) for c in ("3", "5")]
               + [(f"{b.hoy()}T0{h}:00:00-0600", "5", "720p", "0") for h in (5, 6)])
        r = b.correr(*VALIDO)
        assert r.returncode == 0, (r.returncode, r.stderr)
        assert b.python() is not None, "no se lanzó la tercera llamada del día"
        r = b.correr(*VALIDO)
        assert r.returncode == 5, ("la cuarta llamada del día no se frenó", r.returncode, r.stderr)
    finally:
        b.limpiar()


def sin_llave(fuente):
    """Si `security` falla o devuelve vacío, sale con 3, «sin llave», sin lanzar Python."""
    for modo in ("falla", "vacia"):
        rechaza(fuente, VALIDO, 3, "sin llave", previo=lambda b, m=modo: (b.dir / "security.modo").write_text(m))


def constantes_al_inicio(fuente):
    """Las constantes van al inicio, con los valores por omisión de la orden, y los comandos por ruta absoluta."""
    cabeza = fuente.split("# --- Fin de las constantes. ---", 1)[0]
    for nombre in CONSTANTES:
        assert re.search(rf'^{nombre}="/', cabeza, re.M) or nombre == "HUELLA", f"falta {nombre} al inicio"
    assert re.search(r'^HUELLA="[^"]+"$', cabeza, re.M), "falta HUELLA al inicio"
    assert re.search(r'^SALIDA="[^"]*/estudio-salida"$', cabeza, re.M), "SALIDA no es ~/estudio-salida"
    assert re.search(r'^BITACORA="[^"]*/estudio-gasto-bitacora"$', cabeza, re.M), "BITACORA no es ~/estudio-gasto-bitacora"
    assert re.search(r'^SECURITY="/usr/bin/security"$', cabeza, re.M), "security sin ruta absoluta"
    assert re.search(r'^SHASUM="/usr/bin/shasum"$', cabeza, re.M), "shasum sin ruta absoluta"
    # ORD-POS-218, criterio 1: RUTA_FIJA vive en el bloque de constantes, con el ffmpeg completo de Homebrew.
    assert re.search(rf'^RUTA_FIJA="{re.escape(RUTA_FIJA)}"$', cabeza, re.M), "RUTA_FIJA fuera de las constantes"
    cuerpo = fuente.split("# --- Fin de las constantes. ---", 1)[1]
    assert "RUTA_FIJA=" not in cuerpo, "RUTA_FIJA se redefine fuera de las constantes"
    # ORD-POS-218, criterio 5: Python corre sin exec y el envoltorio espera su código.
    assert re.search(r'^\( exec "\$PYTHON" -E "\$SCRIPT" "\$\{argumentos\[@\]\}" \)$', cuerpo, re.M), \
        "no lanza PYTHON -E SCRIPT en un subproceso"
    assert not re.search(r'^\s*exec\b[^\n]*\$PYTHON', cuerpo, re.M), "vuelve el exec de Python"
    assert not re.search(r"\benv\b\s+-i|\$ENV\b", cuerpo), "lanza con env"
    for comando in ("security", "shasum", "python3", "date", "mkdir", "env", "find", "sort"):
        sueltos = [l for l in cuerpo.splitlines()
                   if re.match(rf"\s*(exec\s+)?{comando}\b", l) or re.search(rf"\$\(\s*{comando}\b", l)]
        assert not sueltos, f"{comando} se busca en PATH: {sueltos}"


# Entradas que un bucle con `compgen -e` y `unset` no ve o no puede quitar: nombres que no son identificadores,
# funciones exportadas y opciones de bash. Solo un entorno vacío desde el inicio (exec -c) las deja fuera.
HOSTILES = {"A-B": "inv", "x.y": "1", "BASH_FUNC_f%%": "() { echo f; }", "BASH_FUNC_exec%%": "() { :; }",
            "SHELLOPTS": "xtrace", "BASHOPTS": "extglob", "BASH_ENV": "/nonexistent/bash_env"}


def entorno_hostil(fuente):
    """Corrido por su shebang (`#!/bin/bash -p`) con un entorno hostil armado desde Python, a Python le llegan
    exactamente HOME, PATH, LANG, GOOGLE_GENAI_API_VERSION y GEMINI_API_KEY, más SHLVL que bash recrea: nada del que llama. Cada entrada va
    sola y luego todas juntas (BASH_FUNC_exec%% también rompería los falsos escritos en bash si llegara a ellos)."""
    for extra in [{k: v} for k, v in HOSTILES.items()] + [HOSTILES]:
        b = Banco(fuente)
        try:
            r = b.correr(*VALIDO, extra=extra, directo=True)
            assert r.returncode == 0, (sorted(extra), r.returncode, r.stdout, r.stderr)
            env = b.python()["env"]
            assert set(env) in (PERMITIDAS, PERMITIDAS | DE_BASH), (sorted(extra), sorted(env))
            assert env["GEMINI_API_KEY"] == LLAVE and env["HOME"] == str(b.casa), env
            assert LLAVE not in r.stdout + r.stderr, "la llave aparece en la salida"
        finally:
            b.limpiar()


def traza_sin_llave(fuente):
    """Con «bash -x copia», «bash -xv copia» o «bash copia» y SHELLOPTS=xtrace exportado, la llave no aparece ni en
    stdout ni en stderr: el proceso reejecutado no hereda trazas y apaga -x y -v."""
    for opciones, extra in ((("-x",), {}), (("-x", "-v"), {}), ((), {"SHELLOPTS": "xtrace"})):
        b = Banco(fuente)
        try:
            r = b.correr(*VALIDO, extra=extra, opciones=opciones)
            assert r.returncode == 0, (opciones, extra, r.returncode, r.stderr)
            assert b.python() is not None, (opciones, extra, "no se lanzó Python")
            assert LLAVE not in r.stdout, (opciones, extra, "la llave aparece en stdout")
            assert LLAVE not in r.stderr, (opciones, extra, "la llave aparece en stderr")
        finally:
            b.limpiar()


def modo_p_en_el_shebang(fuente):
    """Corrido por su shebang, el `-p` hace que bash no lea BASH_ENV antes del script (H3)."""
    b = Banco(fuente)
    try:
        marca = b.dir / "bash_env.corrio"
        bash_env = b.dir / "bash_env"
        bash_env.write_text(f'echo corrio > "{marca}"\n')
        r = b.correr(*VALIDO, extra={"BASH_ENV": str(bash_env)}, directo=True)
        assert r.returncode == 0, (r.returncode, r.stderr)
        assert not marca.exists(), "bash leyó BASH_ENV: el shebang no tiene -p"
    finally:
        b.limpiar()


def marca_a_mano(fuente):
    """Si alguien pone la marca a mano, sin reejecutar, toda variable exportada del que llama se quita igual."""
    b = Banco(fuente)
    try:
        r = b.correr("--estudio-gemini-entorno-vacio", *VALIDO)
        assert r.returncode == 0, (r.returncode, r.stderr)
        env = b.python()["env"]
        assert PERMITIDAS <= set(env) <= PERMITIDAS | DE_BASH, sorted(env)
    finally:
        b.limpiar()


def huella_vacia_falla_cerrada(fuente):
    """Con HUELLA vacía y shasum en fallo, sale con 4 «skill cambió» sin leer la llave (H4)."""
    b = Banco(fuente, huella="")
    try:
        (b.dir / "shasum.falla").write_text("1")
        r = b.correr(*VALIDO)
        assert r.returncode == 4, (r.returncode, r.stderr)
        assert "skill cambió" in r.stderr, r.stderr
        assert b.llamadas_security() == [] and b.python() is None, "leyó la llave o lanzó Python"
    finally:
        b.limpiar()


def python_falla_sale_con_7(fuente):
    """ORD-POS-218, criterio 5: el envoltorio corre Python sin exec y, si sale con otro código que 0 (también con 2 a
    6, que son los suyos), sale con 7, «falló la generación»; la llamada ya quedó anotada con 0."""
    for codigo in ("1", "3", "6", "130"):
        b = Banco(fuente)
        try:
            (b.dir / "python.codigo").write_text(codigo)
            r = b.correr(*VALIDO)
            assert r.returncode == 7, (codigo, r.returncode, r.stderr)
            assert "falló la generación" in r.stderr, r.stderr
            assert b.python() is not None, "no se lanzó Python"
            assert [l.split("\t")[3] for l in b.lineas_bitacora()] == ["0"], b.lineas_bitacora()
            assert LLAVE not in r.stdout + r.stderr, "la llave aparece en la salida"
        finally:
            b.limpiar()


def marca_a_mano_con_allexport(fuente):
    """ORD-POS-218, criterio 3: con la marca puesta a mano y SHELLOPTS=allexport, a Python solo le llegan HOME, PATH,
    LANG, GOOGLE_GENAI_API_VERSION y GEMINI_API_KEY (más SHLVL): ni la llave en otra variable, ni el prompt, ni las variables del envoltorio."""
    b = Banco(fuente)
    try:
        r = b.correr("--estudio-gemini-entorno-vacio", *VALIDO, extra={"SHELLOPTS": "allexport"})
        assert r.returncode == 0, (r.returncode, r.stderr)
        env = b.python()["env"]
        assert PERMITIDAS <= set(env) <= PERMITIDAS | DE_BASH, sorted(env)
    finally:
        b.limpiar()


def tope_con_crlf_y_sin_salto(fuente):
    """ORD-POS-218, criterio 4: el tope cuenta las líneas con CRLF y una última línea sin salto final."""
    def previo(b):
        b.bitacora.mkdir(parents=True, exist_ok=True)
        hoy = b.hoy()
        b.registro.write_bytes(f"{hoy}T01:00:00-0600\t5\t720p\t0\r\n{hoy}T02:00:00-0600\t5\t720p\t0\r\n"
                               f"{hoy}T03:00:00-0600\t5\t720p\t0".encode())
    rechaza(fuente, VALIDO, 5, "tope diario del envoltorio", previo=previo)


def anota_tras_linea_sin_salto(fuente):
    """ORD-POS-218, criterio 4: con 2 llamadas de hoy y la última sin salto final, la tercera lanza y su línea queda
    aparte; la cuarta sale con 5."""
    b = Banco(fuente)
    try:
        b.bitacora.mkdir(parents=True)
        hoy = b.hoy()
        b.registro.write_text(f"{hoy}T01:00:00-0600\t5\t720p\t0\n{hoy}T02:00:00-0600\t5\t720p\t0")
        r = b.correr(*VALIDO)
        assert r.returncode == 0, (r.returncode, r.stderr)
        lineas = b.lineas_bitacora()
        assert len(lineas) == 3 and all(l.split("\t")[3] == "0" for l in lineas), lineas
        r = b.correr(*VALIDO)
        assert r.returncode == 5, ("la cuarta llamada del día no se frenó", r.returncode, r.stderr)
    finally:
        b.limpiar()


def version_api_fija(fuente):
    """ORD-POS-221: VERSION_API="v1beta" vive en el bloque de constantes y va a Python como GOOGLE_GENAI_API_VERSION.
    Con GOOGLE_GENAI_API_VERSION=v1 en el entorno del que llama (por bash, por su shebang y con la marca a mano), Python
    recibe v1beta; y el envoltorio nunca lee esa variable, solo la constante."""
    cabeza, cuerpo = fuente.split("# --- Fin de las constantes. ---", 1)
    assert re.search(rf'^VERSION_API="{VERSION_API}"$', cabeza, re.M), "falta VERSION_API=v1beta en las constantes"
    assert "VERSION_API=" not in cuerpo, "VERSION_API se redefine fuera de las constantes"
    assert re.search(r'^export HOME="\$CASA" PATH="\$RUTA_FIJA" LANG="\$IDIOMA" '
                     r'GOOGLE_GENAI_API_VERSION="\$VERSION_API"$', cuerpo, re.M), \
        "GOOGLE_GENAI_API_VERSION no se exporta desde VERSION_API junto con HOME, PATH y LANG"
    assert not re.search(r"\$\{?GOOGLE_GENAI_API_VERSION\b", fuente), "se lee GOOGLE_GENAI_API_VERSION del que llama"
    for args, directo in ((VALIDO, False), (VALIDO, True), (("--estudio-gemini-entorno-vacio", *VALIDO), False)):
        b = Banco(fuente)
        try:
            r = b.correr(*args, directo=directo, extra={"GOOGLE_GENAI_API_VERSION": "v1"})
            assert r.returncode == 0, (args[0], directo, r.returncode, r.stderr)
            env = b.python()["env"]
            assert env.get("GOOGLE_GENAI_API_VERSION") == VERSION_API, (args[0], directo, env)
            assert PERMITIDAS <= set(env) <= PERMITIDAS | DE_BASH, sorted(env)
        finally:
            b.limpiar()


COMPROBACIONES = [lanzar_ok, sin_llave_en_argumentos, compatible_bash_32, lanzar_minimo, bitacora_sin_llave_ni_prompt, usos_no_permitidos, huella_cambiada,
                  script_ausente, tope_diario, tope_solo_cuenta_hoy_y_lanzadas, sin_llave, constantes_al_inicio,
                  entorno_hostil, traza_sin_llave, modo_p_en_el_shebang, marca_a_mano, huella_vacia_falla_cerrada,
                  huella_de_toda_la_skill, python_falla_sale_con_7, marca_a_mano_con_allexport,
                  tope_con_crlf_y_sin_salto, anota_tras_linea_sin_salto, version_api_fija]

# (comprobación, texto original, texto mutado): con la mutación, la comprobación debe fallar.
MUTACIONES = [
    (marca_a_mano, '    *) unset "$variable" 2> /dev/null || export -n "$variable" 2> /dev/null ;;', '    *) : ;;'),
    (lanzar_ok, 'export HOME="$CASA" PATH=', 'export PATH='),
    (entorno_hostil, 'exec -c /bin/bash -p "$0"', 'exec /bin/bash -p "$0"'),
    (traza_sin_llave, '  exec -c /bin/bash -p "$0" "$MARCA_LIMPIO" "$@"\n  exit 2\nfi\nset +x +v +a\nshift\n',
     '  set -- "$MARCA_LIMPIO" "$@"\nfi\nshift\n'),
    (modo_p_en_el_shebang, "#!/bin/bash -p\n", "#!/bin/bash\n"),
    (huella_vacia_falla_cerrada, 'if [ -z "$huella_valida" ] || [ -z "$suma" ] || [ "$suma" != "$HUELLA" ]; then',
     'if [ "$suma" != "$HUELLA" ]; then'),
    (lanzar_ok, 'GEMINI_API_KEY="$llave"\n', 'GEMINI_API_KEY="$llave" CLAVE="$llave"\n'),
    (sin_llave_en_argumentos, 'GEMINI_API_KEY="$llave"\n', 'GEMINI_API_KEY="$("$DATE" "+$llave")"\n'),
    (compatible_bash_32, "llamadas=0\n", "declare -A vistas\nllamadas=0\n"),
    (compatible_bash_32, "llamadas=0\n", "mapfile -t lineas < /dev/null\nllamadas=0\n"),
    (compatible_bash_32, '"$1" = "video"', '"${1,,}" = "video"'),
    (lanzar_ok, '"${argumentos[@]}"', '"${argumentos[@]}" --api-key "$llave"'),
    (lanzar_ok, 'anota 0 2> /dev/null ||', 'echo "$llave" >&2; anota 0 2> /dev/null ||'),
    (lanzar_minimo, '"${duracion:--}"', '"${duracion}"'),
    (bitacora_sin_llave_ni_prompt, '"$ahora" "${duracion:--}"', '"$ahora" "$prompt"'),
    (bitacora_sin_llave_ni_prompt, "\\t%s\\n' \"$ahora\"", "\\t%s\\t%s\\n' \"$ahora\" \"$llave\""),
    (usos_no_permitidos, "        3 | 4 | 5 | 6 | 7 | 8 | 9 | 10)", "        3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11)"),
    (usos_no_permitidos, "    *) uso ;;\n  esac\n  case", "    *) shift; continue ;;\n  esac\n  case"),
    (usos_no_permitidos, "        *..* |", "        *...* |"),
    (usos_no_permitidos, "        360p | 720p)", "        360p | 720p | 1080p)"),
    (huella_cambiada, '|| [ "$suma" != "$HUELLA" ]; then', '; then'),
    (script_ausente, 'if [ -n "$con_script" ]; then', 'if true; then'),
    (tope_diario, 'if [ "$llamadas" -ge "$TOPE_DIARIO" ]', 'if [ "$llamadas" -gt "$TOPE_DIARIO" ]'),
    (tope_solo_cuenta_hoy_y_lanzadas, '[ "$codigo" = "0" ] && ', ''),
    (sin_llave, 'if [ -z "$llave" ]; then', 'if false; then'),
    (constantes_al_inicio, 'SHASUM="/usr/bin/shasum"', 'SHASUM="shasum"'),
    # ORD-POS-218.
    (constantes_al_inicio, 'RUTA_FIJA="/usr/bin:/bin:/opt/homebrew/opt/ffmpeg-full/bin"', 'RUTA_FIJA="/usr/bin:/bin"'),
    (lanzar_ok, ":/opt/homebrew/opt/ffmpeg-full/bin\"", "\""),
    (huella_de_toda_la_skill, "-name '*.py'", "-name 'generate_video.py'"),
    (lanzar_ok, 'LC_ALL=C "$SORT")', 'LC_ALL=C "$SORT" -r)'),
    (marca_a_mano_con_allexport, "set +x +v +a\n", "set +x +v\n"),
    (tope_con_crlf_y_sin_salto, '    codigo="${codigo%"$CR"}"\n', ""),
    (tope_con_crlf_y_sin_salto, ' || { [ -n "$fecha" ] && sin_salto="si"; }; do', "; do"),
    (anota_tras_linea_sin_salto, "    printf '\\n' >> \"$REGISTRO\" || return 1\n", ""),
    (python_falla_sale_con_7, "  exit 7\n", '  exit "$codigo_python"\n'),
    (python_falla_sale_con_7, '( exec "$PYTHON" -E "$SCRIPT" "${argumentos[@]}" )\n',
     'exec "$PYTHON" -E "$SCRIPT" "${argumentos[@]}"\n'),
    (constantes_al_inicio, '( exec "$PYTHON" -E "$SCRIPT" "${argumentos[@]}" )\n', 'exec "$PYTHON" -E "$SCRIPT" "${argumentos[@]}"\n'),
    (marca_a_mano_con_allexport, ' || export -n "$variable" 2> /dev/null ;;', " ;;"),
    # ORD-POS-221: quitar el export, cambiar la constante, tomar la variable del que llama o pasar otra a Python.
    (version_api_fija, ' GOOGLE_GENAI_API_VERSION="$VERSION_API"\n', "\n"),
    (lanzar_ok, ' GOOGLE_GENAI_API_VERSION="$VERSION_API"\n', "\n"),
    (version_api_fija, 'VERSION_API="v1beta"\n', 'VERSION_API="v1"\n'),
    (version_api_fija, 'GOOGLE_GENAI_API_VERSION="$VERSION_API"\n',
     'GOOGLE_GENAI_API_VERSION="${GOOGLE_GENAI_API_VERSION:-$VERSION_API}"\n'),
    (lanzar_ok, 'GOOGLE_GENAI_API_VERSION="$VERSION_API"\n', 'GOOGLE_GENAI_API_VERSION="$VERSION_API" OTRA="x"\n'),
]


class TestEstudioGemini(unittest.TestCase):
    def fuente(self):
        return ENVOLTORIO.read_text(encoding="utf-8")

    def test_comprobaciones_con_el_envoltorio(self):
        for comprobacion in COMPROBACIONES:
            with self.subTest(comprobacion.__name__):
                comprobacion(self.fuente())

    def test_cada_mutacion_hace_fallar_su_comprobacion(self):
        fuente = self.fuente()
        cubiertas = set()
        for comprobacion, original, mutado in MUTACIONES:
            with self.subTest(comprobacion.__name__, original=original):
                self.assertEqual(fuente.count(original), 1, f"la mutación no aplica: {original!r}")
                with self.assertRaises(AssertionError):
                    comprobacion(fuente.replace(original, mutado))
                cubiertas.add(comprobacion)
        self.assertEqual(set(COMPROBACIONES) - cubiertas, set(), "hay comprobaciones sin mutación")

    def test_otra_sale_con_2_con_el_archivo_tal_cual(self):
        r = subprocess.run([BASH, str(ENVOLTORIO), "otra"], capture_output=True, text=True, timeout=30,
                           env={"PATH": "/nonexistent"})
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("uso no permitido", r.stderr)

    def test_guia_cubre_lo_que_pide_la_orden(self):
        guia = GUIA.read_text(encoding="utf-8")
        for texto in ("chown root", "chmod 755", "admin", "PYTHON", "HUELLA", "shasum -a 256", "GEMINI_API_KEY",
                      "estudio-gemini otra", "sale con 2", "cuota", "restring", "Estudio > Gasto", "concilia",
                      "Revertir", "DEC-POS-058", "~/bin/estudio-gemini"):
            with self.subTest(texto=texto):
                self.assertIn(texto, guia)


if __name__ == "__main__":
    unittest.main()
