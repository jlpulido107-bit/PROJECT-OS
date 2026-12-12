"""El «sí» del propietario vale solo tecleado, desde la computadora o el teléfono (DEC-POS-055, ORD-POS-203)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "pm-escribir-api" / "SKILL.md"


def plano(texto):
    return " ".join(texto.split())


def seccion(texto, desde, hasta):
    return texto.split(desde, 1)[1].split(hasta, 1)[0]


class TestSiTecleado(unittest.TestCase):
    def setUp(self):
        self.texto = SKILL.read_text(encoding="utf-8")
        pasos = seccion(self.texto, "## Pasos", "## Encargos de Antigravity")
        self.paso2 = plano(seccion(pasos, "2. **Proponer y esperar.**", "3. **POST.**"))
        paq = self.texto.split("## Altas con sí PAQ (DEC-POS-013)", 1)[1]
        self.paq1 = plano(seccion(paq, "1. **Verificar en la fuente**", "2. **ID ya usado.**"))
        self.paq3 = plano(seccion(paq, "3. **Citar al escritor.**", "4. **Avisar.**"))

    def comprobar_regla(self, texto):
        self.assertIn("DEC-POS-055", texto)
        # (2) El no tecleado no vale nunca, venga del aparato que venga.
        self.assertRegex(texto, r"`text_not_typed` verdadero \(una sugerencia, un botón o el dictado\),? no vale nunca")
        self.assertIn("venga del aparato que venga", texto)
        # (1) Solo vale tecleado, desde la computadora o el teléfono, con todo lo demás igual.
        self.assertIn("**tecleado**", texto)
        self.assertRegex(texto, r"tecleado vale desde la app de Claude en la computadora \(`desktop_app`\) o en el "
                                r"teléfono \(iOS o Android\), con todo lo demás")

    def test_paso2_de_pasos_limita_el_si_a_tecleado(self):
        self.comprobar_regla(self.paso2)
        self.assertIn("Anota junto a la cita desde qué aparato llegó", self.paso2)

    def test_altas_con_si_paq_limitan_el_si_a_tecleado(self):
        self.comprobar_regla(self.paq1)
        self.assertIn("mensaje no tecleado), **no hay alta**", self.paq1)

    def test_paso3_anota_el_aparato_junto_al_uuid(self):
        self.assertIn("`uuid` del evento verificado y, junto a él, el aparato desde el que llegó el «sí» "
                      "(`desktop_app` o el teléfono; DEC-POS-055)", self.paq3)

    def test_lo_reservado_al_propietario_no_cambia(self):
        self.assertIn("Para cerrar, cancelar, `ALTO`, fusionar, desplegar y banderas no cambia nada: siguen siendo "
                      "solo del propietario.", self.paso2)

    def test_ninguna_frase_da_por_valido_el_no_tecleado(self):
        # Toda frase que nombre `text_not_typed` o el dictado debe negarle validez.
        for frase in re.split(r"(?<=[.;])\s", plano(self.texto)):
            if "text_not_typed" in frase or "dictado" in frase:
                self.assertIn("no vale nunca", frase, frase)


if __name__ == "__main__":
    unittest.main()
