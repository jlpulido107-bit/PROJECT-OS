"""ORD-POS-208 (DEC-POS-037 y 054): las cinco skills del tramo por pieza del Director de Marketing.

Cada skill lleva el frontmatter `name` y `description`, remite a `director-marketing` (directo o por
`produccion-pieza`, que sí lo nombra) y dice sus reglas. Cada regla tiene su mutación: si el texto deja de decirla, la
suite falla. Ninguna lleva nombres de personas, correos ni teléfonos: el repositorio es público.
"""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / ".claude" / "skills"
NOMBRES = ("produccion-pieza", "hoja-de-rodaje", "paquete-aprobacion", "post-produccion", "reporte-semanal")

# Las frases que cada skill debe decir, tal como están en el anexo de PAQ-2026-12-14-03 (espacios normalizados).
REGLAS = {
    "produccion-pieza": {
        "nunca publica, programa, escribe a nadie ni gasta":
            "Publicar, programar, escribirle a nadie (aprobadores, editora, presentador) ni gastar.",
        "la carpeta de un cliente externo nunca va en Figma":
            "Si el proyecto es un cliente externo, su carpeta empieza con el nombre de su carpeta propia y nunca va "
            "en Figma.",
    },
    "hoja-de-rodaje": {
        "nada de consumo en cuadro":
            "Sin consumo en cuadro: nadie bebe ni se lleva la copa a la boca, tampoco en cámara lenta",
        "nadie que sea o parezca menor": "sin personas que sean o parezcan menores en cuadro",
    },
    "paquete-aprobacion": {
        "nunca envía el paquete": "Tú nunca envías el paquete: lo dejas como borrador y el propietario lo manda.",
    },
    "post-produccion": {
        "sin botellas hechas con IA": "Sin botellas hechas con IA.",
        "solo música con licencia": "Música: solo de la biblioteca de la plataforma o con licencia",
    },
    "reporte-semanal": {
        "nunca inventa una métrica": "Nunca inventes una métrica: si no hay número, la celda queda vacía",
    },
}

# Pares de palabras con mayúscula que no son personas (instituciones y títulos de rol).
NO_SON_PERSONAS = {"Director de Marketing", "Ley General de Salud"}
CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TELEFONO = re.compile(r"(?:\+?\d[\s().-]?){8,}")
PERSONA = re.compile(r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:[ \t]+(?:de[ \t]+|del[ \t]+)?[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)+")


def plano(texto):
    return " ".join(texto.split())


def leer():
    return {n: (SKILLS / n / "SKILL.md").read_text(encoding="utf-8") for n in NOMBRES}


def frontmatter(texto):
    m = re.match(r"---\n(.*?)\n---\n", texto, re.S)
    return dict(re.findall(r"^(name|description): (.+)$", m.group(1), re.M)) if m else {}


def remite(textos, nombre):
    """True si la skill nombra `director-marketing`, o nombra `produccion-pieza` y esta lo nombra."""
    if "`director-marketing`" in textos[nombre]:
        return True
    return nombre != "produccion-pieza" and "`produccion-pieza`" in textos[nombre] \
        and "`director-marketing`" in textos["produccion-pieza"]


def datos_personales(texto):
    hallados = CORREO.findall(texto) + [t.strip(" .()-") for t in TELEFONO.findall(texto)]
    return hallados + [p for p in PERSONA.findall(texto) if p not in NO_SON_PERSONAS]


def incumplidas(textos):
    """Las reglas de ORD-POS-208 que los textos no cumplen, como «skill: motivo». Vacía si todo está."""
    fallas = []
    for n in NOMBRES:
        fm = frontmatter(textos[n])
        if fm.get("name") != n or not fm.get("description", "").strip():
            fallas.append(f"{n}: frontmatter sin name o description")
        if not remite(textos, n):
            fallas.append(f"{n}: no remite a director-marketing")
        for regla, frase in REGLAS[n].items():
            if plano(frase) not in plano(textos[n]):
                fallas.append(f"{n}: {regla}")
        for dato in datos_personales(textos[n]):
            fallas.append(f"{n}: dato personal «{dato}»")
    return fallas


def mutar(textos, nombre, viejo, nuevo):
    copia = dict(textos)
    plana = plano(copia[nombre])
    assert plano(viejo) in plana, (nombre, viejo)
    copia[nombre] = plana.replace(plano(viejo), nuevo, 1)
    return copia


class TestSkillsProduccion(unittest.TestCase):
    def setUp(self):
        self.textos = leer()

    def test_las_cinco_cumplen(self):
        self.assertEqual(incumplidas(self.textos), [])

    def test_frontmatter(self):
        for n in NOMBRES:
            self.assertTrue(self.textos[n].startswith(f"---\nname: {n}\ndescription: "), n)

    def test_director_marketing_las_nombra_en_una_linea(self):
        director = (SKILLS / "director-marketing" / "SKILL.md").read_text(encoding="utf-8")
        lineas = [l for l in director.splitlines() if all(f"`{n}`" in l for n in NOMBRES)]
        self.assertEqual(len(lineas), 1)

    def test_operacion_las_cita_en_el_rol(self):
        operacion = (SKILLS.parents[1] / "docs" / "operacion.md").read_text(encoding="utf-8")
        fila = [l for l in operacion.splitlines() if l.startswith("| Director de Marketing |")]
        self.assertEqual(len(fila), 1)
        for n in NOMBRES:
            self.assertIn(f"(../.claude/skills/{n}/SKILL.md)", fila[0], n)

    def test_cada_regla_tiene_su_mutacion(self):
        for n, reglas in REGLAS.items():
            for regla, frase in reglas.items():
                with self.subTest(skill=n, regla=regla):
                    fallas = incumplidas(mutar(self.textos, n, frase, "Se puede si el cliente lo pide."))
                    self.assertIn(f"{n}: {regla}", fallas)

    def test_mutaciones_de_frontmatter_y_remision(self):
        sin_name = mutar(self.textos, "reporte-semanal", "name: reporte-semanal", "nombre: reporte-semanal")
        self.assertIn("reporte-semanal: frontmatter sin name o description", incumplidas(sin_name))
        sin_desc = dict(self.textos)
        sin_desc["hoja-de-rodaje"] = re.sub(r"^description: .+$", "descripcion: x", sin_desc["hoja-de-rodaje"],
                                            count=1, flags=re.M)
        self.assertIn("hoja-de-rodaje: frontmatter sin name o description", incumplidas(sin_desc))
        directo = dict(self.textos)
        directo["post-produccion"] = directo["post-produccion"].replace("`director-marketing`", "el director") \
            .replace("`produccion-pieza`", "la producción")
        self.assertIn("post-produccion: no remite a director-marketing", incumplidas(directo))
        # Si `produccion-pieza` deja de nombrar a `director-marketing`, cae ella; `paquete-aprobacion` y
        # `reporte-semanal` lo nombran directo desde ORD-POS-209 y no dependen de ella.
        raiz = dict(self.textos)
        raiz["produccion-pieza"] = raiz["produccion-pieza"].replace("`director-marketing`", "el director")
        fallas = incumplidas(raiz)
        self.assertIn("produccion-pieza: no remite a director-marketing", fallas)
        for n in ("paquete-aprobacion", "reporte-semanal"):
            self.assertNotIn(f"{n}: no remite a director-marketing", fallas)

    def test_mutaciones_de_datos_personales(self):
        for dato, esperado in (("Escribe a ana.lopez@ejemplo.com.", "ana.lopez@ejemplo.com"),
                               ("Llama al 999 123 4567.", "999 123 4567"),
                               ("Lo graba Juana Pérez.", "Juana Pérez")):
            with self.subTest(dato=dato):
                copia = dict(self.textos)
                copia["paquete-aprobacion"] += "\n" + dato + "\n"
                self.assertIn(f"paquete-aprobacion: dato personal «{esperado}»", incumplidas(copia))


if __name__ == "__main__":
    unittest.main()
