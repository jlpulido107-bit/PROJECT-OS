"""ORD-POS-216 (DEC-POS-059): la skill `editar-video` de Antigravity, su lugar en la lista blanca y la guía de FFmpeg.

1. `docs/antigravity/skill-editar-video.md` dice todo lo de DEC-POS-059: qué hace y qué no; costo fijo y solo a mano;
   insumos solo de la carpeta del encargo; `-protocol_whitelist file,pipe` y nada de URLs; la copia en
   `~/estudio-edicion/<ID>/`, el MP4 nuevo con el ID y el borrado de la copia; el rastro del reporte; «sin ffmpeg";
   las fuentes solo de la carpeta o del sistema, y cada una en «Qué falta verificar». Usa las rutas absolutas de
   `ffmpeg-full` (anexo de POS · Ideas) y nunca busca `ffmpeg` en `PATH`.
2. «Skills permitidas» suma «Edición local: `editar-video`», con su párrafo «Un encargo con `editar-video`:» (costo
   fijo, solo corrida manual, solo `Drive «…»`) y DEC-POS-059; «Motivos» suma «sin ffmpeg».
3. La convención trae un ejemplo con `editar-video` que pasa por `scripts/pm-alta.sh` sin cambiar el script.
4. `docs/antigravity/instalar-ffmpeg.md`: instalar desde la cuenta del propietario con `HOMEBREW_NO_ANALYTICS=1 brew
   install ffmpeg-full`, anotar la ruta, comprobar con `-version` y los cuatro filtros, qué hacer sin Homebrew y cómo
   quitarlo.

Cada regla tiene su mutación: si el texto deja de decirla, la suite falla.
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
from test_encargos_ord_pos_205 import bloques_bash, motivos  # noqa: E402
from test_pm_alta import CURL_FALSO, SCRIPT, categorias_del_documento  # noqa: E402

SKILL_VIDEO = ROOT / "docs" / "antigravity" / "skill-editar-video.md"
GUIA = ROOT / "docs" / "antigravity" / "instalar-ffmpeg.md"
FFMPEG = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FFPROBE = "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe"
# ORD-POS-219: la comprobación exige los cuatro filtros, cada uno por su nombre (el grep -E pasaba con uno solo).
FILTROS = (f"filtros=$({FFMPEG} -hide_banner -filters | awk '{{print $2}}')\n"
           "for f in ass drawtext overlay subtitles; do printf '%s\\n' \"$filtros\" | grep -qx \"$f\" "
           "&& echo \"está $f\" || echo \"falta $f\"; done")


def parrafo_editar_video(skill):
    """Las viñetas del párrafo «Un encargo con `editar-video`:» de «Skills permitidas», en texto plano."""
    permitidas = seccion(skill, "Skills permitidas") if "\n## Skills permitidas\n" in skill else ""
    renglones = permitidas.split("\n")
    if "Un encargo con `editar-video`:" not in renglones:
        return ""
    resto = renglones[renglones.index("Un encargo con `editar-video`:") + 1:]
    while resto and not resto[0]:
        resto = resto[1:]
    fin = next((i for i, l in enumerate(resto) if not l.startswith(("- ", "  "))), len(resto))
    return plano("\n".join(resto[:fin]))


def incumplidas_216(skill, video, convencion, guia):
    """Las reglas de ORD-POS-216 que los textos no cumplen, como «criterio: motivo». Vacía si todo está."""
    fallas = []

    def exige(criterio, frase, donde):
        if plano(frase) not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    v = plano(video)

    # 1. La skill `editar-video`.
    for frase in ("Cortes y orden de los clips.", "Formato 9:16 o 16:9.", "Subtítulos quemados desde un `.srt`",
                  "Textos en pantalla.", "La leyenda fija durante todo el video.", "Una tarjeta final.",
                  "El audio: quitarlo, bajarlo o poner una pista que venga en la carpeta."):
        exige("1-hace", frase, v)
    exige("1-no", "Nada de IA ni de funciones que generen imagen o sonido", v)
    exige("1-no", "No instalas, actualizas ni quitas nada", v)
    exige("1-costo", "Es de costo fijo: no gasta ni usa llaves (DEC-POS-059, punto 2).", v)
    exige("1-costo", "Corre solo en una corrida manual: en la corrida diaria el encargo es «no ejecutado», con el motivo "
                     "«solo en corrida manual».", v)
    exige("1-insumos", "Solo usas los archivos que ya están en la carpeta de Drive del encargo, la de `entregar_en`", v)
    exige("1-insumos", "Nada de otra carpeta, de otro encargo, de una entrega anterior que no esté en esa carpeta ni de "
                       "internet.", v)
    exige("1-red", "Cada llamada a `ffmpeg` lleva `-protocol_whitelist file,pipe` antes de cada `-i`", v)
    exige("1-red", "Nunca va una URL", v)
    exige("1-red", "No descargas nada de internet ni usas una URL como entrada", v)
    comando = next((b for b in bloques_bash(video) if f"{FFMPEG} -hide_banner -nostdin" in b), "")
    entradas = re.findall(r"(\S+ )?-i ", comando)
    if not entradas or any(e != "file,pipe " for e in entradas):
        fallas.append("1-red: el comando no lleva `-protocol_whitelist file,pipe` antes de cada `-i`")
    if "://" in comando or "http" in comando:
        fallas.append("1-red: el comando trae una URL")
    exige("1-copia", "Copias los insumos de la carpeta del encargo a `~/estudio-edicion/<ID de la tarea>/`", v)
    exige("1-copia", "nunca tocas los originales", v)
    exige("1-copia", "como un MP4 nuevo con el ID de la tarea en el nombre", v)
    exige("1-copia", "Al terminar, entregues o no, borras `~/estudio-edicion/<ID de la tarea>/` completa.", v)
    rastro = plano(seccion(video, "Rastro")) if "\n## Rastro\n" in video else ""
    for frase in ("la lista de archivos de entrada", "el comando `ffmpeg` completo, tal como corrió",
                  "la duración del MP4", "el sha256 del MP4", "los derechos de la música",
                  "las licencias de las fuentes", "si hay alcohol, lo de la sección «Alcohol»"):
        exige("1-rastro", frase, rastro)
    exige("1-sin", "el encargo es «no ejecutado», con el motivo «sin ffmpeg»", v)
    exige("1-fuentes", "Las fuentes de los textos y los subtítulos solo salen de la carpeta del encargo o de las fuentes "
                       "del sistema de macOS", v)
    exige("1-fuentes", "Nunca descargas una fuente. Cada fuente que uses va en «Qué falta verificar»", v)
    # Las rutas absolutas de `ffmpeg-full` y los cuatro filtros (anexo de POS · Ideas).
    exige("1-ruta", "Nunca buscas `ffmpeg` en `PATH` ni usas otro binario", v)
    comprobar = bloques_bash(video)[:1]
    if comprobar != [f"test -x {FFMPEG} && test -x {FFPROBE}\n{FILTROS}\n"]:
        fallas.append("1-ruta: el primer comando no comprueba los dos binarios de `ffmpeg-full` y los cuatro filtros")
    for linea in (l.strip() for b in bloques_bash(video) for l in b.splitlines()):
        if re.match(r"(?:\S+=\S+ )*(?:ffmpeg|ffprobe|brew)\b", linea):
            fallas.append(f"1-ruta: un comando llama sin ruta absoluta: {linea}")
    if "DEC-POS-059" not in video:
        fallas.append("1: la skill no cita DEC-POS-059")

    # 2. La lista blanca, su párrafo y «Motivos».
    categorias = categorias_del_documento(skill)
    if categorias.get("Edición local") != (["editar-video"], False):
        fallas.append(f"2-lista: «Edición local» no es solo `editar-video` de costo fijo: {categorias.get('Edición local')}")
    parrafo = parrafo_editar_video(skill)
    exige("2-parrafo", "Es de costo fijo", parrafo)
    exige("2-parrafo", "Solo corre en una corrida manual. En la corrida diaria es «no ejecutado», con el motivo «solo en "
                       "corrida manual».", parrafo)
    exige("2-parrafo", "Solo entrega en `Drive «…»`", parrafo)
    exige("2-parrafo", "«no ejecutado», con el motivo «sin ffmpeg»", parrafo)
    permitidas = plano(seccion(skill, "Skills permitidas")) if "\n## Skills permitidas\n" in skill else ""
    exige("2-dec", "`editar-video` entra en la lista por DEC-POS-059", permitidas)
    tabla, _ = motivos(skill)
    if tabla.get("15") != ["sin ffmpeg"]:
        fallas.append(f"2-motivos: la fila 15 de «Motivos» no es «sin ffmpeg»: {tabla.get('15')}")
    exige("2-motivos", "15. Su skill es `editar-video` y en «taller» no están `" + FFMPEG + "`", plano(skill))
    exige("2-diaria", "Nunca ejecutas uno de `editar-video`: va como «no ejecutado», con el motivo «solo en corrida "
                      "manual»", plano(seccion(skill, "Corrida diaria")))
    exige("2-reporte", "Para cada encargo de `editar-video`, da la lista de archivos de entrada, el comando `ffmpeg` "
                       "completo, la duración y el sha256 del MP4", plano(seccion(skill, "Reporte al propietario")))
    encabezado = next((p for p in skill.split("\n\n") if p.startswith("Este texto sale de PROJECT-OS")), "")
    if "ORD-POS-216" not in encabezado:
        fallas.append("2: el encabezado de la skill de encargos no nombra ORD-POS-216")

    # 3. La convención: su ejemplo de `editar-video` (que pase por `pm-alta.sh` lo prueba la clase de abajo).
    ejemplos = [json.loads(e) for e in re.findall(r"```json\n(.*?)```", convencion, re.S)]
    video_ej = [e for e in ejemplos if e["instrucciones"].startswith("skill: editar-video\n")]
    if len(video_ej) != 1:
        fallas.append("3: la convención no trae un solo ejemplo con `editar-video`")
    elif not re.match(r"skill: editar-video\nentregar_en: Drive «", video_ej[0]["instrucciones"]) \
            or re.search(r"modo:|limite_generaciones|duracion_max_seg|costo_max_usd", video_ej[0]["instrucciones"]):
        fallas.append("3: el ejemplo de `editar-video` no es de Drive o trae `modo:` o parámetros del gasto")
    exige("3", "Sin el `ffmpeg-full` que instala el propietario", plano(convencion))

    # 4. La guía de instalación.
    g = plano(guia)
    exige("4-instalar", "HOMEBREW_NO_ANALYTICS=1 brew install ffmpeg-full", guia)
    exige("4-instalar", "Homebrew es de **tu cuenta**, no de «taller»: todo se hace desde tu cuenta", g)
    exige("4-instalar", "Nunca le cambies el dueño a Homebrew con `chown` hacia «taller».", g)
    for linea in (FFMPEG + " -version", FFPROBE + " -version"):
        exige("4-comprobar", linea, guia)
    exige("4-comprobar", FILTROS, g)
    exige("4-comprobar", "Anota en tus notas la ruta y la versión", g)
    exige("4-sin-brew", "### Si Homebrew no está", guia)
    exige("4-sin-brew", "No lo instales desde una página que no sea la oficial ni con un script que te pase un agente", g)
    exige("4-quitar", "brew uninstall ffmpeg-full", guia)
    exige("4-quitar", "## Cómo quitarlo", guia)
    exige("4", "Antigravity no instala nada", g)
    return fallas


class TestOrdPos216(unittest.TestCase):
    MUTACIONES = [
        # 1. La skill.
        ("video", "- Subtítulos quemados desde un `.srt` de la carpeta.", "", "1-hace"),
        ("video", "- Nada de IA ni de funciones que generen imagen o sonido:", "- Puedes usar IA:", "1-no"),
        ("video", "Es de costo fijo: no gasta ni usa llaves", "Puede gastar", "1-costo"),
        ("video", "Corre solo en una corrida manual:", "Corre en cualquier corrida:", "1-costo"),
        ("video", "Solo usas los archivos que ya están en la carpeta de Drive del encargo",
         "Usas archivos de cualquier carpeta", "1-insumos"),
        ("video", "-protocol_whitelist file,pipe -i clip-2.mp4", "-i clip-2.mp4", "1-red"),
        ("video", "-protocol_whitelist file,pipe -i clip-1.mp4", "-i https://ejemplo.invalid/clip-1.mp4", "1-red"),
        ("video", "Nunca va una URL", "Puede ir una URL", "1-red"),
        ("video", "Copias los insumos de la carpeta del encargo a `~/estudio-edicion/<ID de la tarea>/`",
         "Trabajas sobre los originales", "1-copia"),
        ("video", "como un MP4 nuevo con el ID de la tarea en el nombre", "como un MP4", "1-copia"),
        ("video", "Al terminar, entregues o no, borras `~/estudio-edicion/<ID de la tarea>/` completa.",
         "Dejas la copia local.", "1-copia"),
        ("video", "- el sha256 del MP4,", "-", "1-rastro"),
        ("video", "- el comando `ffmpeg` completo, tal como corrió;", "", "1-rastro"),
        ("video", "los derechos de la música,", "", "1-rastro"),
        ("video", "el encargo es «no ejecutado», con el motivo «sin ffmpeg»", "lo instalas", "1-sin"),
        ("video", "solo salen de la carpeta del encargo o de las fuentes del sistema de macOS",
         "salen de donde sea", "1-fuentes"),
        ("video", "Cada fuente que uses va en «Qué falta verificar»", "Las fuentes no se reportan", "1-fuentes"),
        ("video", "test -x /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg && test", "command -v ffmpeg && test", "1-ruta"),
        ("video", "Nunca buscas `ffmpeg` en `PATH` ni usas otro binario", "Buscas `ffmpeg` en `PATH`", "1-ruta"),
        ("video", "cd ~/estudio-edicion/<ID de la tarea>/\n/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg -hide_banner",
         "cd ~/estudio-edicion/<ID de la tarea>/\nffmpeg -hide_banner", "1-ruta"),
        # 2. La lista blanca.
        ("skill", "- Edición local: `editar-video` ❓.", "- Edición local: ❓.", "2-lista"),
        ("skill", "Edita video en «taller» con FFmpeg, sin IA ni red (DEC-POS-059).",
         "De costo variable: edita video (DEC-POS-059).", "2-lista"),
        ("skill", "Un encargo con `editar-video`:", "Con `editar-video`:", "2-parrafo"),
        ("skill", "- Es de costo fijo, sin gasto ni llaves", "- Es barato", "2-parrafo"),
        ("skill", "- Solo corre en una corrida manual. En la corrida diaria", "- Corre siempre. En la corrida diaria",
         "2-parrafo"),
        ("skill", "- Solo entrega en `Drive «…»`, en la carpeta del encargo", "- Entrega donde sea", "2-parrafo"),
        ("skill", "`editar-video` entra en la lista por DEC-POS-059,", "`editar-video` entra en la lista,", "2-dec"),
        ("skill", "| 15 | «sin ffmpeg» |", "| 15 | «falta un programa» |", "2-motivos"),
        ("skill", "- Nunca ejecutas uno de `editar-video`:", "- Ejecutas uno de `editar-video`:", "2-diaria"),
        ("skill", "Para cada encargo de `editar-video`, da la lista", "Para cada encargo de `editar-video`, resume la lista",
         "2-reporte"),
        ("skill", "ORD-POS-215, ORD-POS-216 y", "ORD-POS-215 y", "2"),
        # 3. La convención.
        ("convencion", '"instrucciones": "skill: editar-video\\n', '"instrucciones": "skill: investigar\\n', "3"),
        ("convencion", "entregar_en: Drive «Marketing > Video piloto»", "entregar_en: Canva «Marketing > Video piloto»",
         "3"),
        # 4. La guía.
        ("guia", "HOMEBREW_NO_ANALYTICS=1 brew install ffmpeg-full", "brew install ffmpeg", "4-instalar"),
        ("guia", "Nunca le cambies el dueño a Homebrew con `chown` hacia «taller».", "", "4-instalar"),
        ("guia", "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe -version", "", "4-comprobar"),
        ("guia", "for f in ass drawtext overlay subtitles;", "for f in drawtext;", "4-comprobar"),
        ("guia", "Anota en tus notas la ruta y la versión", "Mira", "4-comprobar"),
        ("guia", "### Si Homebrew no está", "### Otros casos", "4-sin-brew"),
        ("guia", "brew uninstall ffmpeg-full", "brew cleanup", "4-quitar"),
    ]

    def setUp(self):
        self.textos = {"skill": SKILL_ENCARGOS.read_text(encoding="utf-8"),
                       "video": SKILL_VIDEO.read_text(encoding="utf-8"),
                       "convencion": CONVENCION.read_text(encoding="utf-8"),
                       "guia": GUIA.read_text(encoding="utf-8")}

    def test_criterios_se_cumplen(self):
        self.assertEqual(incumplidas_216(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, criterio in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50], nueva=nueva[:30]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_216(**mutados)
                self.assertTrue(any(f.startswith(f"{criterio}:") for f in fallas), fallas)

    def test_cada_criterio_tiene_su_mutacion(self):
        reglas = {"1-hace", "1-no", "1-costo", "1-insumos", "1-red", "1-copia", "1-rastro", "1-sin", "1-fuentes",
                  "1-ruta", "2", "2-lista", "2-parrafo", "2-dec", "2-motivos", "2-diaria", "2-reporte", "3",
                  "4-instalar", "4-comprobar", "4-sin-brew", "4-quitar"}
        self.assertEqual({m[3] for m in self.MUTACIONES}, reglas)

    def test_la_skill_no_trae_correos_ni_rutas_de_usuario(self):
        for texto in (self.textos["video"], self.textos["guia"]):
            self.assertNotRegex(texto, r"[\w.+-]+@[\w-]+\.[\w.]+")
            self.assertNotIn("/Users/", texto)


class TestPmAltaConEditarVideo(unittest.TestCase):
    """Criterio 3: el ejemplo de `editar-video` de la convención pasa por `pm-alta.sh` en seco (curl falso, sin token)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "curl").write_text(CURL_FALSO)
        (self.tmp / "curl").chmod(0o755)
        convencion = CONVENCION.read_text(encoding="utf-8")
        ejemplos = [json.loads(e) for e in re.findall(r"```json\n(.*?)```", convencion, re.S)]
        self.ejemplo = next(e for e in ejemplos if e["instrucciones"].startswith("skill: editar-video\n"))

    def alta(self, datos, documento=None):
        script = SCRIPT
        if documento is not None:
            raiz = self.tmp / "raiz"
            (raiz / "scripts").mkdir(parents=True, exist_ok=True)
            (raiz / "docs" / "antigravity").mkdir(parents=True, exist_ok=True)
            script = raiz / "scripts" / "pm-alta.sh"
            script.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
            (raiz / "docs" / "antigravity" / "skill-encargos.md").write_text(documento, encoding="utf-8")
        archivo = self.tmp / "tarea.json"
        archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        (self.tmp / "tarea.enviado.json").unlink(missing_ok=True)
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp),
                   "CODIGO_FALSO": "201"}
        return subprocess.run(["bash", str(script), "tareas", str(archivo)], env=entorno, capture_output=True,
                              text=True, timeout=30)

    def test_el_ejemplo_pasa(self):
        r = self.alta(self.ejemplo)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_sin_editar_video_en_la_lista_no_pasa(self):
        # Mutación: sin `editar-video` en «Skills permitidas», el mismo ejemplo se rechaza.
        documento = SKILL_ENCARGOS.read_text(encoding="utf-8")
        sin = documento.replace("- Edición local: `editar-video` ❓.", "- Edición local: ❓.")
        self.assertNotEqual(sin, documento)
        r = self.alta(self.ejemplo, sin)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("la skill «editar-video» no está en la lista blanca", r.stderr)
        # Y con el documento sin cambios, desde la misma copia, pasa: la copia no rompe nada.
        self.assertEqual(self.alta(self.ejemplo, documento).returncode, 0)

    def test_el_script_no_cambia(self):
        # ORD-POS-217 cambia pm-alta.sh a propósito (DEC-POS-060): lo que se comprueba es el commit de ORD-POS-216.
        commit = subprocess.run(["git", "log", "--format=%H", "-1", "--grep=^\\[ORD-POS-216\\]", "HEAD"],
                                cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not commit:
            self.skipTest("sin el commit de ORD-POS-216 en la historia para comparar")
        salida = subprocess.run(["git", "diff", "--quiet", f"{commit}^", commit, "--", "scripts/pm-alta.sh"], cwd=ROOT)
        if salida.returncode not in (0, 1):
            self.skipTest("sin el padre del commit de ORD-POS-216 para comparar")
        self.assertEqual(salida.returncode, 0, "ORD-POS-216 no cambia scripts/pm-alta.sh")


if __name__ == "__main__":
    unittest.main()
