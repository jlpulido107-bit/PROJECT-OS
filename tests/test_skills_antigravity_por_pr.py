"""Skills de Antigravity por PR de agente (ORD-POS-182): los documentos dicen lo mismo, sin restos de la regla anterior.

Lo que rechaza scripts/notas-rutas.py, ruta por ruta y con el caso negativo del commit directo, está en
tests/test_notas_rutas.py; lo propio de cada documento, en su prueba.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTAS, OPERACION = "docs/notas.md", "docs/operacion.md"
SKILL_IDEAS = ".claude/skills/revisar-ideas/SKILL.md"
CONVENCION, SKILL_ENCARGOS = "docs/encargos-antigravity.md", "docs/antigravity/skill-encargos.md"
# El criterio 1 de la orden, pieza por pieza. Cada documento las dice todas, con su voz.
PIEZAS = ("puede abrir el PR", "nunca commit directo a main", "nunca fusiona", "nunca lee privado/",
          "solo el propietario fusiona")
ABRE_EL_PR = "Una sesión de agente puede abrir un PR en NOTAS que toque `<PRY>/referencia/antigravity/`"
NUNCA = ("nunca hace commit directo a `main` en esa carpeta", "nunca fusiona", "nunca lee `privado/`")
REGLA = {
    NOTAS: (ABRE_EL_PR, *NUNCA, "Solo el propietario fusiona"),
    OPERACION: ("el que toque `*/referencia/antigravity/`, las skills de Antigravity: una sesión de agente puede abrir "
                "ese PR", "commit directo a `main` en `*/referencia/antigravity/`", "fusionar un PR de NOTAS",
                "Leer `privado/` de NOTAS", "solo el propietario fusiona"),
    SKILL_IDEAS: ("Puedes abrir un PR que toque esa carpeta", "Nunca escribes ahí por commit directo a `main`",
                  "nunca fusionas", "nunca lees `privado/`", "solo el propietario fusiona"),
    CONVENCION: (ABRE_EL_PR, *NUNCA, "Solo el propietario fusiona"),
    SKILL_ENCARGOS: ("Una sesión de agente puede abrir ese PR",
                     "nunca hace commit directo a `main` en la carpeta de las skills", "nunca fusiona",
                     "nunca lee `privado/`", "que fusiona el propietario"),
}
# Ese PR sigue pidiendo lo que cualquier PR en NOTAS: que el propietario lo pida.
CON_EL_SI = {NOTAS: "con el «sí» del propietario", OPERACION: "**solo cuando el propietario lo pide**",
             SKILL_IDEAS: "con el «sí» del propietario", CONVENCION: "con el «sí» del propietario",
             SKILL_ENCARGOS: "cuando el propietario lo pide"}
# Lo que decían ORD-POS-179 y 180: el PR solo podía ser del propietario y el archivo de la cola era una propuesta.
REGLA_ANTERIOR = ("por un PR del propietario", "por PR del propietario", "En un PR del propietario", "con un PR suyo",
                  "ni un PR de agente", "ni en un PR tuyo", "el PR es suyo", "Ningún agente escribe ahí",
                  "Ningún agente lo copia", "es una propuesta")


def leer(ruta):
    return (ROOT / ruta).read_text(encoding="utf-8")


def plano(texto):
    return " ".join(texto.split())


def fila_de_ideas():
    """La fila de POS · Ideas de docs/operacion.md: (qué corre ahí, qué nunca corre ahí)."""
    fila = next(linea for linea in leer(OPERACION).splitlines() if linea.startswith("| POS · Ideas |"))
    return tuple(plano(celda) for celda in fila.split("|")[2:4])


def pasajes():
    """El pasaje de cada documento que da la regla, en una sola línea."""
    return {
        NOTAS: plano(leer(NOTAS).split("\n## Skills de Antigravity\n", 1)[1].split("\n### ", 1)[0]),
        OPERACION: " | ".join(fila_de_ideas()),
        SKILL_IDEAS: plano(leer(SKILL_IDEAS).split("- **Skills de Antigravity**", 1)[1].split("\n- ", 1)[0]),
        CONVENCION: plano(leer(CONVENCION).split("\n## La skill `encargos` de Antigravity\n", 1)[1]),
        SKILL_ENCARGOS: plano(leer(SKILL_ENCARGOS).split("\n## ", 1)[0]),
    }


class TestSkillsAntigravityPorPr(unittest.TestCase):
    def test_los_documentos_dicen_la_misma_regla(self):
        textos = pasajes()
        self.assertEqual(sorted(textos), sorted(REGLA))
        for ruta, frases in REGLA.items():
            # strict: si a un documento le falta una pieza en la tabla, la prueba no pasa en silencio.
            for pieza, frase in zip(PIEZAS, frases, strict=True):
                with self.subTest(documento=ruta, pieza=pieza):
                    self.assertIn(frase, textos[ruta])

    def test_en_operacion_cada_pieza_va_en_su_columna(self):
        # Abrir el PR es lo que corre en POS · Ideas; el commit directo, fusionar y privado/, lo que nunca corre ahí.
        corre, nunca = fila_de_ideas()
        abre, *prohibido = REGLA[OPERACION][:4]
        self.assertIn(abre, corre)
        for frase in prohibido:
            with self.subTest(frase=frase):
                self.assertIn(frase, nunca)
                self.assertNotIn(frase, corre)
        self.assertIn("fusionar un PR de NOTAS: solo el propietario fusiona", nunca)

    def test_ninguno_conserva_la_regla_anterior(self):
        # Los documentos enteros y el script; de operacion.md, solo la fila de POS · Ideas: el resto de esa guía habla
        # de otros PR (workflows), que sí son solo del propietario.
        textos = {ruta: plano(leer(ruta)) for ruta in (NOTAS, SKILL_IDEAS, CONVENCION, SKILL_ENCARGOS,
                                                      "scripts/notas-rutas.py")}
        textos[OPERACION] = pasajes()[OPERACION]
        for ruta, texto in textos.items():
            for frase in REGLA_ANTERIOR:
                with self.subTest(documento=ruta, frase=frase):
                    self.assertNotIn(frase, texto)

    def test_ese_pr_pide_lo_mismo_que_cualquier_pr_en_notas(self):
        # La orden no afloja el «sí»: ese PR se abre cuando el propietario lo pide.
        textos = pasajes()
        self.assertEqual(sorted(CON_EL_SI), sorted(REGLA))
        for ruta, frase in CON_EL_SI.items():
            with self.subTest(documento=ruta):
                self.assertIn(frase, textos[ruta])

    def test_la_regla_no_alcanza_a_taller(self):
        # AGENTS.md no cambia: en «taller», ni Antigravity ni Claude Code local escriben en NOTAS.
        agentes = plano(leer("AGENTS.md"))
        self.assertIn("Antigravity y Claude Code local corren solo en el usuario macOS «taller»", agentes)
        self.assertIn("no escriben en hojas, NOTAS ni repositorios", agentes)
        textos = pasajes()
        self.assertIn("En «taller» nadie abre ese PR, ni Antigravity ni Claude Code local", textos[NOTAS])
        self.assertIn("Antigravity no lo abre ni lo copia: sigue sin escribir en NOTAS", textos[CONVENCION])
        self.assertIn("Tú no lo abres ni cambias este texto", textos[SKILL_ENCARGOS])
        self.assertIn("Antigravity sigue sin escribir en hojas, NOTAS ni repositorios", plano(leer(CONVENCION)))


if __name__ == "__main__":
    unittest.main()
