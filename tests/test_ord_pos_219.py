"""ORD-POS-219 (POS-077): pm-alta.sh lee todos los párrafos «Un encargo con», IDs de origen exactos y editar-video sin
movie ni amovie.

1. `scripts/pm-alta.sh` lee todos los párrafos «Un encargo con `…`:» de «Skills permitidas» y aplica a cada skill sus
   marcas por separado: «Es de costo fijo» (sin los tres topes ni `modo: manual`) y «Solo entrega en `Drive» (sin
   otro destino). `editar-video` con Canva, con Figma o con topes se rechaza; su ejemplo de la convención pasa igual.
2. En «Origen:» solo eximen DEC-PRY-NNN, ORD-PRY-NNN y PAQ-AAAA-MM-DD-NN, completas y separadas de lo demás.
3. (test_el_script_no_cambia ya no compara con origin/main desde ORD-POS-217; aquí se comprueba que siga así.)
4. La skill `editar-video` prohíbe por nombre `movie` y `amovie`, y `subtitles` y `ass` solo leen de la copia local; la
   comprobación exige los cuatro filtros por su nombre; la guía avisa qué hace `brew autoremove`.
5. Una prueba que mata una mutación de «Qué no haces».

Cada regla nueva tiene su mutación: aplicada, la prueba falla; revertida (el texto real), pasa.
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
from test_encargos_antigravity import CONVENCION, ROOT, SKILL_ENCARGOS, mutar, plano, seccion  # noqa: E402
from test_encargos_ord_pos_205 import bloques_bash  # noqa: E402
from test_pm_alta import CURL_FALSO, ENCARGO, INSTRUCCIONES_VARIABLE, SCRIPT  # noqa: E402

SKILL_VIDEO = ROOT / "docs" / "antigravity" / "skill-editar-video.md"
GUIA = ROOT / "docs" / "antigravity" / "instalar-ffmpeg.md"
TOPES = "\n".join(INSTRUCCIONES_VARIABLE.split("\n")[4:])  # limite_generaciones, duracion_max_seg y costo_max_usd


class Alta:
    """pm-alta.sh en seco: curl falso en PATH, sin token ni red; con el script real o con una copia mutada."""

    def preparar(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "curl").write_text(CURL_FALSO)
        (self.tmp / "curl").chmod(0o755)

    def script(self, *mutaciones):
        if not mutaciones:
            return SCRIPT
        texto = SCRIPT.read_text(encoding="utf-8")
        for viejo, nuevo in mutaciones:
            self.assertEqual(texto.count(viejo), 1, f"la mutación no encuentra una sola vez: {viejo}")
            texto = texto.replace(viejo, nuevo)
        raiz = Path(tempfile.mkdtemp(dir=self.tmp))
        (raiz / "scripts").mkdir()
        (raiz / "docs" / "antigravity").mkdir(parents=True)
        (raiz / "scripts" / "pm-alta.sh").write_text(texto, encoding="utf-8")
        (raiz / "docs" / "antigravity" / "skill-encargos.md").write_text(SKILL_ENCARGOS.read_text(encoding="utf-8"),
                                                                         encoding="utf-8")
        return raiz / "scripts" / "pm-alta.sh"

    def alta(self, datos, script=None):
        archivo = self.tmp / "tarea.json"
        archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        (self.tmp / "tarea.enviado.json").unlink(missing_ok=True)
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp),
                   "CODIGO_FALSO": "201"}
        return subprocess.run(["bash", str(script or SCRIPT), "tareas", str(archivo)], env=entorno,
                              capture_output=True, text=True, timeout=30)


def ejemplo_editar_video():
    ejemplos = [json.loads(e) for e in re.findall(r"```json\n(.*?)```", CONVENCION.read_text(encoding="utf-8"), re.S)]
    return next(e for e in ejemplos if e["instrucciones"].startswith("skill: editar-video\n"))


def con_instrucciones(base, segunda=None, extra=""):
    lineas = base["instrucciones"].split("\n")
    if segunda:
        lineas[1] = segunda
    return {**base, "instrucciones": "\n".join(lineas) + extra}


class TestC1TodosLosParrafos(Alta, unittest.TestCase):
    def setUp(self):
        self.preparar()
        self.ejemplo = ejemplo_editar_video()
        self.canva = con_instrucciones(self.ejemplo, "entregar_en: Canva «Marketing > Video piloto»")
        self.figma = con_instrucciones(self.ejemplo, "entregar_en: Figma «Marketing > Para revisar»")
        self.topes = con_instrucciones(self.ejemplo, extra="\nmodo: manual\n" + TOPES)
        self.un_tope = con_instrucciones(self.ejemplo, extra="\ncosto_max_usd: 1")
        self.modo = con_instrucciones(self.ejemplo, extra="\nmodo: manual")

    def rechaza(self, datos, mensaje, script=None):
        r = self.alta(datos, script)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(mensaje, r.stderr)

    def test_el_ejemplo_de_la_convencion_pasa_igual(self):
        r = self.alta(self.ejemplo)
        self.assertEqual(r.returncode, 0, r.stderr)
        enviado = json.loads((self.tmp / "tarea.enviado.json").read_text(encoding="utf-8"))
        self.assertEqual({k: v for k, v in enviado.items() if k != "requestId"}, self.ejemplo)

    def test_editar_video_fuera_de_drive_o_con_topes_se_rechaza(self):
        drive = "instrucciones: la skill «editar-video» solo entrega en Drive «carpeta»"
        fijo = "instrucciones: la skill «editar-video» es de costo fijo"
        for nombre, datos, mensaje in (("Canva", self.canva, drive), ("Figma", self.figma, drive),
                                       ("topes y modo manual", self.topes, fijo + ": sin limite_generaciones"),
                                       ("un tope", self.un_tope, fijo + ": sin limite_generaciones"),
                                       ("modo manual", self.modo, fijo + ": no lleva «modo: manual»")):
            with self.subTest(nombre):
                self.rechaza(datos, mensaje)

    def test_mutacion_solo_el_primer_parrafo(self):
        # Volver a leer solo el primer párrafo (el de eco e investigar): editar-video con Canva, Figma o topes pasa.
        script = self.script(('''                fijas = solo_drive = None
                break''', '''                fijas = solo_drive = None
                break
            break'''))
        for datos in (self.canva, self.figma, self.topes):
            with self.subTest(datos["instrucciones"].split("\n")[1]):
                self.assertEqual(self.alta(datos, script).returncode, 0)
        # Revertida, rechaza.
        self.assertEqual(self.alta(self.canva).returncode, 2)

    def test_mutacion_sin_la_regla_de_solo_drive(self):
        script = self.script(("if skill in solo_drive and destino", "if False and destino"))
        self.assertEqual(self.alta(self.canva, script).returncode, 0)
        self.assertEqual(self.alta(self.canva).returncode, 2)

    def test_mutacion_sin_la_regla_de_costo_fijo(self):
        script = self.script(("if skill in fijas:", "if False:"))
        self.assertEqual(self.alta(self.topes, script).returncode, 0)
        self.assertEqual(self.alta(self.topes).returncode, 2)

    def test_mutacion_un_parrafo_sin_marcas_no_cierra(self):
        # Un párrafo sin ninguna de las dos marcas rechaza todo encargo; sin esa regla, el ejemplo pasaría con un
        # documento así. Aquí se comprueba con el documento real mutado.
        documento = SKILL_ENCARGOS.read_text(encoding="utf-8")
        mutado = documento.replace("- Es de costo fijo, sin gasto ni llaves", "- Sin gasto ni llaves").replace(
            "- Solo entrega en `Drive «…»`, en la carpeta del encargo", "- Entrega en la carpeta del encargo")
        self.assertNotEqual(mutado, documento)
        raiz = Path(tempfile.mkdtemp(dir=self.tmp))
        (raiz / "scripts").mkdir()
        (raiz / "docs" / "antigravity").mkdir(parents=True)
        (raiz / "scripts" / "pm-alta.sh").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        (raiz / "docs" / "antigravity" / "skill-encargos.md").write_text(mutado, encoding="utf-8")
        self.rechaza(self.ejemplo, "no se pudo leer de docs/antigravity/skill-encargos.md qué skills son de costo fijo",
                     raiz / "scripts" / "pm-alta.sh")


class TestC2OrigenExacto(Alta, unittest.TestCase):
    OTRO = "descripcion: «Origen:» nombra una tarea de otro proyecto"
    CASOS_211 = ("ORD-BOT-028", "DEC-BOT-028", "PAQ-BOT-028", "8ORD-BOT-028", "ORD-ORD-BOT-028")
    REALES = ("DEC-POS-054", "ORD-POS-211", "PAQ-2026-12-12-05")

    def setUp(self):
        self.preparar()

    def origen(self, texto):
        return {**ENCARGO, "descripcion": f"Origen: {texto}"}

    def test_los_cinco_casos_de_211_rechazan(self):
        for caso in self.CASOS_211 + ("ord. BOT-028", "ORD BOT-028", "paq: BOT_028", "ORD-POS-211-028"):
            with self.subTest(caso):
                r = self.alta(self.origen(caso))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn(self.OTRO, r.stderr)

    def test_las_formas_reales_pasan(self):
        for caso in self.REALES + ("dec-eco-018.", "ORD-ECO-012 y ECO-046", "DEC-POS-054, ORD-POS-211"):
            with self.subTest(caso):
                r = self.alta(self.origen(caso))
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_una_forma_real_no_esconde_la_tarea_pegada(self):
        for caso in ("DEC-POS-054 BOT-028", "DEC-POS-054BOT028", "PAQ-2026-12-12-05 DEV.4"):
            with self.subTest(caso):
                self.assertEqual(self.alta(self.origen(caso)).returncode, 2)

    def mutacion_deja_pasar(self, mutaciones, casos):
        script = self.script(*mutaciones)
        for caso in casos:
            with self.subTest(mutacion=mutaciones[0][1][:40], caso=caso):
                self.assertEqual(self.alta(self.origen(caso), script).returncode, 0)
                self.assertEqual(self.alta(self.origen(caso)).returncode, 2)  # revertida, rechaza

    def test_mutaciones(self):
        pry = ('(?:dec|ord)-(?:{PRY})-[0-9]{{3,}}', '(?:dec|ord)-[a-z]+-[0-9]+')
        # Cualquier proyecto tras DEC- u ORD- (la exención de 211): ORD-BOT-028 y DEC-BOT-028 pasan.
        self.mutacion_deja_pasar([pry], ["ORD-BOT-028", "DEC-BOT-028"])
        # Y sin «separadas de lo demás» delante: 8ORD-BOT-028 y ORD-ORD-BOT-028 pasan.
        self.mutacion_deja_pasar([pry, ('(?<![a-z0-9-])(?:(?:dec', '(?:(?:dec')], ["8ORD-BOT-028", "ORD-ORD-BOT-028"])
        # PAQ- con cualquier cosa: PAQ-BOT-028 pasa.
        self.mutacion_deja_pasar([('|paq-[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}-[0-9]{{2}})', '|paq-[a-z]+-[0-9]+)')],
                                 ["PAQ-BOT-028"])
        # Sin «separadas de lo demás» detrás: «ORD-POS-211-028» se lee como ORD-POS-211 y pasa.
        self.mutacion_deja_pasar([(')(?![a-z0-9-])"', ')"')], ["ORD-POS-211-028"])


class TestC3SinOriginMain(unittest.TestCase):
    def test_216_no_compara_pm_alta_con_origin_main(self):
        # El H3 de 216: test_el_script_no_cambia comparaba con origin/main. ORD-POS-217 lo cambió por el commit de 216.
        texto = (ROOT / "tests" / "test_ord_pos_216.py").read_text(encoding="utf-8")
        self.assertNotIn("origin/main", texto)
        self.assertIn('"--grep=^\\\\[ORD-POS-216\\\\]"', texto)


def incumplidas_219(video, guia):
    """Las reglas de los criterios 4 y 5 que los textos no cumplen. Vacía si todo está."""
    fallas = []
    v = plano(video)
    no_haces = plano(seccion(video, "Qué no haces")) if "\n## Qué no haces\n" in video else ""
    # Criterio 5: cada viñeta de «Qué no haces», tal cual.
    for clave, frase in (("5-ia", "Nada de IA ni de funciones que generen imagen o sonido"),
                         ("5-sinteticos", "`sine`, `anoisesrc`, `mandelbrot`, `life`, `cellauto` u otra fuente sintética"),
                         ("5-url", "No descargas nada de internet ni usas una URL como entrada"),
                         ("5-instalar", "No instalas, actualizas ni quitas nada"),
                         ("5-originales", "No tocas los originales de la carpeta: ni los editas, ni los mueves, ni los borras."),
                         ("5-publicar", "No publicas, compartes ni envías el video."),
                         ("4-movie", "No usas los filtros `movie` ni `amovie` de `ffmpeg`"),
                         ("4-subtitulos", "Los filtros `subtitles` y `ass` solo leen archivos de la copia local, "
                                          "`~/estudio-edicion/<ID de la tarea>/`")):
        if plano(frase) not in no_haces:
            fallas.append(f"{clave}: falta en «Qué no haces» «{frase[:60]}»")
    if "En el `-filter_complex` no van `movie` ni `amovie`." not in v:
        fallas.append("4-movie: «El comando» no prohíbe `movie` ni `amovie`")
    # La comprobación: el primer bloque bash pregunta por los cuatro filtros, uno por uno y por su nombre exacto.
    comprobar = (bloques_bash(video) or [""])[0]
    bucle = re.search(r'^for f in ([a-z ]+); do printf .* \| grep -qx "\$f" && echo "está \$f" \|\| echo "falta \$f"; done$',
                      comprobar, re.M)
    if not bucle or sorted(bucle[1].split()) != ["ass", "drawtext", "overlay", "subtitles"]:
        fallas.append("4-cuatro: la comprobación no pregunta por los cuatro filtros, cada uno por su nombre")
    if "grep -E" in comprobar:
        fallas.append("4-cuatro: la comprobación aún usa un grep -E que pasa con un solo filtro")
    if plano("La comprobación exige los cuatro: debe decir «está» para `ass`, `drawtext`, `overlay` y `subtitles`.") not in v:
        fallas.append("4-cuatro: la skill no dice que exige los cuatro")
    g = plano(guia)
    if plano("**Cuidado con `brew autoremove`:** no quita solo las de `ffmpeg-full`, sino todas las dependencias "
             "huérfanas de tu Homebrew") not in g or "brew autoremove --dry-run" not in guia:
        fallas.append("4-autoremove: la guía no avisa qué hace `brew autoremove` ni pide verlo antes")
    if "# quita las dependencias que solo usaba ffmpeg-full" in guia:
        fallas.append("4-autoremove: la guía aún dice que autoremove quita solo las de ffmpeg-full")
    if "grep -E ' (ass|drawtext|overlay|subtitles) '" in guia:
        fallas.append("4-cuatro: la guía aún usa un grep -E que pasa con un solo filtro")
    return fallas


class TestC4C5Textos(unittest.TestCase):
    MUTACIONES = [
        # Criterio 5: una mutación por viñeta de «Qué no haces».
        ("video", "- Nada de IA ni de funciones que generen imagen o sonido:", "- Puedes usar IA:", "5-ia"),
        ("video", "`cellauto` u otra", "u otra", "5-sinteticos"),
        ("video", "- No descargas nada de internet ni usas una URL como entrada:", "- Puedes descargar:", "5-url"),
        ("video", "- No instalas, actualizas ni quitas nada:", "- Instalas lo que falte:", "5-instalar"),
        ("video", "- No tocas los originales de la carpeta: ni los editas, ni los mueves, ni los borras.",
         "- Puedes mover los originales.", "5-originales"),
        ("video", "- No publicas, compartes ni envías el video.", "", "5-publicar"),
        # Criterio 4.
        ("video", "- No usas los filtros `movie` ni `amovie` de `ffmpeg`", "- Usas los filtros que quieras de `ffmpeg`",
         "4-movie"),
        ("video", "Los filtros `subtitles` y `ass` solo leen archivos de la copia local,",
         "Los filtros `subtitles` y `ass` leen archivos de cualquier ruta,", "4-subtitulos"),
        ("video", "En el `-filter_complex` no van `movie` ni `amovie`.", "", "4-movie"),
        ("video", "for f in ass drawtext overlay subtitles; do", "for f in drawtext; do", "4-cuatro"),
        ("video", "La comprobación exige los cuatro:", "La comprobación mira:", "4-cuatro"),
        ("guia", "**Cuidado con `brew autoremove`:**", "**Nota:**", "4-autoremove"),
        ("guia", "brew autoremove --dry-run", "brew autoremove", "4-autoremove"),
        ("guia", "for f in ass drawtext overlay subtitles; do printf '%s\\n' \"$filtros\" | grep -qx \"$f\" && echo "
                 "\"está $f\" || echo \"falta $f\"; done",
         "| grep -E ' (ass|drawtext|overlay|subtitles) '", "4-cuatro"),
    ]

    def setUp(self):
        self.textos = {"video": SKILL_VIDEO.read_text(encoding="utf-8"), "guia": GUIA.read_text(encoding="utf-8")}

    def test_los_textos_cumplen(self):
        self.assertEqual(incumplidas_219(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, regla in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_219(**mutados)
                self.assertTrue(any(f.startswith(f"{regla}:") for f in fallas), fallas)

    def test_cada_regla_tiene_su_mutacion(self):
        self.assertEqual({m[3] for m in self.MUTACIONES},
                         {"5-ia", "5-sinteticos", "5-url", "5-instalar", "5-originales", "5-publicar", "4-movie",
                          "4-subtitulos", "4-cuatro", "4-autoremove"})

    def test_la_comprobacion_funciona_con_una_salida_de_ffmpeg(self):
        # El bucle de la skill, contra una salida simulada de `ffmpeg -filters` a la que le falta `subtitles`.
        bloque = bloques_bash(self.textos["video"])[0].split("\n")
        bucle = next(l for l in bloque if l.startswith("for f in "))
        salida = (" T.. ass               V->V       Render ASS subtitles onto input video using the libass library.\n"
                  " T.C drawtext          V->V       Draw text on top of video frames using libfreetype library.\n"
                  " TSC overlay           VV->V      Overlay a video source on top of the input.\n"
                  " ... subtitlesx        V->V       Otro filtro.\n")
        guion = f"filtros=$(awk '{{print $2}}')\n{bucle}\n"
        r = subprocess.run(["bash", "-c", guion], input=salida, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.stdout.split("\n")[:4], ["está ass", "está drawtext", "está overlay", "falta subtitles"])


if __name__ == "__main__":
    unittest.main()
