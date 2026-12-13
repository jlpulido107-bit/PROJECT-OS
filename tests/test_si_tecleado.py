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
        # La frase se ancla hasta su cierre («;» o «.»): nada puede colarse entre «venga» y el final.
        self.assertRegex(texto, r"`text_not_typed` verdadero \(una sugerencia, un botón o el dictado\),? no vale nunca, "
                                r"venga del aparato que venga[;.]")
        # (1) Solo vale tecleado, desde la computadora o el teléfono, con todo lo demás igual (y nada más).
        self.assertIn("**tecleado**", texto)
        self.assertRegex(texto, r"tecleado vale desde la app de Claude en la computadora \(`desktop_app`\) o en el "
                                r"teléfono \(iOS o Android\), con todo lo demás (de este paso )?igual\.")
        # Con qué dato del evento se reconocen el aparato y el tecleado.
        self.assertIn("El aparato se reconoce por `client_platform` del evento (`desktop_app`, `ios` o `android`).", texto)
        self.assertIn("El tecleado se reconoce porque el evento no trae `text_not_typed` verdadero, y un mensaje que lo "
                      "trae no vale nunca.", texto)
        # Desde otra superficie o sin aparato identificado no vale.
        self.assertIn("Desde otra superficie (la web, otra sesión o un trigger) o sin aparato identificado, no vale.",
                      texto)

    def test_paso2_de_pasos_limita_el_si_a_tecleado(self):
        self.comprobar_regla(self.paso2)
        self.assertIn("Anota junto a la cita desde qué aparato llegó", self.paso2)

    def test_altas_con_si_paq_limitan_el_si_a_tecleado(self):
        self.comprobar_regla(self.paq1)
        self.assertIn("mensaje no tecleado, «sí» desde otra superficie o sin aparato identificado), **no hay alta**",
                      self.paq1)

    def test_paso3_anota_el_aparato_junto_al_uuid(self):
        self.assertIn("`uuid` del evento verificado y, junto a él, el aparato desde el que llegó el «sí» "
                      "(`desktop_app` o el teléfono; DEC-POS-055)", self.paq3)

    def test_lo_reservado_al_propietario_no_cambia(self):
        self.assertIn("Para cerrar, cancelar, `ALTO`, fusionar, desplegar y banderas no cambia nada: siguen siendo "
                      "solo del propietario.", self.paso2)

    def frases(self):
        return re.split(r"(?<=[.;])\s", plano(self.texto))

    # Salvedades que se buscan como palabra entera (ORD-POS-204, H1 del PRIMERO de la 203).
    SALVEDADES_PALABRA = re.compile(r"\b(?:pero|aunque|solo si)\b")

    def assert_sin_salvedad_de_palabra(self, frase):
        self.assertIsNone(self.SALVEDADES_PALABRA.search(frase.lower()), frase)

    def test_el_reenvio_del_pm_se_lee_del_evento_original(self):
        # ORD-POS-204 (H2 del PRIMERO de la 203): con el «sí» reenviado, el aparato y `text_not_typed` salen del evento
        # original del propietario.
        self.assertIn("el aparato y `text_not_typed` se leen del evento original del propietario, en el chat donde lo "
                      "tecleó, nunca del reenvío: el reenvío del PM no vale nunca como evento del «sí».", self.paso2)

    def test_las_salvedades_de_palabra_se_detectan(self):
        for frase in ("no vale nunca, pero en el teléfono se acepta", "aunque sea dictado", "vale solo si es de día"):
            with self.subTest(frase=frase):
                self.assertIsNotNone(self.SALVEDADES_PALABRA.search(frase))
        self.assertIsNone(self.SALVEDADES_PALABRA.search("operación de perol, soliste"))

    def test_ninguna_frase_da_por_valido_el_no_tecleado(self):
        # Toda frase que nombre `text_not_typed` o el dictado debe negarle validez, sin salvedades.
        for frase in self.frases():
            if "text_not_typed" in frase or "dictado" in frase:
                self.assertIn("no vale nunca", frase, frase)
                for salvedad in ("salvo", "excepto", "menos", "sí vale", "también vale", "opcional"):
                    self.assertNotIn(salvedad, frase.lower(), frase)
                self.assert_sin_salvedad_de_palabra(frase)

    def test_la_regla_del_aparato_no_tiene_salvedades(self):
        for frase in self.frases():
            if "tecleado vale desde" in frase or "con todo lo demás" in frase:
                for salvedad in ("salvo", "excepto", "a menos", "opcional", "también vale"):
                    self.assertNotIn(salvedad, frase.lower(), frase)
                self.assert_sin_salvedad_de_palabra(frase)

    def test_ninguna_frase_da_por_valida_otra_superficie(self):
        # Toda frase que nombre la web, un trigger u otra superficie debe negarle validez.
        for frase in self.frases():
            if any(s in frase for s in ("la web", "trigger", "otra superficie", "sin aparato")):
                self.assertTrue("no vale" in frase or "no hay alta" in frase, frase)
                for salvedad in ("salvo", "excepto", "a menos", "también vale"):
                    self.assertNotIn(salvedad, frase.lower(), frase)
                self.assert_sin_salvedad_de_palabra(frase)


if __name__ == "__main__":
    unittest.main()
