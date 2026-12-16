"""ORD-POS-209 (DEC-POS-054 y 056): hallazgos de las revisiones de 205, 206 y 208.

1. El rastro de un gasto sin registrar se apaga con dos cosas: el registro del propietario y la carpeta local sin el
   archivo; un reporte con el motivo solo cuenta sin ese registro.
2. «Copia nueva» y «Límites» nombran la carpeta local como única excepción.
3. Sin carpeta local, el reporte lo dice con «rastro local sin escribir» y ninguna corrida de costo variable sigue.
4. La fila «10, gasto» da texto fijo al costo variable sin `modo: manual` y a la estimación sobre `costo_max_usd`.
5. `paquete-aprobacion` y `reporte-semanal` nombran `director-marketing` en su primera línea.
6. Las dos menciones de Figma en `director-marketing` y los sinónimos de «cerrar» en la fila del PM (las reglas viven en
   `test_coherencia_ronda3.py`; aquí, sus mutaciones).

Cada regla tiene su mutación: si el texto deja de decirla, la suite falla.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_coherencia_ronda3 import (CONVENCION, MARKETING, faltas_convencion, faltas_marketing,  # noqa: E402
                                    leer)
from test_coherencia_ronda3 import mutar as mutar_literal  # noqa: E402
from test_encargos_antigravity import SKILL_ENCARGOS, capa_del_gasto, mutar, plano, seccion  # noqa: E402
from test_encargos_ord_pos_205 import motivos  # noqa: E402

SKILLS = Path(__file__).resolve().parents[1] / ".claude" / "skills"
LOCAL = "la carpeta local `~/estudio-gasto-sin-registrar/` de «taller»"


def registro(skill):
    gasto = seccion(skill, "Gasto")
    return plano(gasto.split("**Registro de gasto.**", 1)[1].split("\n\n", 1)[0]) if "**Registro de gasto.**" in gasto \
        else ""


def faltas_encargos(skill):
    """Las reglas de los criterios 1 a 4 que la skill de encargos no cumple, como «criterio: motivo»."""
    fallas = []

    def exige(criterio, frase, donde):
        if plano(frase) not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    dos, uno, tres = capa_del_gasto(skill, "2"), capa_del_gasto(skill, "1"), capa_del_gasto(skill, "3")
    tabla, despues = motivos(skill)
    gasto10 = tabla.get("10, gasto", [])

    # 1. El rastro se apaga.
    exige("1", "**El rastro se apaga** solo cuando se cumplen dos cosas: en «Estudio > Gasto» hay un registro con el ID "
               "de esa tarea y la fecha del gasto, que deja el propietario; y la carpeta local ya no tiene el archivo "
               "de ese gasto.", dos)
    exige("1", "un reporte con el motivo «registro de gasto sin escribir» o «rastro local sin escribir» solo cuenta si "
               "no existe ese registro.", dos)
    exige("1", "Un registro que deja el propietario no apaga el rastro mientras la carpeta local tenga el archivo de ese "
               "gasto.", dos)
    exige("1", "trae el motivo «registro de gasto sin escribir» o «rastro local sin escribir».", dos)
    if "te lo diga en la conversación" in dos:
        fallas.append("1: el rastro se apaga solo con decirlo en la conversación")

    # 2. La carpeta local se nombra en «Copia nueva» y en «Límites».
    # ORD-POS-216: la copia de trabajo de `editar-video` es la otra excepción (DEC-POS-059, punto 4).
    exige("2", f"Las únicas excepciones a «no creas carpetas» son {LOCAL}, que solo creas para el rastro de un gasto sin "
               "registrar", plano(seccion(skill, "Copia nueva")))
    exige("2", f"deja entregas, el registro de gasto y el reporte de la corrida. Las únicas excepciones son {LOCAL}, donde "
               "dejas el rastro de un gasto sin registrar", plano(seccion(skill, "Límites")))

    # 3. Sin carpeta local.
    exige("3", "Si no puedes crear esa carpeta o dejar en ella ese archivo, el reporte lo dice con el motivo «rastro "
               "local sin escribir»", registro(skill))
    exige("3", "ninguna corrida de costo variable sigue hasta que el propietario registre ese gasto.", registro(skill))
    if "rastro local sin escribir" not in despues:
        fallas.append("3: «rastro local sin escribir» no está entre los motivos a media ejecución")

    # 4. Motivos completos de la fila «10, gasto», y la capa que los da.
    for motivo, capa, frase in (
            ("estimación sobre el tope del encargo", uno,
             "Si la estimación pasa de `costo_max_usd`, no lo ejecutes. Es «no ejecutado», con el motivo «estimación "
             "sobre el tope del encargo», y no generas nada."),
            ("sin modo manual", tres,
             "Si en una corrida manual no trae `modo: manual`, «no ejecutado», con el motivo «sin modo manual».")):
        if motivo not in gasto10:
            fallas.append(f"4: la fila «10, gasto» no trae «{motivo}»")
        exige("4", frase, capa)
    return fallas


def primera_linea(texto):
    """La primera línea con texto después del título `# …`."""
    cuerpo = texto.split("\n# ", 1)[1].split("\n", 1)[1]
    return next(linea for linea in cuerpo.splitlines() if linea.strip())


def faltas_referencia(textos):
    return [f"5: {n} no nombra `director-marketing` en su primera línea" for n, t in textos.items()
            if "`director-marketing`" not in primera_linea(t)]


def leer_referencias():
    return {n: (SKILLS / n / "SKILL.md").read_text(encoding="utf-8") for n in ("paquete-aprobacion", "reporte-semanal")}


class TestArchivosReales(unittest.TestCase):
    def test_skill_de_encargos(self):
        self.assertEqual(faltas_encargos(SKILL_ENCARGOS.read_text(encoding="utf-8")), [])

    def test_referencia_directa(self):
        self.assertEqual(faltas_referencia(leer_referencias()), [])


class TestMutaciones(unittest.TestCase):
    def setUp(self):
        self.skill = SKILL_ENCARGOS.read_text(encoding="utf-8")

    def assertMata(self, frase, nueva, criterio):
        with self.subTest(criterio=criterio, mutacion=frase[:70]):
            fallas = faltas_encargos(mutar(self.skill, frase, nueva))
            self.assertTrue([f for f in fallas if f.startswith(f"{criterio}:")], f"sobrevive: {frase}")

    def test_criterio_1_el_rastro_se_apaga(self):
        self.assertMata("; y la carpeta local ya no tiene el archivo de ese gasto.", ".", "1")
        self.assertMata("en «Estudio > Gasto» hay un registro con el ID de esa tarea y la fecha del gasto, que deja el "
                        "propietario; y", "el propietario te lo dice en la conversación; y", "1")
        self.assertMata("solo cuenta si no existe ese registro.", "cuenta siempre.", "1")
        self.assertMata("Un registro que deja el propietario no apaga el rastro mientras la carpeta local tenga el "
                        "archivo de ese gasto.", "", "1")
        self.assertMata("«registro de gasto sin escribir» o «rastro local sin escribir». El primero",
                        "«registro de gasto sin escribir». El primero", "1")
        self.assertMata("hasta que el propietario lo registre y se apague su rastro.",
                        "hasta que el propietario lo registre y te lo diga en la conversación de una corrida manual.",
                        "1")

    def test_criterio_2_la_carpeta_local_se_nombra(self):
        self.assertMata("Las únicas excepciones a «no creas carpetas» son la carpeta local", "Tampoco creas", "2")
        self.assertMata("Las únicas excepciones son la carpeta local `~/estudio-gasto-sin-registrar/` de «taller», donde "
                        "dejas el rastro de un gasto sin registrar (sección «Gasto»),", "", "2")

    def test_criterio_3_sin_carpeta_local(self):
        self.assertMata("el reporte lo dice con el motivo «rastro local sin escribir»", "lo dices en el reporte", "3")
        self.assertMata("y ninguna corrida de costo variable sigue hasta que el propietario registre ese gasto.", ".",
                        "3")
        self.assertMata("«registro de gasto sin escribir» y «rastro local sin escribir» (sección «Gasto»)",
                        "«registro de gasto sin escribir» (sección «Gasto»)", "3")

    def test_criterio_4_motivos_completos(self):
        self.assertMata("«sin topes» o, si la estimación pasa de `costo_max_usd` antes de la primera generación, "
                        "«estimación sobre el tope del encargo» (capa 1)", "«sin topes» (capa 1)", "4")
        # ORD-POS-215: «sin envoltorio» sustituye a «llave sin entrada estándar».
        self.assertMata("«tope diario del envoltorio» si sale con 5 o, si es de costo variable y no trae `modo: manual` "
                        "en una corrida manual, «sin modo manual» (capa 3)", "«tope diario del envoltorio» si sale con 5 "
                        "(capa 3)", "4")
        self.assertMata("con el motivo «estimación sobre el tope del encargo», y no generas nada.",
                        "y no generas nada.", "4")
        self.assertMata("Si en una corrida manual no trae `modo: manual`, «no ejecutado», con el motivo «sin modo "
                        "manual».", "", "4")

    def test_criterio_5_referencia_directa(self):
        for nombre in ("paquete-aprobacion", "reporte-semanal"):
            with self.subTest(skill=nombre):
                textos = leer_referencias()
                textos[nombre] = mutar_literal(textos[nombre], ", del Director de Marketing (`director-marketing`)")
                self.assertIn(f"5: {nombre} no nombra `director-marketing` en su primera línea",
                              faltas_referencia(textos))
                # Nombrarla más abajo no basta: tiene que ser en la primera línea.
                textos[nombre] += "\nVer `director-marketing`.\n"
                self.assertTrue(faltas_referencia(textos))

    def test_criterio_6_figma_en_director_marketing(self):
        texto = leer(MARKETING)
        for viejo, nuevo in (("Figma\n  tiene un solo proyecto, «Marketing > Para revisar», que no es de la botillería.",
                              "Figma no es de la botillería."),
                             ("nunca en Figma, que\n  tiene un solo proyecto, «Marketing > Para revisar»;",
                              "nunca en Figma;")):
            with self.subTest(mutacion=viejo[:50]):
                self.assertIn("el proyecto único de Figma no está en Confidencialidad y en el paso 1",
                              faltas_marketing(mutar_literal(texto, viejo, nuevo)))

    def test_criterio_6_sinonimos_de_cerrar_en_la_fila_del_pm(self):
        texto = leer(CONVENCION)
        viejo = "tras el «sí» literal o el «sí PAQ» verificado |"
        for sinonimo in ("cierra la tarea", "la cierra", "da por terminada la tarea", "marca COMPLETADA la tarea",
                         "la marca como COMPLETADA", "Cerrar la tarea"):
            with self.subTest(sinonimo=sinonimo):
                mutado = mutar_literal(texto, viejo, f"tras el «sí» literal o el «sí PAQ» verificado; {sinonimo} |")
                self.assertIn("PM cierra la tarea", faltas_convencion(mutado))


if __name__ == "__main__":
    unittest.main()
