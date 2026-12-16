"""ORD-POS-215 (DEC-POS-058): video con Gemini solo por el envoltorio `~/bin/estudio-gemini`.

1. «Medios» lista solo `gemini-omni-flash-api`, sigue «De costo variable», y una nota dice que `gemini-api-cli` vuelve
   solo con otra decisión.
2. La capa 3 y «La llave, paso a paso» comprueban el envoltorio con `test -x`, lo usan con `~/bin/estudio-gemini video …`
   y sus opciones permitidas, prohíben leer el llavero, definir `GEMINI_API_KEY` y llamar `generate_video.py` directo, y
   citan DEC-POS-058.
3. «sin envoltorio» sustituye a «llave sin entrada estándar»; «skill cambió» y «tope diario del envoltorio» van en la
   tabla para cuando el envoltorio sale con 4 o 5.
4. El reporte de un encargo de video trae las líneas de la bitácora del envoltorio de esa corrida.
5. La convención dice lo mismo, y su ejemplo de costo variable usa `gemini-omni-flash-api` y pasa por `pm-alta.sh`.

Corrección de la ronda 1 (dictamen SEGUNDO del PR #474):
H1. La prohibición del llavero es solo para Gemini: la skill no vuelve a prohibir el llavero entero, y el comando fijo
    de «La ruta de lectura», que lee el token de encargos, sigue ahí sin cambios.
H2. «Motivos» da motivo fijo a las salidas 2 («argumento no permitido») y 6 («sin bitácora») del envoltorio, que
    coinciden con `docs/antigravity/estudio-gemini.sh`.
H3. `--output` va en cada llamada, dentro de `~/estudio-salida/` y con el ID de la tarea en el nombre; desde ahí se
    sube a `entregar_en`.

Más el encabezado de la skill, que nombra esta orden. Cada regla tiene su mutación: si el texto deja de decirla, la
suite falla.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_encargos_antigravity import CONVENCION, SKILL_ENCARGOS, capa_del_gasto, mutar, plano, seccion  # noqa: E402
from test_encargos_ord_pos_205 import bloques_bash, motivos  # noqa: E402
from test_pm_alta import CURL_FALSO, SCRIPT, categorias_del_documento  # noqa: E402

ENVOLTORIO = Path(__file__).resolve().parent.parent / "docs" / "antigravity" / "estudio-gemini.sh"

# El comando fijo de «La ruta de lectura» (DEC-POS-052): el único acceso de Antigravity al llavero.
COMANDO_DE_ENCARGOS = (
    "security find-generic-password -s project-os-antigravity-token -a antigravity -w \\\n"
    "  | sed 's/^/Authorization: Bearer /' \\\n"
    "  | curl -sS -w '\\n%{http_code}\\n' -H @- \\\n"
    "      https://project-os-dashboard-235975889400.northamerica-south1.run.app/api/antigravity/encargos\n"
)

# Las opciones que DEC-POS-058 (punto 3) permite al envoltorio, en el orden del comando de la skill.
OPCIONES = ["--duration", "--resolution", "--aspect-ratio", "--output", "--strip-audio"]


def paso_a_paso(skill):
    """El párrafo «La llave, paso a paso» de «Gasto», hasta la sección siguiente."""
    gasto = seccion(skill, "Gasto") if "\n## Gasto\n" in skill else ""
    return gasto.split("**La llave, paso a paso.**", 1)[1] if "**La llave, paso a paso.**" in gasto else ""


def incumplidas_215(skill, convencion):
    """Las reglas de ORD-POS-215 que los textos no cumplen, como «criterio: motivo». Vacía si todo está."""
    fallas = []

    def exige(criterio, frase, donde):
        if plano(frase) not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    conv = plano(convencion)

    # 1. «Medios»: solo la skill de video, de costo variable, y la nota de `gemini-api-cli`.
    categorias = categorias_del_documento(skill)
    if categorias.get("Medios") != (["gemini-omni-flash-api"], True):
        fallas.append(f"1: «Medios» no es solo `gemini-omni-flash-api` de costo variable: {categorias.get('Medios')}")
    if any("gemini-api-cli" in nombres for nombres, _ in categorias.values()):
        fallas.append("1: `gemini-api-cli` sigue en la lista blanca")
    permitidas = plano(seccion(skill, "Skills permitidas"))
    exige("1", "`gemini-api-cli` salió de la lista por DEC-POS-058 (punto 1): vuelve solo con otra decisión",
          permitidas)

    # 2. La capa 3 y «La llave, paso a paso».
    tres, paso = capa_del_gasto(skill, "3"), paso_a_paso(skill)
    plano_paso = plano(paso)
    bash = bloques_bash(paso)
    if not bash or bash[0] != "test -x ~/bin/estudio-gemini\n":
        fallas.append("2: el primer comando no comprueba el envoltorio con `test -x ~/bin/estudio-gemini`")
    llamadas = [l for b in bash for l in b.splitlines() if l.startswith("~/bin/estudio-gemini ")]
    if len(llamadas) != 1 or not llamadas[0].startswith('~/bin/estudio-gemini video "<prompt>"'):
        fallas.append(f"2: no hay una sola llamada `~/bin/estudio-gemini video …`: {llamadas}")
    elif re.findall(r" (--?[a-z-]+)", llamadas[0]) != OPCIONES:
        fallas.append(f"2: la llamada no trae solo las opciones permitidas: {llamadas[0]}")
    for linea in (l for b in bash for l in b.splitlines()):
        if re.search(r"\bsecurity\b|GEMINI_API_KEY|generate_video", linea):
            fallas.append(f"2: un comando toca el llavero, la llave o el script: {linea}")
    exige("2", "`--duration` de 3 a 10, sin pasar de `duracion_max_seg`; `--resolution` `360p` o `720p`; "
               "`--aspect-ratio` `9:16` o `16:9`; `--output` dentro de `~/estudio-salida/`; y `--strip-audio`. Ninguna "
               "otra: ni otro modelo, ni lotes, ni extensiones, ni una imagen o un video de entrada", plano_paso)
    exige("2", "La API de Gemini se usa solo a través del envoltorio `~/bin/estudio-gemini`", tres)
    exige("2", "Tú nunca lees la entrada `antigravity-estudio-gemini` ni ninguna otra llave de Gemini del llavero", tres)
    exige("2", "nunca defines `GEMINI_API_KEY`, ni en tu entorno ni en un comando;", tres)
    exige("2", "y nunca llamas `generate_video.py` directo, ni otro script de la skill de medios.", tres)
    exige("2", "No buscas otro camino: no llamas `generate_video.py` directo, no lees ninguna llave de Gemini del "
               "llavero y no defines `GEMINI_API_KEY`.", plano_paso)
    if "DEC-POS-058" not in tres or "DEC-POS-058" not in plano_paso:
        fallas.append("2: la capa 3 o «La llave, paso a paso» no cita DEC-POS-058")

    # 3. Los motivos: en la tabla, con su texto fijo.
    tabla, despues = motivos(skill)
    gasto = tabla.get("10, gasto", [])
    for motivo in ("sin envoltorio", "skill cambió", "tope diario del envoltorio"):
        if motivo not in gasto:
            fallas.append(f"3: «{motivo}» no está en la fila «10, gasto» de «Motivos»")
    if "llave sin entrada estándar" in skill:
        fallas.append("3: sigue el motivo «llave sin entrada estándar»")
    fila = plano(skill.split("| 10, gasto |", 1)[1].split("\n", 1)[0]) if "| 10, gasto |" in skill else ""
    exige("3", "«skill cambió» si el envoltorio sale con 4, «tope diario del envoltorio» si sale con 5", fila)
    exige("3", "Si sale con 4, el script de la skill cambió: el motivo es «skill cambió». Si sale con 5, ya hubo 3 "
               "llamadas hoy: el motivo es «tope diario del envoltorio».", plano_paso)
    exige("3", "Sin el envoltorio, «no ejecutado», con el motivo «sin envoltorio»", tres)

    # 4. El reporte trae la bitácora del envoltorio.
    reporte = plano(seccion(skill, "Reporte al propietario"))
    exige("4", "Para cada encargo de video, copia las líneas de la bitácora del envoltorio, "
               "`~/estudio-gasto-bitacora/llamadas.tsv`, que son de esa corrida", reporte)
    exige("4", "para que el propietario las concilie con «Estudio > Gasto»", reporte)
    exige("4", "Solo la lees: nunca la editas ni la borras.", reporte)

    # 5. La convención.
    for frase in ("La única skill de «Medios» es `gemini-omni-flash-api`, de video, y sigue siendo de costo variable; "
                  "`gemini-api-cli` salió de la lista blanca y vuelve solo con otra decisión.",
                  "comprueba que existe con `test -x ~/bin/estudio-gemini` y lo llama con `~/bin/estudio-gemini video …` "
                  "y solo sus opciones permitidas.",
                  "Nunca lee la entrada `antigravity-estudio-gemini` ni ninguna otra llave de Gemini del llavero",
                  "Nunca define `GEMINI_API_KEY` y nunca llama `generate_video.py` directo.",
                  "«sin envoltorio»; si el envoltorio sale con 4, «skill cambió», y con 5, «tope diario del envoltorio».",
                  "El reporte de un encargo de video trae las líneas de la bitácora del envoltorio de esa corrida"):
        exige("5", frase, conv)
    if "gemini-api-cli\\n" in convencion or "skill: gemini-api-cli" in convencion:
        fallas.append("5: un ejemplo de la convención usa `gemini-api-cli`")

    # H1. El llavero: solo Gemini queda prohibido, y el comando de encargos no cambia.
    for nombre, texto in (("skill", skill), ("convención", convencion)):
        absoluta = re.search(r"(?:nunca|no) lees? el llavero(?! para)", plano(texto), re.IGNORECASE)
        if absoluta:
            fallas.append(f"H1: la {nombre} vuelve a prohibir el llavero entero: «{absoluta[0]}»")
    exige("H1", "tu único acceso al llavero es el comando fijo de «La ruta de lectura», tal cual y sin cambiarle nada, "
                "que lee solo tu token de encargos", tres)
    exige("H1", "su único acceso al llavero es el comando fijo de la ruta de lectura de encargos, que no cambia.", conv)
    ruta = skill.split("### La ruta de lectura\n", 1)[1].split("\n### ", 1)[0] if "### La ruta de lectura\n" in skill else ""
    if bloques_bash(ruta)[:1] != [COMANDO_DE_ENCARGOS]:
        fallas.append("H1: falta o cambió el comando fijo de «La ruta de lectura»")

    # H2. Salidas 2 y 6 del envoltorio, con motivo fijo y los mismos códigos que el script.
    envoltorio = ENVOLTORIO.read_text(encoding="utf-8") if ENVOLTORIO.exists() else ""
    if "uso no permitido" not in envoltorio.split("uso() {", 1)[-1].split("}", 1)[0] or "exit 2" not in envoltorio:
        fallas.append("H2: el envoltorio ya no sale con 2 por uso no permitido")
    if not re.search(r"sin bitácora[^\n]*exit 6", envoltorio):
        fallas.append("H2: el envoltorio ya no sale con 6 sin bitácora")
    for motivo in ("argumento no permitido", "sin bitácora"):
        if motivo not in gasto:
            fallas.append(f"H2: «{motivo}» no está en la fila «10, gasto» de «Motivos»")
    exige("H2", "«argumento no permitido» si el envoltorio sale con 2, «sin bitácora» si sale con 6", fila)
    exige("H2", "Si sale con 2, rechazó el comando: el motivo es «argumento no permitido». Si sale con 6, no pudo "
                "escribir su bitácora: el motivo es «sin bitácora».", plano_paso)
    exige("H2", "si aún no generaste nada, el encargo es «no ejecutado», con ese motivo; si ya generaste algo, "
                "entregas lo que tengas como entrega parcial, con el motivo «tope alcanzado».", plano_paso)
    exige("H2", "Con 2 es «argumento no permitido», y con 6, «sin bitácora».", conv)

    # H3. `--output` en cada llamada, dentro de `~/estudio-salida/` y con el ID de la tarea.
    if llamadas and "--output ~/estudio-salida/<ID de la tarea>" not in llamadas[0]:
        fallas.append("H3: la llamada no pone `--output` dentro de `~/estudio-salida/` con el ID de la tarea")
    exige("H3", "`--output` va siempre, en cada llamada: dentro de `~/estudio-salida/` y con un nombre que lleve el ID "
                "de la tarea, como en el comando de arriba. Sin `--output` no llamas al envoltorio.", plano_paso)
    exige("H3", "y las otras cuatro pueden faltar", plano_paso)
    if "cada una puede faltar" in plano_paso:
        fallas.append("H3: vuelve «cada una puede faltar», que deja fuera `--output`")
    exige("H3", "El video queda en la ruta de `--output`, dentro de `~/estudio-salida/`; de ahí lo subes a "
                "`entregar_en`.", plano_paso)
    exige("H3", "Cada llamada lleva `--output` dentro de `~/estudio-salida/`, con el ID de la tarea en el nombre.", conv)

    # Encabezado.
    encabezado = next((p for p in skill.split("\n\n") if p.startswith("Este texto sale de PROJECT-OS")), "")
    if "ORD-POS-215" not in encabezado:
        fallas.append("6: el encabezado de la skill no nombra ORD-POS-215")
    return fallas


class TestOrdPos215(unittest.TestCase):
    MUTACIONES = [
        # 1. «Medios».
        ("skill", "- Medios: `gemini-omni-flash-api`.", "- Medios: `gemini-api-cli`, `gemini-omni-flash-api`.", "1"),
        ("skill", "- Medios: `gemini-omni-flash-api`. De costo variable:", "- Medios: `gemini-omni-flash-api`.", "1"),
        ("skill", "`gemini-api-cli` salió de la lista por DEC-POS-058 (punto 1): vuelve solo con otra decisión que "
                  "revise e instale su binario.", "", "1"),
        # 2. El envoltorio.
        ("skill", "test -x ~/bin/estudio-gemini\n```", "security find-generic-password -s antigravity-estudio-gemini "
                                                       "> /dev/null\n```", "2"),
        ("skill", '~/bin/estudio-gemini video "<prompt>"', 'GEMINI_API_KEY=x python3 generate_video.py "<prompt>"', "2"),
        ("skill", "--strip-audio\n```", "--strip-audio --model otro\n```", "2"),
        ("skill", "Ninguna otra: ni otro modelo, ni lotes, ni extensiones, ni una imagen o un video de entrada",
         "Puedes añadir otras", "2"),
        ("skill", "Tú nunca lees la entrada `antigravity-estudio-gemini` ni ninguna otra llave de Gemini del llavero",
         "Lees esa entrada del llavero", "2"),
        ("skill", "nunca defines `GEMINI_API_KEY`, ni en tu entorno ni en un comando;",
         "defines `GEMINI_API_KEY` en el comando;", "2"),
        ("skill", "y nunca llamas `generate_video.py` directo, ni otro script de la skill de medios.",
         "y puedes llamar `generate_video.py` directo.", "2"),
        ("skill", "No buscas otro camino: no llamas `generate_video.py` directo, no lees ninguna llave de Gemini del "
                  "llavero y no defines `GEMINI_API_KEY`.", "Si falta, llamas `generate_video.py` directo.", "2"),
        ("skill", "después de revisarlo (DEC-POS-058).", "después de revisarlo.", "2"),
        # 3. Motivos.
        ("skill", "«sin envoltorio», «sin llave»,", "«llave sin entrada estándar», «sin llave»,", "3"),
        ("skill", "«skill cambió» si el envoltorio sale con 4, ", "", "3"),
        ("skill", "«tope diario del envoltorio» si sale con 5 o,", "o,", "3"),
        ("skill", "el motivo es «tope diario del envoltorio».", "el motivo es «tope alcanzado».", "3"),
        ("skill", "Sin el envoltorio, «no ejecutado», con el motivo «sin envoltorio»",
         "Sin el envoltorio, «no ejecutado», con el motivo «sin llave»", "3"),
        # 4. La bitácora en el reporte.
        ("skill", "Para cada encargo de video, copia las líneas de la bitácora del envoltorio,",
         "Para cada encargo de video, resume la bitácora del envoltorio,", "4"),
        ("skill", "para que el propietario las concilie con «Estudio > Gasto»", "para tu control", "4"),
        ("skill", "Solo la lees: nunca la editas ni la borras.", "Puedes limpiarla.", "4"),
        # 5. La convención.
        ("convencion", "`gemini-api-cli` salió de la lista blanca y vuelve solo con otra decisión.", "", "5"),
        ("convencion", "Nunca define `GEMINI_API_KEY` y nunca llama `generate_video.py` directo.", "", "5"),
        # H1. Vuelve la prohibición absoluta, o desaparece el comando de encargos.
        ("skill", "Tú nunca lees la entrada `antigravity-estudio-gemini` ni ninguna otra llave de Gemini del llavero",
         "Tú nunca lees el llavero, ni esa entrada ni otra", "H1"),
        ("skill", "no lees ninguna llave de Gemini del llavero", "no lees el llavero", "H1"),
        ("convencion", "Nunca lee la entrada `antigravity-estudio-gemini` ni ninguna otra llave de Gemini del llavero: "
                       "su único acceso al llavero es el comando fijo de la ruta de lectura de encargos, que no cambia.",
         "Nunca lee el llavero.", "H1"),
        ("skill", "security find-generic-password -s project-os-antigravity-token -a antigravity -w \\\n  | sed",
         "cat ~/token \\\n  | sed", "H1"),
        ("skill", "tu único acceso al llavero es el comando fijo de «La ruta de lectura», tal cual y sin cambiarle nada, "
                  "que lee solo tu token de encargos;", "", "H1"),
        # H2. Salidas 2 y 6.
        ("skill", "«argumento no permitido» si el envoltorio sale con 2, «sin bitácora» si sale con 6, ", "", "H2"),
        ("skill", "el motivo es «argumento no permitido». Si sale con 6,", "el motivo es «sin envoltorio». Si sale con 6,",
         "H2"),
        ("skill", "el motivo es «sin bitácora». En los dos casos", "el motivo es «tope alcanzado». En los dos casos", "H2"),
        ("skill", "parcial, con el motivo «tope alcanzado».\n- Con 3, 4 o 5", "parcial.\n- Con 3, 4 o 5", "H2"),
        ("convencion", "Con 2 es «argumento no permitido», y con 6, «sin bitácora».", "", "H2"),
        # H3. `--output` siempre.
        ("skill", "--output ~/estudio-salida/<ID de la tarea>-<n>.mp4 --strip-audio", "--output ~/salida.mp4 --strip-audio",
         "H3"),
        ("skill", "- `--output` va siempre, en cada llamada:", "- `--output` puede ir:", "H3"),
        ("skill", "y las otras cuatro pueden faltar", "y cada una puede faltar", "H3"),
        ("skill", "El video queda en la ruta de `--output`, dentro de `~/estudio-salida/`;", "El video queda donde sea;",
         "H3"),
        ("convencion", "Cada llamada lleva `--output` dentro de `~/estudio-salida/`, con el ID de la tarea en el nombre.",
         "", "H3"),
        ("convencion", '"instrucciones": "skill: gemini-omni-flash-api\\n',
         '"instrucciones": "skill: gemini-api-cli\\n', "5"),
        ("convencion", "con 5, «tope diario del envoltorio».", "con 5, «tope alcanzado».", "5"),
        ("convencion", "El reporte de un encargo de video trae las líneas de la bitácora del envoltorio de esa corrida",
         "El reporte de un encargo de video", "5"),
        # Encabezado.
        ("skill", "ORD-POS-213, ORD-POS-215 y ORD-POS-216)", "ORD-POS-213 y ORD-POS-216)", "6"),
    ]

    def setUp(self):
        self.textos = {"skill": SKILL_ENCARGOS.read_text(encoding="utf-8"),
                       "convencion": CONVENCION.read_text(encoding="utf-8")}

    def test_criterios_se_cumplen(self):
        self.assertEqual(incumplidas_215(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, criterio in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50], nueva=nueva[:30]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_215(**mutados)
                self.assertTrue(any(f.startswith(f"{criterio}:") for f in fallas), fallas)

    def test_cada_criterio_tiene_su_mutacion(self):
        self.assertEqual(sorted({m[3] for m in self.MUTACIONES}), ["1", "2", "3", "4", "5", "6", "H1", "H2", "H3"])


class TestPmAltaConLaSkillDeVideo(unittest.TestCase):
    """Criterio 5: el ejemplo de costo variable de la convención pasa por `pm-alta.sh`, y `gemini-api-cli` ya no."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "curl").write_text(CURL_FALSO)
        (self.tmp / "curl").chmod(0o755)
        convencion = CONVENCION.read_text(encoding="utf-8")
        ejemplos = [json.loads(e) for e in re.findall(r"```json\n(.*?)```", convencion, re.S)]
        variables = [e for e in ejemplos if "costo_max_usd" in e["instrucciones"]]
        self.assertEqual(len(variables), 1)
        self.ejemplo = variables[0]

    def alta(self, datos):
        archivo = self.tmp / "tarea.json"
        archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp),
                   "CODIGO_FALSO": "201"}
        return subprocess.run(["bash", str(SCRIPT), "tareas", str(archivo)], env=entorno, capture_output=True,
                              text=True, timeout=30)

    def test_el_ejemplo_de_video_pasa(self):
        self.assertTrue(self.ejemplo["instrucciones"].startswith("skill: gemini-omni-flash-api\n"))
        r = self.alta(self.ejemplo)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_gemini_api_cli_ya_no_pasa(self):
        datos = {**self.ejemplo,
                 "instrucciones": self.ejemplo["instrucciones"].replace("gemini-omni-flash-api", "gemini-api-cli")}
        r = self.alta(datos)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("la skill «gemini-api-cli» no está en la lista blanca", r.stderr)

    def test_sin_topes_se_rechaza(self):
        sin_topes = "\n".join(l for l in self.ejemplo["instrucciones"].split("\n")
                              if not l.startswith(("limite_generaciones", "duracion_max_seg", "costo_max_usd")))
        r = self.alta({**self.ejemplo, "instrucciones": sin_topes})
        self.assertEqual(r.returncode, 2, r.stderr)


if __name__ == "__main__":
    unittest.main()
