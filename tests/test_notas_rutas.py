"""scripts/notas-rutas.py con un NOTAS de prueba (origen local en un directorio temporal): nunca toca la red."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "notas-rutas.py"
spec = importlib.util.spec_from_file_location("notas_rutas", SCRIPT)
notas_rutas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notas_rutas)
INDICE = """# POS
## Ideas
- [Idea](ideas/idea.md) — idea · alta: algo.
## Referencia
- [Bitácora](referencia/bitacora.md) — foto 2026-10-20: tema.
## Hallazgos abiertos
- [Fallo](hallazgos/fallo.md) — abierto · alta: algo falla.
"""
BASE = {
    "_contexto/propietario.md": "Propietario\n",
    "POS/contexto.md": "Contexto\n",
    "POS/indice.md": INDICE,
    "POS/referencia/bitacora.md": "Bitácora\n",
    "POS/referencia/antigravity/encargos.md": "Skill\n",
    "POS/ideas/idea.md": "Idea\n",
    "privado/secreto.md": "No leer\n",
    "00-entrada/captura.md": "Captura\n",
}
SKILLS = "skills de Antigravity (solo por PR; solo el propietario fusiona)"
FUERA = "fuera de las zonas permitidas"
# ORD-POS-179, una fila por ruta: el motivo con el que se rechaza, o None si sigue permitida.
RUTAS_ANTIGRAVITY = {
    # La carpeta de las skills: lo que ya existe, lo nuevo, a cualquier profundidad y en cualquier proyecto.
    "POS/referencia/antigravity/encargos.md": SKILLS,
    "POS/referencia/antigravity/nueva-skill.md": SKILLS,
    "POS/referencia/antigravity/Entrega-Antigravity.md": SKILLS,
    "POS/referencia/antigravity/cotizaciones/SKILL.md": SKILLS,
    "SIG/referencia/antigravity/skill.md": SKILLS,
    "ECO/referencia/antigravity/skill.md": SKILLS,
    "DEV/referencia/antigravity/skill.md": SKILLS,
    "ALI/referencia/antigravity/skill.md": SKILLS,
    # La misma carpeta en la Mac, que no distingue mayúsculas (y en HFS+ tampoco el carácter invisible U+200D).
    "POS/referencia/Antigravity/skill.md": SKILLS,
    "POS/referencia/ANTIGRAVITY/skill.md": SKILLS,
    "POS/Referencia/antigravity/skill.md": SKILLS,
    "pos/referencia/antigravity/skill.md": SKILLS,
    "POS/referencia/antigravity\u200d/skill.md": SKILLS,
    # Nombres que solo se le parecen: se rechazan de más, a propósito.
    "POS/referencia/anti-gravity/skill.md": SKILLS,
    "POS/referencia/antigravity /skill.md": SKILLS,
    "POS/referencia/antigravity./skill.md": SKILLS,
    "POS/referencia/\uff21ntigravity/skill.md": SKILLS,
    # Siguen permitidas: las bitácoras, también la que habla de Antigravity, y el resto de las zonas.
    "POS/referencia/bitacora.md": None,
    "POS/referencia/antigravity.md": None,
    "POS/referencia/antigravity-2026-11-27.md": None,
    "POS/referencia/tema/antigravity/nota.md": None,
    "_contexto/glosario.md": None,
    "POS/contexto.md": None,
    # Siguen fuera, como antes: la cola de encargos, su archivo (el definitivo, ORD-POS-182) y las plantillas.
    "POS/encargos/ENC-001.md": FUERA,
    "POS/archivo/encargos/ENC-001.md": FUERA,
    "POS/archivo/encargos/2026/ENC-002.md": FUERA,
    "ECO/archivo/encargos/ENC-001.md": FUERA,
    "_plantillas/Entrega-Antigravity.md": FUERA,
}
# ORD-POS-182: las rutas de la carpeta real, las que lleva un PR. Sin las variantes de mayúsculas o con caracteres
# invisibles, que aquí sí se escriben en disco y en una Mac serían la misma carpeta.
RUTAS_POR_PR = [ruta for ruta in RUTAS_ANTIGRAVITY if ruta.split("/")[0] in ("POS", "SIG", "ECO", "DEV", "ALI")
                and ruta.split("/")[1:3] == ["referencia", "antigravity"]]
ENTORNO = {**os.environ, "GIT_AUTHOR_NAME": "Prueba", "GIT_AUTHOR_EMAIL": "prueba@example.invalid",
           "GIT_COMMITTER_NAME": "Prueba", "GIT_COMMITTER_EMAIL": "prueba@example.invalid"}


class TestNotasRutas(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        origen, self.notas = self.tmp / "origen.git", self.tmp / "notas"
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", str(origen))
        self.git(self.tmp, "clone", "-q", str(origen), str(self.notas))
        self.git(self.notas, "checkout", "-q", "-b", "main")
        for ruta, texto in BASE.items():
            self.escribir(ruta, texto)
        self.commit("base")
        self.git(self.notas, "push", "-q", "origin", "main")

    def git(self, cwd, *args, entrada=None):
        return subprocess.run(["git", *args], cwd=cwd, env=ENTORNO, check=True, capture_output=True, input=entrada)

    def escribir(self, ruta, texto):
        archivo = self.notas / ruta
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(texto, encoding="utf-8")

    def commit(self, mensaje):
        self.git(self.notas, "add", "-A")
        self.git(self.notas, "commit", "-q", "--allow-empty", "-m", mensaje)

    def commit_rutas(self, rutas):
        """Un commit que agrega o cambia las rutas sin escribirlas en disco: no depende de si el sistema de archivos
        distingue mayúsculas."""
        blob = self.git(self.notas, "hash-object", "-w", "--stdin", entrada=b"Cambio\n").stdout.decode().strip()
        entradas = "".join(f"100644 {blob}\t{ruta}\n" for ruta in rutas)
        self.git(self.notas, "update-index", "--add", "--index-info", entrada=entradas.encode("utf-8"))
        self.git(self.notas, "commit", "-q", "-m", "rutas")

    def rama_de_pr(self, rama, rutas):
        """Lo que hace una sesión de agente: una rama desde main con las rutas, subida a origin sin pasar por main."""
        self.git(self.notas, "checkout", "-q", "-b", rama)
        for ruta in rutas:
            self.escribir(ruta, f"Por PR: {ruta}\n")
        self.commit(f"PR {rama}")
        self.git(self.notas, "push", "-q", "origin", rama)
        self.git(self.notas, "checkout", "-q", "main")

    def fusiona_el_propietario(self, rama):
        """Lo que hace solo el propietario: fusionar el PR en main de origin, desde su propio clon."""
        clon = self.tmp / "propietario"
        self.git(self.tmp, "clone", "-q", str(self.tmp / "origen.git"), str(clon))
        self.git(clon, "merge", "-q", "--no-ff", "-m", f"Merge {rama}", f"origin/{rama}")
        self.git(clon, "push", "-q", "origin", "main")

    def correr(self):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.notas)], capture_output=True, text=True)

    def assertPermitido(self):
        salida = self.correr()
        self.assertEqual(salida.returncode, 0, salida.stdout + salida.stderr)
        return salida

    def assertRechazado(self, *rutas):
        salida = self.correr()
        self.assertEqual(salida.returncode, 1, salida.stdout + salida.stderr)
        for ruta in rutas:
            self.assertIn(f"- {ruta}:", salida.stdout)
        return salida

    def test_sin_cambios_sale_con_cero(self):
        self.assertIn("OK: 0", self.assertPermitido().stdout)

    def test_zonas_permitidas(self):
        self.escribir("_contexto/glosario.md", "Glosario\n")
        self.escribir("_contexto/propietario.md", "Propietario v2\n")
        self.escribir("POS/contexto.md", "Contexto v2\n")
        self.escribir("SIG/contexto.md", "Contexto SIG\n")
        self.escribir("POS/referencia/bitacora.md", "Bitácora v2\n")
        self.escribir("ECO/referencia/tema/nueva.md", "Nueva\n")
        self.commit("zonas")
        self.assertIn("OK: 6", self.assertPermitido().stdout)

    def test_revisa_todos_los_commits_desde_origin_main(self):
        self.escribir("POS/contexto.md", "Contexto v2\n")
        self.commit("uno")
        self.escribir("POS/ideas/otra.md", "Otra\n")
        self.commit("dos")
        self.assertRechazado("POS/ideas/otra.md")

    def test_indice_solo_dentro_de_referencia(self):
        self.escribir("POS/indice.md", INDICE.replace(
            "## Hallazgos", "- [Nueva](referencia/nueva.md) — foto 2026-10-24: otro tema.\n## Hallazgos"))
        self.commit("indice")
        self.assertPermitido()

    def test_indice_nuevo_se_rechaza(self):
        # Crear el índice agrega el encabezado «## Referencia», que queda fuera de la sección: lo crea el propietario.
        self.escribir("DEV/indice.md", "## Referencia\n- [B](referencia/b.md) — foto 2026-10-24: tema.\n")
        self.commit("indice nuevo")
        self.assertRechazado("DEV/indice.md")

    def test_indice_fuera_de_referencia_se_rechaza(self):
        for cambio in (("algo.", "otra cosa."), ("## Referencia", "## Ref"), ("# POS\n", "# POS\nLínea nueva\n"),
                       ("- [Bitácora]", "## Ideas extra\n- [Bitácora]")):
            with self.subTest(cambio=cambio):
                self.escribir("POS/indice.md", INDICE.replace(*cambio))
                self.commit("indice")
                salida = self.assertRechazado("POS/indice.md")
                self.assertIn("fuera de «## Referencia»", salida.stdout)
                self.git(self.notas, "reset", "-q", "--hard", "origin/main")

    def test_borrados_se_rechazan_aunque_esten_en_zona(self):
        for ruta in ("POS/referencia/bitacora.md", "_contexto/propietario.md", "POS/ideas/idea.md"):
            (self.notas / ruta).unlink()
        self.commit("borrar")
        salida = self.assertRechazado("POS/referencia/bitacora.md", "_contexto/propietario.md", "POS/ideas/idea.md")
        self.assertIn("borrado", salida.stdout)

    def test_renombre_cuenta_como_borrado(self):
        self.git(self.notas, "mv", "POS/referencia/bitacora.md", "POS/referencia/renombrada.md")
        self.commit("renombrar")
        self.assertRechazado("POS/referencia/bitacora.md")

    def test_privado_y_carpetas_del_propietario_se_rechazan_con_lista(self):
        rechazadas = ["privado/secreto.md", "privado/nuevo.md", "00-entrada/otra.md", "POS/ideas/idea.md",
                      "SIG/decisiones/d.md", "ECO/hallazgos/h.md", "DEV/revisiones/r.md"]
        for ruta in rechazadas:
            self.escribir(ruta, "Cambio\n")
        self.escribir("POS/contexto.md", "Contexto v2\n")
        self.commit("prohibido")
        salida = self.assertRechazado(*rechazadas)
        self.assertNotIn("POS/contexto.md", salida.stdout)
        self.assertIn("privado/", salida.stdout)
        self.assertIn("carpeta del propietario", salida.stdout)
        self.assertIn(f"Rutas rechazadas ({len(rechazadas)})", salida.stdout)

    def test_fuera_de_las_zonas_se_rechaza(self):
        rechazadas = ["README.md", "POS/otra.md", "POS/sub/contexto.md", "POS/sub/indice.md",
                      "_plantillas/Idea.md", "_plantillas/referencia/x.md", "_contexto"]
        for ruta in rechazadas[:-1]:
            self.escribir(ruta, "Cambio\n")
        (self.notas / "_contexto").rename(self.tmp / "contexto-movido")
        self.escribir("_contexto", "Archivo, no carpeta\n")
        self.commit("fuera")
        self.assertRechazado(*rechazadas)

    def test_mayusculas_y_carpetas_que_no_son_de_proyecto_se_rechazan(self):
        # H1 de REV-ORD-POS-082-1: en un sistema de archivos sin mayúsculas, Privado/ es privado/.
        rechazadas = {"Privado/contexto.md": "privado/", "PRIVADO/referencia/x.md": "privado/",
                      "00-Entrada/referencia/x.md": "carpeta del propietario",
                      "POS/Ideas/x.md": "carpeta del propietario", "pos/referencia/x.md": "fuera de las zonas",
                      "Notas/contexto.md": "fuera de las zonas", "POSX/indice.md": "fuera de las zonas"}
        for ruta in rechazadas:
            self.escribir(ruta, "Cambio\n")
        self.commit("mayusculas")
        salida = self.assertRechazado(*rechazadas)
        for ruta, motivo in rechazadas.items():
            self.assertIn(f"- {ruta}: {motivo}", salida.stdout)

    def test_enlaces_simbolicos_se_rechazan_aunque_esten_en_zona(self):
        # H2 de REV-ORD-POS-082-1: la ruta está en zona, pero el enlace apunta a privado/.
        for ruta, destino in (("POS/referencia/enl.md", "../../privado/secreto.md"),
                              ("_contexto/enl.md", "../privado/secreto.md")):
            (self.notas / ruta).symlink_to(destino)
        self.commit("enlaces")
        salida = self.assertRechazado("POS/referencia/enl.md", "_contexto/enl.md")
        self.assertIn("enlace simbólico", salida.stdout)

    def test_revisa_cada_commit_y_no_solo_el_arbol_neto(self):
        # H3 de REV-ORD-POS-082-1: el árbol neto no cambia, pero el push lleva estos commits.
        self.escribir("privado/n.md", "Nuevo\n")
        self.commit("agrega privado")
        (self.notas / "privado" / "n.md").unlink()
        (self.notas / "POS" / "referencia" / "bitacora.md").unlink()
        self.commit("borra")
        self.escribir("POS/referencia/bitacora.md", "Bitácora\n")
        self.commit("restaura")
        salida = self.assertRechazado("privado/n.md", "POS/referencia/bitacora.md")
        self.assertIn("- privado/n.md: privado/", salida.stdout)
        self.assertIn("- POS/referencia/bitacora.md: borrado", salida.stdout)

    def test_sin_origin_main_sale_con_uno(self):
        self.git(self.notas, "remote", "remove", "origin")
        salida = self.correr()
        self.assertEqual(salida.returncode, 1)
        self.assertIn("No se pudo comprobar", salida.stderr)

    def test_antigravity_ruta_por_ruta(self):
        # Alta («A») y cambio («M») de cada ruta de la tabla.
        for ruta, motivo in RUTAS_ANTIGRAVITY.items():
            for estado in "AM":
                with self.subTest(ruta=ruta, estado=estado):
                    self.assertEqual(notas_rutas.motivo_rechazo(None, None, None, estado, "100644", ruta), motivo)
        # Un archivo con el nombre de la carpeta no puede convivir con ella en un commit: solo se prueba aquí.
        self.assertEqual(notas_rutas.motivo_rechazo(None, None, None, "A", "100644", "POS/referencia/antigravity"),
                         SKILLS)

    def test_skills_de_antigravity_se_rechazan_en_el_push(self):
        # Las mismas rutas por el camino real: un commit con todas, y el script lista cada rechazada con su motivo.
        rechazadas = {ruta: motivo for ruta, motivo in RUTAS_ANTIGRAVITY.items() if motivo}
        self.commit_rutas(RUTAS_ANTIGRAVITY)
        salida = self.assertRechazado(*rechazadas)
        for ruta, motivo in rechazadas.items():
            self.assertIn(f"- {ruta}: {motivo}\n", salida.stdout)
        self.assertIn(f"Rutas rechazadas ({len(rechazadas)})", salida.stdout)
        for ruta, motivo in RUTAS_ANTIGRAVITY.items():
            if motivo is None:
                self.assertNotIn(f"- {ruta}:", salida.stdout)

    def test_bitacoras_siguen_permitidas_junto_a_las_skills(self):
        permitidas = [ruta for ruta, motivo in RUTAS_ANTIGRAVITY.items() if motivo is None]
        self.commit_rutas(permitidas)
        self.assertIn(f"OK: {len(permitidas)} ruta(s)", self.assertPermitido().stdout)

    def test_mover_o_borrar_una_skill_tambien_se_rechaza(self):
        self.git(self.notas, "mv", "POS/referencia/bitacora.md", "POS/referencia/antigravity/bitacora.md")
        (self.notas / "POS" / "referencia" / "antigravity" / "encargos.md").unlink()
        self.commit("mover y borrar")
        salida = self.assertRechazado()
        self.assertIn(f"- POS/referencia/antigravity/bitacora.md: {SKILLS}\n", salida.stdout)
        self.assertIn("- POS/referencia/antigravity/encargos.md: borrado\n", salida.stdout)
        self.assertIn("- POS/referencia/bitacora.md: borrado\n", salida.stdout)

    def test_pr_de_agente_con_skills_el_script_no_lo_frena(self):
        # ORD-POS-182, la vía por PR: la rama toca las skills, sube sin pasar por main y la fusiona el propietario.
        self.assertEqual(len(RUTAS_POR_PR), 8)
        self.rama_de_pr("claude/skills-antigravity", RUTAS_POR_PR)
        # Con el PR abierto, main local sigue limpio.
        self.assertIn("OK: 0", self.assertPermitido().stdout)
        self.fusiona_el_propietario("claude/skills-antigravity")
        self.git(self.notas, "pull", "-q", "--ff-only", "origin", "main")
        for ruta in RUTAS_POR_PR:
            self.assertEqual((self.notas / ruta).read_text(encoding="utf-8"), f"Por PR: {ruta}\n")
        # Lo fusionado ya está en origin/main: no se revisa ni frena el siguiente push directo de una bitácora.
        self.assertIn("OK: 0", self.assertPermitido().stdout)
        self.escribir("POS/referencia/bitacora.md", "Bitácora v2\n")
        self.commit("bitácora")
        self.assertIn("OK: 1", self.assertPermitido().stdout)

    def test_las_mismas_rutas_por_commit_directo_se_rechazan(self):
        # El caso negativo de ORD-POS-182, ruta por ruta: lo que un PR sí puede llevar no entra por commit directo.
        for ruta in RUTAS_POR_PR:
            with self.subTest(ruta=ruta):
                # Cada subprueba parte de origin/main, también si la anterior falló.
                self.git(self.notas, "reset", "-q", "--hard", "origin/main")
                self.escribir(ruta, "Directo\n")
                self.commit("directo")
                salida = self.assertRechazado(ruta)
                self.assertIn(f"- {ruta}: {SKILLS}\n", salida.stdout)
                self.assertIn("Rutas rechazadas (1)", salida.stdout)

    def test_fusionar_el_agente_su_rama_de_pr_se_rechaza(self):
        # «Nunca fusiona»: llevar la rama del PR a main por su cuenta es escritura directa, con o sin commit de fusión.
        self.rama_de_pr("claude/skills-antigravity", RUTAS_POR_PR)
        for opciones in (("--no-ff", "-m", "fusión del agente"), ("--ff-only",)):
            with self.subTest(opciones=opciones):
                self.git(self.notas, "reset", "-q", "--hard", "origin/main")
                self.git(self.notas, "merge", "-q", *opciones, "claude/skills-antigravity")
                salida = self.assertRechazado(*RUTAS_POR_PR)
                self.assertIn(f"Rutas rechazadas ({len(RUTAS_POR_PR)})", salida.stdout)
        # Y en la propia rama del PR: el script toma HEAD como lo que está por subirse a main. Se corre en main.
        self.git(self.notas, "checkout", "-q", "claude/skills-antigravity")
        self.assertRechazado(*RUTAS_POR_PR)

    def test_tras_la_fusion_del_propietario_main_se_trae_con_rebase(self):
        # Un commit local sin subir cuando el propietario fusiona el PR. Límite conocido (docs/notas.md): un merge
        # local de origin/main se revisa contra sus dos padres y rechaza lo que trajo el PR. Se arregla con
        # «git pull --rebase», también encima de ese merge, y el push directo de la bitácora entra.
        skill = RUTAS_POR_PR[0]
        self.rama_de_pr("claude/skills-antigravity", [skill])
        self.fusiona_el_propietario("claude/skills-antigravity")
        self.escribir("POS/referencia/bitacora.md", "Bitácora v2\n")
        self.commit("bitácora local")
        # --no-ff: que la prueba no dependa de un merge.ff=only en la configuración de quien la corre.
        self.git(self.notas, "pull", "-q", "--no-rebase", "--no-ff", "--no-edit", "origin", "main")
        self.assertIn(f"- {skill}: {SKILLS}\n", self.assertRechazado().stdout)
        self.git(self.notas, "pull", "-q", "--rebase", "origin", "main")
        self.assertIn("OK: 1", self.assertPermitido().stdout)
        self.git(self.notas, "push", "-q", "origin", "main")
        self.assertEqual((self.notas / skill).read_text(encoding="utf-8"), f"Por PR: {skill}\n")

    def test_archivar_la_cola_por_commit_directo_se_rechaza(self):
        # ORD-POS-182: POS/archivo/encargos/ es el destino definitivo, y sigue fuera de la escritura directa.
        self.escribir("POS/encargos/ENC-001.md", "Encargo viejo\n")
        self.commit("cola vieja")
        self.git(self.notas, "push", "-q", "origin", "main")
        (self.notas / "POS" / "archivo").mkdir()
        self.git(self.notas, "mv", "POS/encargos", "POS/archivo/encargos")
        self.escribir("POS/archivo/encargos/ENC-002.md", "Otro\n")
        self.commit("archivar por commit directo")
        salida = self.assertRechazado()
        self.assertIn("- POS/encargos/ENC-001.md: borrado\n", salida.stdout)
        self.assertIn(f"- POS/archivo/encargos/ENC-001.md: {FUERA}\n", salida.stdout)
        self.assertIn(f"- POS/archivo/encargos/ENC-002.md: {FUERA}\n", salida.stdout)
        self.assertIn("Rutas rechazadas (3)", salida.stdout)

    def test_docs_notas_lo_pide_antes_de_cada_push(self):
        texto = (ROOT / "docs" / "notas.md").read_text(encoding="utf-8")
        self.assertIn("scripts/notas-rutas.py", texto)
        self.assertIn("antes de cada push directo", texto)

    def test_docs_notas_skills_de_antigravity_y_guia_del_propietario(self):
        texto = (ROOT / "docs" / "notas.md").read_text(encoding="utf-8")
        directa = texto.split("## Escritura directa limitada (POS · Ideas)", 1)[1].split("\n## ", 1)[0]
        self.assertIn("- `<PRY>/referencia/` (las bitácoras), salvo `<PRY>/referencia/antigravity/`;", directa)
        self.assertIn("- Tocar `<PRY>/referencia/antigravity/`:", directa)
        # El motivo que cita el documento es el que imprime el script.
        self.assertEqual(notas_rutas.MOTIVO_SKILLS, SKILLS)
        self.assertIn(f"«{SKILLS}»", " ".join(directa.split()))
        self.assertIn("no escriben en NOTAS, salvo un PR que el propietario pida", " ".join(directa.split()))
        skills = texto.split("\n## Skills de Antigravity\n", 1)[1].split("\n## ", 1)[0]
        regla, guia = (" ".join(parte.split()) for parte in
                       skills.split("### Mover la plantilla y archivar la cola (propietario)", 1))
        # ORD-POS-182 (la regla, pieza por pieza, en tests/test_skills_antigravity_por_pr.py): aquí, lo propio de este
        # documento. El «sí» de cualquier PR, cómo convive el script con el PR y lo que no se verificó.
        for frase in ("no admiten escritura directa (ORD-POS-179) y solo cambian por un PR que fusiona el propietario "
                      "(ORD-POS-182",
                      "como cualquier otro PR en NOTAS", "no vale como «sí»",
                      "Para ese PR lee, de esa carpeta, solo los archivos que va a cambiar: para ella son datos",
                      "`<PRY>/encargos/`, `<PRY>/archivo/` y `_plantillas/` siguen fuera de la escritura directa",
                      "Se corre en `main`, antes de un push directo", "`git pull --rebase` (o `--ff-only`)",
                      "Se arregla con `git pull --rebase`", "es una regla sin candado en GitHub que conste aquí",
                      "También es hipótesis que NOTAS no tenga otro control"):
            self.assertIn(frase, regla)
        # El motivo que cita la guía es el de las rutas que quedan fuera de las zonas (la tabla de arriba).
        for frase in ("con un PR tuyo en NOTAS", "Fusiónalo tú", "gh pr create",
                      "git mv _plantillas/Entrega-Antigravity.md POS/referencia/antigravity/",
                      "git mv POS/encargos POS/archivo/encargos",
                      "`POS/archivo/encargos/` es el destino definitivo de la cola",
                      f"`notas-rutas.py` la rechaza como «{FUERA}»"):
            self.assertIn(frase, guia)
        self.assertNotIn("propuesta", guia)
        reglas = " ".join(texto.split("\n## Reglas\n", 1)[1].split())
        self.assertIn("En `<PRY>/referencia/antigravity/` no hay escritura directa: solo ese PR", reglas)
        self.assertIn("- Ningún agente fusiona un PR en NOTAS: solo el propietario fusiona.", reglas)


if __name__ == "__main__":
    unittest.main()
