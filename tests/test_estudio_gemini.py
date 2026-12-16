"""docs/antigravity/estudio-gemini.sh (ORD-POS-214, DEC-POS-058) con falsos: nunca toca el llavero ni Gemini.

Cada prueba corre una copia del envoltorio cuyas constantes apuntan a falsos en una carpeta temporal: `security`
devuelve una llave falsa, `shasum` calcula la huella con hashlib, `date` y `mkdir` delegan en los reales y `python`
solo anota sus argumentos y su entorno. Cada falso anota sus argumentos en `procesos.log`, para ver que ningún proceso
lanzado recibe la llave en ellos (DEC-POS-058, punto 2). El PATH del que llama es una carpeta vacía, así que cualquier
comando buscado en PATH fallaría.

Cada comprobación tiene además una mutación del envoltorio que la hace fallar (`MUTACIONES`): así se ve que la prueba
mira lo que dice mirar.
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
CONSTANTES = ("CASA", "PYTHON", "SCRIPT", "SALIDA", "BITACORA", "HUELLA", "SECURITY", "SHASUM", "DATE", "MKDIR")
PERMITIDAS = {"HOME", "PATH", "LANG", "GEMINI_API_KEY"}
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
import hashlib, sys
args = sys.argv[1:]
with open("{{dir}}/procesos.log", "a") as f:
    f.write("shasum " + " ".join(args) + "\\n")
assert args[:2] == ["-a", "256"] and len(args) == 3, args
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
"""



def delegado(nombre, real):
    """Falso que anota sus argumentos y luego corre el comando real."""
    return f"""#!{BASH}
printf '{nombre} %s\\n' "$*" >> "{{dir}}/procesos.log"
exec {real} "$@"
"""


def con_constantes(texto, valores):
    for nombre, valor in valores.items():
        texto, n = re.subn(rf'^{nombre}="[^"\n]*"$', f'{nombre}="{valor}"', texto, count=1, flags=re.M)
        assert n == 1, f"falta la constante {nombre}"
    return texto


class Banco:
    """Una copia del envoltorio con falsos, en su propia carpeta temporal."""

    def __init__(self, fuente):
        self.dir = Path(tempfile.mkdtemp())
        self.casa = self.dir / "casa"
        self.salida = self.casa / "estudio-salida"
        self.bitacora = self.casa / "estudio-gasto-bitacora"
        self.registro = self.bitacora / "llamadas.tsv"
        self.script = self.dir / "generate_video.py"
        self.casa.mkdir()
        self.script.write_text("print('generate_video real: no debe correr')\n")
        falsos = {}
        for nombre, plantilla in (("security", SECURITY_FALSO), ("shasum", SHASUM_FALSO), ("python", PYTHON_FALSO),
                                  ("date", delegado("date", shutil.which("date"))),
                                  ("mkdir", delegado("mkdir", shutil.which("mkdir")))):
            ruta = self.dir / f"{nombre}-falso"
            ruta.write_text(plantilla.replace("{dir}", str(self.dir)))
            ruta.chmod(0o755)
            falsos[nombre] = ruta
        self.vacio = self.dir / "path-vacio"
        self.vacio.mkdir()
        self.copia = self.dir / "estudio-gemini"
        self.copia.write_text(con_constantes(fuente, {
            "CASA": self.casa, "PYTHON": falsos["python"], "SCRIPT": self.script, "SALIDA": self.salida,
            "BITACORA": self.bitacora, "HUELLA": hashlib.sha256(self.script.read_bytes()).hexdigest(),
            "SECURITY": falsos["security"], "SHASUM": falsos["shasum"], "DATE": falsos["date"],
            "MKDIR": falsos["mkdir"]}))

    def limpiar(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def correr(self, *args):
        # Incluye variables con el nombre de constantes del envoltorio: no deben llegar a Python.
        entorno = {"PATH": str(self.vacio), "HOME": str(self.casa), "GEMINI_API_KEY": "llave-del-que-llama",
                   "SECRETO_AJENO": "no-debe-pasar", "PYTHONPATH": str(self.dir), "SALIDA": "/tmp/fuera",
                   "SCRIPT": "/tmp/otro.py", "SHLVL": "7", "PWD": str(self.dir)}
        return subprocess.run([BASH, str(self.copia), *map(str, args)], env=entorno, capture_output=True, text=True,
                              timeout=30)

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
    """Con todo bien: Python recibe la llave solo en el entorno, con las 4 variables permitidas y nada más."""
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
        assert p["env"]["HOME"] == str(b.casa) and p["env"]["PATH"] == "/usr/bin:/bin", p["env"]
        assert p["env"]["LANG"] == "en_US.UTF-8", p["env"]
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
    """Ningún proceso que lanza el envoltorio (security, shasum, date, mkdir, python) recibe la llave en sus
    argumentos, y todos son los falsos: no se lanza nada más."""
    b = Banco(fuente)
    try:
        r = b.correr("video", PROMPT, "--duration", "4", "--output", b.salida / "a.mp4")
        assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
        procesos = b.procesos()
        nombres = [l.split(" ", 1)[0] for l in procesos]
        assert nombres[-1] == "python" and {"security", "shasum", "date", "mkdir"} <= set(nombres), procesos
        assert set(nombres) <= {"security", "shasum", "date", "mkdir", "python"}, procesos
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
    """Sin generate_video.py tampoco hay huella: sale con 4 sin leer la llave."""
    rechaza(fuente, VALIDO, 4, "skill cambió", previo=lambda b: b.script.unlink())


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
    cuerpo = fuente.split("# --- Fin de las constantes. ---", 1)[1]
    assert re.search(r'^exec "\$PYTHON" -E "\$SCRIPT" "\$\{argumentos\[@\]\}"$', cuerpo, re.M), \
        "no lanza con exec PYTHON -E SCRIPT"
    assert not re.search(r"\benv\b\s+-i|\$ENV\b", cuerpo), "lanza con env"
    for comando in ("security", "shasum", "python3", "date", "mkdir", "env"):
        sueltos = [l for l in cuerpo.splitlines()
                   if re.match(rf"\s*(exec\s+)?{comando}\b", l) or re.search(rf"\$\(\s*{comando}\b", l)]
        assert not sueltos, f"{comando} se busca en PATH: {sueltos}"


COMPROBACIONES = [lanzar_ok, sin_llave_en_argumentos, compatible_bash_32, lanzar_minimo, bitacora_sin_llave_ni_prompt, usos_no_permitidos, huella_cambiada,
                  script_ausente, tope_diario, tope_solo_cuenta_hoy_y_lanzadas, sin_llave, constantes_al_inicio]

# (comprobación, texto original, texto mutado): con la mutación, la comprobación debe fallar.
MUTACIONES = [
    (lanzar_ok, '    *) unset "$variable" 2> /dev/null ;;', '    *) : ;;'),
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
    (huella_cambiada, '[ "${suma%% *}" != "$HUELLA" ]', '[ -z "$HUELLA" ]'),
    (script_ausente, '2> /dev/null)" || suma=""', '2> /dev/null)" || suma="$HUELLA"'),
    (tope_diario, 'if [ "$llamadas" -ge "$TOPE_DIARIO" ]', 'if [ "$llamadas" -gt "$TOPE_DIARIO" ]'),
    (tope_solo_cuenta_hoy_y_lanzadas, '[ "$codigo" = "0" ] && ', ''),
    (sin_llave, 'if [ -z "$llave" ]; then', 'if false; then'),
    (constantes_al_inicio, 'SHASUM="/usr/bin/shasum"', 'SHASUM="shasum"'),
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
