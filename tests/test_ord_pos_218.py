"""ORD-POS-218 (DEC-POS-058): lo que la orden pide a la guía de instalación y a la skill de encargos.

El envoltorio se prueba con falsos en `test_estudio_gemini.py` (RUTA_FIJA, huella de toda la skill, set +a, bitácora
con CRLF y sin salto final, y salida 7). Aquí:

1. La guía dice cómo comprobar si la skill llama `ffmpeg` y nombra la ruta del ffmpeg completo de Homebrew.
2. La guía da el comando exacto de la huella, y ese comando, corrido de verdad, da la misma huella que acepta el
   envoltorio (en orden fijo de ruta, de todos los .py de la carpeta).
5. La skill suma «falló la generación» para la salida 7: registra en «Estudio > Gasto» la estimación y lo dice en el
   reporte.
6. La frase «a media ejecución» nombra las salidas 3, 4, 5 y 7, y la capa 3 ya no dice «otra entrada del llavero».
7. La guía dice qué protege y qué no `~/bin` de root, y que el freno real es la llave restringida con su cuota.

Cada regla tiene su mutación: si el texto deja de decirla, la suite falla.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_encargos_antigravity import CONVENCION, SKILL_ENCARGOS, capa_del_gasto, mutar, plano, seccion  # noqa: E402
from test_encargos_ord_pos_205 import bloques_bash, motivos  # noqa: E402
from test_estudio_gemini import BASH, SHASUM_FALSO, Banco, huella_de  # noqa: E402
from test_ord_pos_215 import paso_a_paso  # noqa: E402

GUIA = Path(__file__).resolve().parent.parent / "docs" / "antigravity" / "instalar-estudio-gemini.md"
ENVOLTORIO = GUIA.parent / "estudio-gemini.sh"
CARPETA = "/Users/taller/.gemini/config/plugins/gemini-api/skills/gemini-omni-flash-api/scripts"
FFMPEG = "/opt/homebrew/opt/ffmpeg-full/bin"


def comando_de_huella(guia):
    """La línea de la guía que calcula la huella: empieza por `find <CARPETA>` y termina en `| shasum -a 256`."""
    lineas = [l for b in bloques_bash(guia) for l in b.splitlines()
              if l.startswith(f"find {CARPETA} ") and l.endswith("| shasum -a 256")]
    return lineas[0] if len(lineas) == 1 else ""


def incumplidas_218(skill, convencion, guia):
    """Las reglas de ORD-POS-218 que los textos no cumplen, como «criterio: motivo». Vacía si todo está."""
    fallas = []

    def exige(criterio, frase, donde):
        if plano(frase) not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    pg = plano(guia)
    conv = plano(convencion)

    # 1. ffmpeg: la constante y cómo comprobarlo.
    exige("1", f"| `RUTA_FIJA` | El `PATH` de todo lo que lanza, Python incluido: `/usr/bin:/bin:{FFMPEG}`.", pg)
    exige("1", "**¿La skill llama a `ffmpeg`?** Antes de fijar la huella, busca en todos sus scripts, no solo en "
               "`generate_video.py`", pg)
    bash = [l for b in bloques_bash(guia) for l in b.splitlines()]
    if not any(l.startswith("grep -rn") and "ffmpeg" in l and l.split()[-2] == CARPETA for l in bash):
        fallas.append("1: la guía no da el grep de `ffmpeg` sobre la carpeta de scripts")
    if f"ls -l {FFMPEG}/ffmpeg" not in bash:
        fallas.append("1: la guía no comprueba el ffmpeg completo de Homebrew")
    exige("1", "sin ella, una llamada con `--strip-audio` podría fallar **después** de gastar (sale con 7).", pg)

    # 2. La huella de toda la carpeta, con su comando exacto.
    if not comando_de_huella(guia):
        fallas.append("2: la guía no da el comando exacto de la huella de toda la carpeta")
    exige("2", "Si cambia, se añade o se quita cualquier `.py` de la carpeta, el envoltorio dirá «skill cambió» "
               "(sale con 4)", pg)
    exige("2", "| `SCRIPTS` | La carpeta `scripts` de la skill", pg)

    # 5. La salida 7 en la guía y en la skill.
    exige("5", "| 7 | «falló la generación»: lanzó `generate_video.py` y este salió con un código distinto de 0. "
               "**Puede haber gasto**", pg)
    tabla, despues = motivos(skill)
    fila = plano(skill.split("| 10, gasto |", 1)[1].split("\n", 1)[0]) if "| 10, gasto |" in skill else ""
    exige("5", "«falló la generación» si sale con 7", fila)
    paso = plano(paso_a_paso(skill))
    exige("5", "Si sale con 7, el envoltorio sí lanzó `generate_video.py` y este falló: el motivo es «falló la "
               "generación».", paso)
    exige("5", "sumas su costo estimado al `costo_real_usd` del registro de esa corrida en «Estudio > Gasto», aunque "
               "el encargo quede «no ejecutado», y en el reporte dices que esa parte es una estimación por conciliar",
          paso)
    exige("5", "Si el envoltorio salió con 7, dilo con su línea y su costo estimado", plano(seccion(skill,
                                                                                                "Reporte al propietario")))
    exige("5", "Si sale con 7, «falló la generación»: puede haber gasto, así que registra en «Estudio > Gasto» el "
               "costo estimado de esa llamada y lo dice en el reporte", conv)
    if not re.search(r'falló la generación[^\n]*\n\s*exit 7\n', ENVOLTORIO.read_text(encoding="utf-8")):
        fallas.append("5: el envoltorio ya no sale con 7 por «falló la generación»")

    # 6. «A media ejecución» con 3, 4, 5 y 7, y sin «otra entrada del llavero».
    media = plano(skill.split("A media ejecución,", 1)[1].split("\n\n", 1)[0]) if "A media ejecución," in skill else ""
    exige("6", "el de la fila de gasto de la tabla si el envoltorio sale con 3, 4, 5 o 7 cuando ya generaste algo",
          media)
    if "otra entrada del llavero" in skill:
        fallas.append("6: la skill sigue diciendo «otra entrada del llavero»")
    exige("6", "Cualquier otra llave de Gemini queda prohibida, esté en el llavero o en una variable de entorno",
          capa_del_gasto(skill, "3"))

    # 7. Qué protege `~/bin` de root.
    exige("7", "No impide más: `/Users/taller` es de «taller», así que «taller» puede renombrar `~/bin` entera y "
               "crear otra `~/bin` suya", pg)
    exige("7", "**El freno real del gasto es la llave restringida con su cuota** (paso 5)", pg)
    if "root solo le quita a «taller» el poder de cambiar lo que hay ahí." in pg and "**Qué protege y qué no.**" not in pg:
        fallas.append("7: la guía no dice qué no protege `~/bin` de root")

    # Encabezado de la skill.
    encabezado = next((p for p in skill.split("\n\n") if p.startswith("Este texto sale de PROJECT-OS")), "")
    if "ORD-POS-218" not in encabezado:
        fallas.append("8: el encabezado de la skill no nombra ORD-POS-218")
    return fallas


class TestOrdPos218(unittest.TestCase):
    MUTACIONES = [
        ("guia", f"`/usr/bin:/bin:{FFMPEG}`.", "`/usr/bin:/bin`.", "1"),
        ("guia", "grep -rn -E", "echo", "1"),
        ("guia", f"ls -l {FFMPEG}/ffmpeg", "true", "1"),
        ("guia", "podría fallar **después** de gastar (sale\n  con 7).", "podría fallar.", "1"),
        ("guia", f"find {CARPETA} -name", f"shasum -a 256 {CARPETA}/video/generate_video.py; find {CARPETA} -name", "2"),
        ("guia", "Si cambia, se añade o se quita\ncualquier `.py` de la carpeta,", "Si cambia `generate_video.py`,", "2"),
        ("guia", "| 7 | «falló la generación»:", "| otro | Si todo pasa:", "5"),
        ("skill", "«falló la generación» si sale con 7, «skill cambió»", "«skill cambió»", "5"),
        ("skill", "el motivo es «falló la generación». Puede", "el motivo es «tope alcanzado». Puede", "5"),
        ("skill", "sumas su costo estimado al `costo_real_usd` del registro de\n  esa corrida", "no registras nada de", "5"),
        ("skill", "Si el envoltorio\nsalió con 7, dilo con su línea", "Si el envoltorio\nsalió con 7, no digas nada", "5"),
        ("convencion", "Si\nsale con 7, «falló la generación»:", "Si\nsale con 7, nada:", "5"),
        ("skill", "si el envoltorio sale con 3, 4, 5 o 7 cuando", "si el envoltorio sale con 3, 4 o 5 cuando", "6"),
        ("skill", "Cualquier otra llave de Gemini queda prohibida, esté en el llavero o en\n   una variable de entorno,",
         "Cualquier otra llave de Gemini, otra entrada del llavero o una variable de\n   entorno queda prohibida,", "6"),
        ("guia", "No impide más: `/Users/taller` es de «taller»", "Impide todo", "7"),
        ("guia", "**El freno real del gasto es la llave\nrestringida con su cuota**", "El freno es `~/bin`", "7"),
        ("skill", "ORD-POS-216 y ORD-POS-218)", "ORD-POS-216)", "8"),
    ]

    def setUp(self):
        self.textos = {"skill": SKILL_ENCARGOS.read_text(encoding="utf-8"),
                       "convencion": CONVENCION.read_text(encoding="utf-8"),
                       "guia": GUIA.read_text(encoding="utf-8")}

    def test_criterios_se_cumplen(self):
        self.assertEqual(incumplidas_218(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, criterio in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50], nueva=nueva[:30]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_218(**mutados)
                self.assertTrue(any(f.startswith(f"{criterio}:") for f in fallas), fallas)

    def test_cada_criterio_tiene_su_mutacion(self):
        self.assertEqual(sorted({m[3] for m in self.MUTACIONES}), ["1", "2", "5", "6", "7", "8"])


class TestComandoDeLaHuella(unittest.TestCase):
    """Criterio 2: el comando de la guía, corrido con find y sort reales y un shasum falso que calcula con hashlib,
    da la huella que el envoltorio acepta; con otro orden (sort -r) da otra."""

    def correr(self, comando, banco):
        falsos = banco.dir / "bin-guia"
        falsos.mkdir(exist_ok=True)
        shasum = falsos / "shasum"
        shasum.write_text(SHASUM_FALSO.replace("{dir}", str(banco.dir)))
        shasum.chmod(0o755)
        comando = comando.replace(CARPETA, str(banco.scripts))
        r = subprocess.run([BASH, "-c", comando], capture_output=True, text=True, timeout=30,
                           env={"PATH": f"{falsos}:/usr/bin:/bin"})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[0]

    def test_la_guia_da_la_huella_del_envoltorio(self):
        comando = comando_de_huella(GUIA.read_text(encoding="utf-8"))
        self.assertTrue(comando, "falta el comando de la huella en la guía")
        banco = Banco(ENVOLTORIO.read_text(encoding="utf-8"), huella="0" * 64)
        try:
            huella = self.correr(comando, banco)
            self.assertEqual(huella, huella_de(banco.scripts))
            banco.fijar_huella(huella)
            r = banco.correr("video", "una mesa")
            self.assertEqual(r.returncode, 0, r.stderr)
            # Mutación: otro orden da otra huella, que el envoltorio rechaza.
            otra = self.correr(comando.replace("LC_ALL=C sort", "LC_ALL=C sort -r"), banco)
            self.assertNotEqual(otra, huella)
            banco.fijar_huella(otra)
            self.assertEqual(banco.correr("video", "una mesa").returncode, 4)
        finally:
            banco.limpiar()


if __name__ == "__main__":
    unittest.main()
