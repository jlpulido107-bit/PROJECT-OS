"""ORD-POS-213 (DEC-POS-057, puntos (4) y (5)): la skill de encargos tras la segunda corrida manual del 2026-12-15.

1. Un diseño ajeno se lee con `read-design` sin `open_transaction` ni `transaction_id`, o listando carpetas o buscando
   diseños; en él no usa `edit-design`, no abre una edición, no comenta ni lo mueve; si para leer hace falta una
   edición, primero hace la copia de su encargo y lee la copia.
2. Los insumos son solo la base, el Brand Kit y lo que el encargo nombra; lo que no nombra no se abre, ni para leerlo.
3. El reporte da, por encargo, los diseños ajenos que leyó con su herramienta, y solo afirma que no abrió un diseño en
   edición si no usó con él una herramienta que abre una edición.
4. Un cambio pedido que no se pudo hacer es «entrega parcial», con qué faltó y por qué; nunca «entregado». La tabla
   del reporte acepta ese resultado.
5. La convención, en la fila de Antigravity, columna «No hace»: abrir en edición, comentar o mover un diseño ajeno.
6. El encabezado de la skill nombra esta orden.

Cada regla tiene su mutación: si el texto deja de decirla, la suite falla.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_encargos_antigravity import CONVENCION, SKILL_ENCARGOS, mutar, plano, seccion  # noqa: E402
from test_ord_pos_212 import incumplidas_212, parrafo_canva  # noqa: E402


def no_hace_antigravity(convencion):
    """La celda «No hace» de la fila de Antigravity en la tabla «Quién hace qué» de la convención."""
    if "\n## Quién hace qué\n" not in convencion:
        return ""
    for linea in seccion(convencion, "Quién hace qué").splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) == 3 and celdas[0] == "Antigravity":
            return plano(celdas[2])
    return ""


def incumplidas_213(skill, convencion):
    """Las reglas de ORD-POS-213 que los textos no cumplen, como «criterio: motivo». Vacía si todo está."""
    fallas = []

    def exige(criterio, frase, donde):
        if plano(frase) not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    canva = parrafo_canva(skill)
    entregar = plano(seccion(skill, "Ejecutar y entregar")) if "\n## Ejecutar y entregar\n" in skill else ""
    reporte = plano(seccion(skill, "Reporte al propietario")) if "\n## Reporte al propietario\n" in skill else ""

    # 1. Cómo se lee un diseño ajeno y qué no se hace con él.
    exige("1", "Un diseño ajeno se lee solo así: con `read-design` sin `open_transaction` ni `transaction_id`, o "
               "listando carpetas o buscando diseños.", canva)
    exige("1", "En un diseño ajeno no usas `edit-design`, no abres una edición, no comentas y no lo mueves.", canva)
    exige("1", "Si para leer algo hace falta abrir una edición, primero haces la copia de tu encargo y lees la copia",
          canva)
    # 2. Insumos del encargo.
    exige("2", "Los insumos de un encargo son solo la base, el Brand Kit y lo que el encargo nombra.", canva)
    exige("2", "Un diseño que el encargo no nombra no se abre, ni siquiera para leerlo.", canva)
    # 3. Reporte de diseños ajenos leídos y afirmación de «no lo abrí en edición».
    exige("3", "Para cada encargo de Canva, da también la lista de diseños ajenos que leyó, cada uno con la herramienta "
               "que usó", reporte)
    exige("3", "Solo afirmas que no abriste un diseño en edición si no usaste con él ninguna herramienta que abre una "
               "edición: `edit-design`, ni `read-design` con `open_transaction` o `transaction_id`.", reporte)
    # 4. Entrega parcial.
    exige("4", "Si un cambio que pide el encargo no se pudo hacer con las herramientas permitidas, el resultado es "
               "«entrega parcial» y dice qué faltó y por qué. Nunca es «entregado».", canva)
    exige("4", "Si un cambio que pide el encargo no se pudo hacer con las herramientas permitidas, la entrega es "
               "parcial: dice qué faltó y por qué, y en el reporte va como «entrega parcial», nunca como «entregado».",
          entregar)
    exige("4", "«entrega parcial», con el lugar y el nombre de la entrega, qué faltó y por qué;", reporte)
    exige("4", "Un encargo con un cambio pedido que no se pudo hacer es «entrega parcial», nunca «entregado».", reporte)
    # 5. La convención.
    exige("5", "abrir en edición, comentar o mover un diseño ajeno", no_hace_antigravity(convencion))
    # 6. El encabezado nombra esta orden.
    if "ORD-POS-213" not in skill.split("\n## ", 1)[0]:
        fallas.append("6: el encabezado de la skill no nombra ORD-POS-213")
    return fallas


class TestOrdPos213(unittest.TestCase):
    """Los criterios 1 a 5 de la orden (y el encabezado) se cumplen y cada mutación hace fallar su regla."""

    # (documento, frase, mutación, criterio que debe fallar)
    MUTACIONES = [
        ("skill", "con `read-design` sin `open_transaction` ni `transaction_id`,", "con `read-design`,", "1"),
        ("skill", "o listando carpetas o buscando diseños.", "o con `edit-design`.", "1"),
        ("skill", "En un diseño ajeno no usas `edit-design`, no abres una edición, no comentas y no lo mueves.",
         "En un diseño ajeno puedes comentar.", "1"),
        ("skill", "primero haces la copia de tu encargo y lees la copia", "la abres", "1"),
        ("skill", "Los insumos de un encargo son solo la base, el Brand Kit y lo que el encargo nombra.",
         "Los insumos de un encargo son lo que encuentres.", "2"),
        ("skill", "Un diseño que el encargo no nombra no se abre, ni siquiera para leerlo.",
         "Un diseño que el encargo no nombra se puede leer.", "2"),
        ("skill", "Para cada encargo de Canva, da también la lista de diseños ajenos que leyó, cada uno con la herramienta "
                  "que usó;", "", "3"),
        ("skill", "Solo afirmas que no abriste un diseño en edición si no usaste con él ninguna herramienta que abre una "
                  "edición:", "Afirmas que no abriste un diseño en edición:", "3"),
        ("skill", "`edit-design`, ni `read-design` con `open_transaction` o `transaction_id`. Cierra",
         "`edit-design`. Cierra", "3"),
        ("skill", "el resultado es «entrega parcial» y dice qué faltó y por qué. Nunca es «entregado».",
         "el resultado es «entregado».", "4"),
        ("skill", "la entrega es parcial: dice qué faltó y por qué, y en el reporte va como «entrega parcial», nunca como "
                  "«entregado».", "la entrega va como «entregado».", "4"),
        ("skill", "«entrega parcial», con el lugar y el nombre de la entrega, qué faltó y por qué;", "", "4"),
        ("skill", "Un encargo con un cambio pedido que no se pudo hacer es «entrega parcial», nunca «entregado».",
         "Un encargo con un cambio pedido que no se pudo hacer es «entregado».", "4"),
        ("convencion", " abrir en edición, comentar o mover un diseño ajeno;", "", "5"),
        ("skill", "ORD-POS-212, ORD-POS-213, ORD-POS-215", "ORD-POS-212, ORD-POS-215", "6"),
    ]

    def setUp(self):
        self.textos = {"skill": SKILL_ENCARGOS.read_text(encoding="utf-8"),
                       "convencion": CONVENCION.read_text(encoding="utf-8")}

    def test_criterios_se_cumplen(self):
        self.assertEqual(incumplidas_213(**self.textos), [])

    def test_las_reglas_de_212_siguen(self):
        self.assertEqual(incumplidas_212(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, criterio in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50], nueva=nueva[:30]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_213(**mutados)
                self.assertTrue(any(f.startswith(f"{criterio}:") for f in fallas), fallas)

    def test_cada_criterio_tiene_su_mutacion(self):
        self.assertEqual(sorted({m[3] for m in self.MUTACIONES}), ["1", "2", "3", "4", "5", "6"])

    def test_la_fila_de_antigravity_se_encuentra(self):
        self.assertIn("sobrescribir entregas", no_hace_antigravity(self.textos["convencion"]))


if __name__ == "__main__":
    unittest.main()
