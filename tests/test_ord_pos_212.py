"""ORD-POS-212 (DEC-POS-057, enmienda del punto (2) de DEC-POS-056): la skill de encargos tras la corrida real.

1. En Canva, costo fijo solo duplicando una base; `create-design`, crear desde un texto y toda función que gaste
   créditos de IA (o de la que no se sepa) son de costo variable, con `modo: manual` y los tres topes.
2. La base es la entrega de `Origen:` o un diseño nombrado entre «» en una línea `Alcance:` que ya está en su carpeta
   de destino; sin base, «no ejecutado» con el motivo «Canva sin base».
3. Sin créditos, o con el aviso de que una acción los gasta, se detiene: parcial y «tope alcanzado».
4. Solo abre en edición la copia de su encargo; lo demás, en lectura; el Brand Kit se puede leer.
5. Cada entrega de Canva dice los créditos de IA que gastó, 0 en costo fijo; el reporte los da por encargo.
6. Los ejemplos de Canva de costo fijo de la convención (ECO y BOT) parten de una base y pasan por `pm-alta.sh`.
7. El encabezado de la skill nombra esta orden.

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
from test_encargos_antigravity import CONVENCION, SKILL_ENCARGOS, comprobacion, mutar, plano, seccion  # noqa: E402
from test_encargos_ord_pos_205 import motivos  # noqa: E402
from test_pm_alta import CURL_FALSO, SCRIPT  # noqa: E402


def parrafo_canva(skill):
    """El párrafo «Canva» de la sección «Gasto», con sus viñetas, en una sola línea."""
    gasto = seccion(skill, "Gasto") if "\n## Gasto\n" in skill else ""
    if "**Canva** (" not in gasto:
        return ""
    cuerpo = gasto.split("**Canva** (", 1)[1]
    return plano(re.split(r"\n\n(?!- )", cuerpo, 1)[0])


def ejemplos_canva_fijos(convencion):
    """Los ejemplos JSON de la convención que entregan en Canva y no traen topes."""
    ejemplos = [json.loads(e) for e in re.findall(r"```json\n(.*?)```", convencion, re.S)]
    return [e for e in ejemplos
            if e["instrucciones"].split("\n")[1].startswith("entregar_en: Canva") and "costo_max_usd" not in e["instrucciones"]]


def incumplidas_212(skill, convencion):
    """Las reglas de ORD-POS-212 que los textos no cumplen, como «criterio: motivo». Vacía si todo está."""
    fallas = []

    def exige(criterio, frase, donde):
        if plano(frase) not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    canva = parrafo_canva(skill)
    gasto = plano(seccion(skill, "Gasto")) if "\n## Gasto\n" in skill else ""
    conv = plano(convencion)
    entregar = plano(seccion(skill, "Ejecutar y entregar"))
    reporte = plano(seccion(skill, "Reporte al propietario"))

    # 1. Costo fijo solo sobre una base; crear desde un texto y lo que gaste créditos (o no se sepa), costo variable.
    exige("1", "DEC-POS-057, que enmienda el punto (2) de DEC-POS-056", canva)
    exige("1", "Un encargo de Canva es de costo fijo solo si duplica una base y edita la copia sin ninguna función que "
               "gaste créditos de IA.", canva)
    exige("1", "Crear un diseño desde un texto, como `create-design`, y toda función de Canva que gaste créditos de IA "
               "son de costo variable: llevan `modo: manual`, los tres topes y su registro en «Estudio > Gasto».", canva)
    exige("1", "Si no sabes si una función gasta créditos, es de costo variable.", canva)
    if re.search(r"desde un texto[^.]*(?:es|cuenta como) (?:de )?costo fijo", gasto + " " + conv):
        fallas.append("1: vuelve «crear desde un texto es de costo fijo»")
    # 2. La base y el motivo fijo «Canva sin base».
    exige("2", "La base es la entrega que nombra `Origen:` o un diseño que el encargo nombra entre «» en una línea "
               "`Alcance:` y que ya está en su carpeta de destino.", canva)
    exige("2", "Si un encargo de costo fijo de Canva no tiene base, es «no ejecutado», con el motivo «Canva sin base»",
          canva)
    exige("2", "Entrega en `Canva «…»`, es de costo fijo y no tiene base", comprobacion(skill, 14) if "\n14. " in skill
          else "")
    tabla, _ = motivos(skill)
    if tabla.get("14") != ["Canva sin base"]:
        fallas.append("2: la tabla «Motivos» no da «Canva sin base» a la comprobación 14")
    # 3. Sin créditos se detiene, sin buscar otra vía.
    exige("3", "Si Canva responde que no hay créditos, o avisa que una acción los gasta, te detienes: no buscas otra "
               "función para terminar, entregas lo que tengas como entrega parcial y lo reportas con el motivo «tope "
               "alcanzado».", canva)
    # 4. Diseños ajenos, solo en lectura.
    exige("4", "Solo abres en edición la copia de tu encargo. Cualquier otro diseño (maestros, maquetas, plantillas o "
               "entregas) lo lees sin abrir una edición.", canva)
    exige("4", "Puedes leer el Brand Kit de la marca.", canva)
    # 5. Rastro de créditos en la ficha y en el reporte.
    exige("5", "Cada entrega de Canva dice en su ficha los créditos de IA que gastó, `creditos_ia: <n>`, con 0 en costo "
               "fijo", entregar)
    exige("5", "Para cada encargo de Canva, de costo fijo o variable, da los créditos de IA que gastó, 0 en costo fijo",
          reporte)
    # 6. La convención: la fila del gasto variable y los ejemplos de Canva de costo fijo parten de una base.
    exige("6", "también lo es crear un diseño en Canva desde un texto, como `create-design`, y toda función de Canva que "
               "gaste créditos de IA", conv)
    exige("6", "Un encargo de Canva de costo fijo parte de una base", conv)
    fijos = ejemplos_canva_fijos(convencion)
    if sorted(e["proyectoId"] for e in fijos) != ["BOT", "ECO"]:
        fallas.append("6: no hay un ejemplo de Canva de costo fijo de ECO y otro de BOT")
    for e in fijos:
        base = re.search(r"^Alcance: duplicar «[^»]+» y editar solo la copia\.$", e["instrucciones"], re.M) \
            or re.search(r"^Origen: \S", e.get("descripcion", ""), re.M)
        if not base:
            fallas.append(f"6: el ejemplo de Canva de {e['proyectoId']} no parte de una base")
    # 7. El encabezado nombra esta orden.
    if "ORD-POS-212" not in skill.split("\n## ", 1)[0]:
        fallas.append("7: el encabezado de la skill no nombra ORD-POS-212")
    return fallas


class TestOrdPos212(unittest.TestCase):
    """Los criterios 1 a 7 se cumplen y cada mutación hace fallar su regla."""

    # (documento, frase, mutación, criterio que debe fallar)
    MUTACIONES = [
        ("skill", "Un encargo de Canva es de costo fijo solo si duplica una base y edita la copia",
         "Un encargo de Canva es de costo fijo si crea o duplica un diseño", "1"),
        ("skill", "Si no sabes si una función gasta créditos, es de costo variable.",
         "Si no sabes si una función gasta créditos, es de costo fijo.", "1"),
        ("skill", "Crear un diseño desde un texto, como `create-design`, y toda", "Toda", "1"),
        ("skill", "(DEC-POS-057, que enmienda el punto (2) de DEC-POS-056", "(DEC-POS-056", "1"),
        ("convencion", "Un encargo de Canva de costo fijo parte de una base:",
         "Crear un diseño en Canva desde un texto es de costo fijo. Un encargo de Canva de costo fijo parte de una base:",
         "1"),
        ("skill", "o un diseño que el encargo nombra entre «» en una línea `Alcance:` y que ya está en su carpeta de "
                  "destino.", "o cualquier diseño.", "2"),
        ("skill", "| 14 | «Canva sin base» |\n", "", "2"),
        ("skill", "con el motivo «Canva sin base» (comprobación 14)", "sin motivo", "2"),
        ("skill", "14. Entrega en `Canva «…»`, es de costo fijo y no tiene base:", "14. Otra cosa:", "2"),
        ("skill", "te detienes: no buscas otra función para terminar,", "buscas otra función para terminar,", "3"),
        ("skill", "entregas lo que tengas como entrega parcial y lo reportas con el motivo «tope alcanzado».",
         "sigues con otra función.", "3"),
        ("skill", "Solo abres en edición la copia de tu encargo.", "Abres en edición lo que necesites leer.", "4"),
        ("skill", "lo lees sin abrir una edición.", "lo abres en edición para leerlo.", "4"),
        ("skill", "Puedes leer el Brand Kit de la marca.", "", "4"),
        ("skill", "`creditos_ia: <n>`, con 0 en costo fijo", "si gastó alguno", "5"),
        ("skill", "Para cada encargo de Canva, de costo fijo o variable, da los créditos de IA que gastó, 0 en costo "
                  "fijo (DEC-POS-057).", "", "5"),
        ("convencion", r"\nAlcance: duplicar «Post base del lanzamiento» y editar solo la copia.", "", "6"),
        ("convencion", r"\nAlcance: duplicar «Portada base del catálogo» y editar solo la copia.", "", "6"),
        ("convencion", "también lo es crear un diseño en Canva desde un texto,", "también lo es generar en Canva,", "6"),
        ("skill", "ORD-POS-209, ORD-POS-212, ORD-POS-213", "ORD-POS-209, ORD-POS-213", "7"),
    ]

    def setUp(self):
        self.textos = {"skill": SKILL_ENCARGOS.read_text(encoding="utf-8"),
                       "convencion": CONVENCION.read_text(encoding="utf-8")}

    def test_criterios_1_a_7_se_cumplen(self):
        self.assertEqual(incumplidas_212(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, criterio in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50], nueva=nueva[:30]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_212(**mutados)
                self.assertTrue(any(f.startswith(f"{criterio}:") for f in fallas), fallas)

    def test_cada_criterio_tiene_su_mutacion(self):
        self.assertEqual(sorted({m[3] for m in self.MUTACIONES}), ["1", "2", "3", "4", "5", "6", "7"])


class TestEjemplosCanvaPasanPmAlta(unittest.TestCase):
    """Criterio 6: cada ejemplo de Canva de costo fijo pasa por `pm-alta.sh`, en seco (curl simulado, sin token)."""

    def test_cada_ejemplo_de_canva_pasa(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "curl").write_text(CURL_FALSO)
        (tmp / "curl").chmod(0o755)
        entorno = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "DIR_FALSO": str(tmp), "CODIGO_FALSO": "201"}
        fijos = ejemplos_canva_fijos(CONVENCION.read_text(encoding="utf-8"))
        self.assertEqual(len(fijos), 2)
        for n, ejemplo in enumerate(fijos):
            with self.subTest(proyecto=ejemplo["proyectoId"]):
                archivo = tmp / f"ejemplo{n}.json"
                archivo.write_text(json.dumps(ejemplo, ensure_ascii=False), encoding="utf-8")
                r = subprocess.run(["bash", str(SCRIPT), "tareas", str(archivo)], env=entorno, capture_output=True,
                                   text=True, timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
