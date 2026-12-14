"""Coherencia tras la ronda 3 de simulaciones (ORD-POS-206).

Cada regla es una función que devuelve sus faltas. Cada prueba comprueba los archivos reales sin faltas y que cada
mutación de la orden (contexto y criterios 1 a 4) sí deja una falta: así la suite las mata sin tocar los archivos.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".claude" / "skills"
MARKETING = SKILLS / "director-marketing" / "SKILL.md"
PM = SKILLS / "pm-escribir-api" / "SKILL.md"
IDEAS = SKILLS / "revisar-ideas" / "SKILL.md"
OPERACION = ROOT / "docs" / "operacion.md"
CONVENCION = ROOT / "docs" / "encargos-antigravity.md"
GUIA = ROOT / "docs" / "mac" / "estudio-propietario.md"

BOT_SOLO = "la botillería va solo en Canva o Drive «Botillería …», nunca en Figma"
FIGMA_UNO = "un solo proyecto, «Marketing > Para revisar»"
DEC_049 = "Antigravity lee el Drive del propietario salvo los libros del hospital; solo escribe entregas nuevas"


def leer(ruta):
    return ruta.read_text(encoding="utf-8")


def plano(texto):
    return " ".join(texto.split())


def faltan(texto, frases):
    t = plano(texto)
    return [f"falta: {f}" for f in frases if plano(f) not in t]


def sobran(texto, frases):
    t = plano(texto)
    return [f"sobra: {f}" for f in frases if plano(f) in t]


def mutar(texto, viejo, nuevo=""):
    """Mutación de una sola aparición; falla si el texto ya no tiene lo que muta (la prueba quedaría vacía)."""
    assert viejo in texto, f"la mutación no encuentra: {viejo}"
    return texto.replace(viejo, nuevo, 1)


# Criterio 1 y 2 sobre operacion.md, que mira la fila «Mac, taller» y el resumen de DEC-POS-034 y 040.
def fila(texto, inicio):
    return next(linea for linea in texto.splitlines() if linea.startswith(inicio))


def viñeta(texto, inicio):
    return texto.split(inicio, 1)[1].split("\n- ", 1)[0]


def faltas_operacion(texto):
    faltas = faltan(texto, [BOT_SOLO.replace("la botillería va", "la botillería, que va"),
                            "Figma tiene " + FIGMA_UNO])
    faltas += sobran(texto, ["esta en Canva, Figma o Drive", "la botillería, esta en Canva"])
    for nombre, trozo in (("fila Mac, taller", fila(texto, "| Mac, taller |")),
                          ("DEC-POS-034 y 040", viñeta(texto, "- La Mac, **DEC-POS-034**"))):
        faltas += [f"{nombre}: {f}" for f in faltan(trozo, [DEC_049]) + sobran(trozo, ["cuenta de Google del propietario"])]
    return faltas


def faltas_marketing(texto):
    faltas = faltan(texto, [
        BOT_SOLO, FIGMA_UNO,
        # Mutaciones del contexto.
        "criticas el 100 % de las entregas", "Tu crítica no aprueba nada ni cierra la tarea",
        "**Nunca a los generadores:**", "el tope mensual no lo pones tú",
    ])
    faltas += sobran(texto, ["sus piezas se pueden trabajar en Canva, en Figma", "las que elijas"])
    # Las dos menciones de la botillería (Confidencialidad y el paso 1 del Estudio) la dejan fuera de Figma.
    if plano(texto).count(BOT_SOLO) < 2:
        faltas.append("la botillería fuera de Figma no está en Confidencialidad y en el paso 1")
    # ORD-POS-209: las dos menciones del proyecto único de Figma (Confidencialidad y el paso 1 del Estudio).
    if plano(texto).count(FIGMA_UNO) < 2:
        faltas.append("el proyecto único de Figma no está en Confidencialidad y en el paso 1")
    return faltas


def bloque_encargos(texto):
    return texto.split("## Encargos de Antigravity", 1)[1].split("\n## ", 1)[0]


def faltas_pm(texto):
    enc = bloque_encargos(texto)
    faltas = faltan(enc, [
        # Criterio 3.
        "Nunca editas el título, la descripción ni el criterio de un encargo de Antigravity",
        "el propietario lo cancela y solo entonces se da de alta uno nuevo con «sí PAQ»",
        # Criterio 4.
        "un tema de SIG no se da de alta en ningún proyecto",
    ])
    # Criterio 1, en los dos sitios que nombran los destinos: la línea 2 y lo que comprueba pm-alta.sh.
    linea2 = viñeta(enc, "- `instrucciones`: la línea 1")
    faltas += [f"línea 2: {f}" for f in faltan(linea2, [BOT_SOLO, "Figma tiene " + FIGMA_UNO])]
    costo = viñeta(enc, "- Costo variable:")
    faltas += [f"costo variable: {f}" for f in faltan(costo, ["`figma-weave-workflows`"])]
    script = viñeta(enc, "- `scripts/pm-alta.sh` comprueba la forma")
    faltas += [f"pm-alta.sh: {f}" for f in faltan(script, ["Un destino de Figma para `BOT` no lo des de alta",
                                                             BOT_SOLO, FIGMA_UNO])]
    paso4 = texto.split("4. **Tarea: a mano.**", 1)[1].split("\n5. ", 1)[0]
    faltas += [f"paso 4: {f}" for f in faltan(paso4, ["no editas `titulo`, `descripcion` ni `criterioTerminado`"])]
    return faltas


# Convención: mutaciones del contexto.
def celdas(linea):
    return [c.strip() for c in linea.strip().strip("|").split("|")]


# ORD-POS-209: «cerrar» y sus sinónimos («cierra», «da por terminada», «marca COMPLETADA»).
CIERRA = re.compile(r"\bcierr|\bcerrar|\bd(?:a|ar|e) por terminad|\bmarca(?:r)?\b[^|]*\bCOMPLETAD|\bCOMPLETAD", re.I)


def faltas_convencion(texto):
    faltas = []
    modo = fila(texto, "| `instrucciones`, `modo: manual` |")
    faltas += faltan(modo, ["Obligatoria en los encargos de costo variable"]) + sobran(modo, ["Opcional"])
    tabla = texto.split("## Quién hace qué", 1)[1].split("\n\n", 2)[1]
    filas = [celdas(l) for l in tabla.splitlines()[2:] if l.startswith("|")]
    for quien, hace, _no_hace in filas:
        cierra = CIERRA.search(hace)
        if quien == "Propietario":
            if not cierra:
                faltas.append("el propietario ya no cierra la tarea")
        elif cierra:
            faltas.append(f"{quien} cierra la tarea")
    if [f[0] for f in filas].count("PM") != 1:
        faltas.append("la tabla no tiene una sola fila del PM")
    return faltas


def faltas_ideas(texto):
    return faltan(texto, ["[convención](../../../docs/encargos-antigravity.md#la-convención)"])


SECRETO = re.compile(r"AIza[0-9A-Za-z_-]{10,}|find-generic-password[^\n`]*-w|\bsk-[A-Za-z0-9]{10,}")


def faltas_guia(texto):
    faltas = faltan(texto, ["`antigravity-estudio-gemini`", "«Estudio > Gasto»", "«Estudio > Reportes»",
                            "## 1. La entrada del llavero", "## 2. Las dos carpetas", "## 3. La cuota de GCP",
                            "## 4. La automation", "«corrida diaria de encargos»", "nace en pausa"])
    if SECRETO.search(texto):
        faltas.append("la guía trae un secreto o un comando que lo imprime")
    return faltas


class TestArchivosReales(unittest.TestCase):
    def test_sin_faltas(self):
        for nombre, regla, ruta in (("operación", faltas_operacion, OPERACION), ("marketing", faltas_marketing, MARKETING),
                                    ("pm-escribir-api", faltas_pm, PM), ("convención", faltas_convencion, CONVENCION),
                                    ("revisar-ideas", faltas_ideas, IDEAS), ("guía", faltas_guia, GUIA)):
            with self.subTest(archivo=nombre):
                self.assertEqual(regla(leer(ruta)), [])

    def test_la_guia_esta_en_docs_mac_y_la_enlaza_operacion(self):
        self.assertTrue(GUIA.is_file())
        self.assertIn("(mac/estudio-propietario.md)", leer(OPERACION))


class TestMutaciones(unittest.TestCase):
    def assertMata(self, regla, ruta, viejo, nuevo=""):
        with self.subTest(mutacion=viejo[:70]):
            self.assertNotEqual(regla(mutar(leer(ruta), viejo, nuevo)), [], f"sobrevive: {viejo}")

    def test_contexto_director_marketing(self):
        self.assertMata(faltas_marketing, MARKETING, "criticas el 100 % de las entregas", "criticas las que elijas")
        self.assertMata(faltas_marketing, MARKETING, "Tu crítica no aprueba nada ni cierra la tarea: ")
        self.assertMata(faltas_marketing, MARKETING, "**Nunca a los generadores:**")
        self.assertMata(faltas_marketing, MARKETING, "; el tope mensual no lo pones tú")

    def test_contexto_convencion(self):
        self.assertMata(faltas_convencion, CONVENCION, "Obligatoria en los encargos de costo variable",
                        "Opcional en los encargos de costo variable")
        self.assertMata(faltas_convencion, CONVENCION, "| Tiempos |", "| PM | Cierra la tarea al recibir la entrega | — |\n| Tiempos |")
        self.assertMata(faltas_convencion, CONVENCION, "| Tiempos |", "| Antigravity | Cierra la tarea | — |\n| Tiempos |")
        self.assertMata(faltas_convencion, CONVENCION, "revisa la entrega y cierra la tarea", "revisa la entrega")

    def test_criterio_1_botilleria_fuera_de_figma(self):
        self.assertMata(faltas_operacion, OPERACION, "nunca en Figma, siempre en su carpeta propia",
                        "o en Figma, siempre en su carpeta propia")
        self.assertMata(faltas_operacion, OPERACION, "Figma tiene un solo proyecto")
        self.assertMata(faltas_marketing, MARKETING, "«Botillería …», nunca en Figma, siempre en su carpeta propia",
                        "«Botillería …», o en Figma, siempre en su carpeta propia")
        self.assertMata(faltas_marketing, MARKETING, "«Botillería …», nunca en Figma, que", "«Botillería …», o en Figma, que")
        self.assertMata(faltas_pm, PM, "«Botillería …»,\n  nunca en Figma;", "«Botillería …»;")
        self.assertMata(faltas_pm, PM, "Figma tiene un solo proyecto, «Marketing > Para revisar»; ", "")
        self.assertMata(faltas_pm, PM, "Un destino de Figma para `BOT` no lo des de alta")

    def test_criterio_2_cuenta_de_drive(self):
        self.assertMata(faltas_operacion, OPERACION, "con clones de solo lectura. Antigravity lee el Drive del propietario",
                        "con clones de solo lectura. Antigravity no lee el Drive del propietario")
        self.assertMata(faltas_operacion, OPERACION, "`clasp` y `gcloud`; el Gmail",
                        "`clasp`, `gcloud` y la cuenta de Google del propietario; el Gmail")
        self.assertMata(faltas_operacion, OPERACION, "Con **DEC-POS-049** (APROBADA), Antigravity lee el Drive",
                        "Sin la cuenta de Google del propietario: Antigravity no lee el Drive")

    def test_criterio_3_el_pm_no_edita_encargos(self):
        self.assertMata(faltas_pm, PM, "- Nunca editas el título, la descripción ni el criterio de un encargo de Antigravity")
        self.assertMata(faltas_pm, PM, "el\n  propietario lo cancela y solo entonces", "el PM lo edita y")
        self.assertMata(faltas_pm, PM, "no editas `titulo`, `descripcion`\n   ni `criterioTerminado`", "editas lo que haga falta")

    def test_criterio_4_costo_variable_y_sig(self):
        self.assertMata(faltas_pm, PM, ", es\n  `figma-weave-workflows` (también de costo variable: gasta créditos)")
        self.assertMata(faltas_pm, PM, "un tema de SIG no se da de alta en ningún proyecto", "un tema de SIG va en POS")

    def test_criterio_5_enlace_y_guia(self):
        self.assertMata(faltas_ideas, IDEAS, "(../../../docs/encargos-antigravity.md#la-convención)", "")
        self.assertMata(faltas_guia, GUIA, "## 3. La cuota de GCP", "## 3. Otros")
        self.assertMata(faltas_guia, GUIA, "security find-generic-password -s antigravity-estudio-gemini\n",
                        "security find-generic-password -s antigravity-estudio-gemini -w\n")


if __name__ == "__main__":
    unittest.main()
