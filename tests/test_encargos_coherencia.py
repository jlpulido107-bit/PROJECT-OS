"""Las fuentes de los encargos de Antigravity dicen lo mismo (ORD-POS-199).

- Las cuatro fuentes nombran los mismos proyectos: `director-marketing`, `pm-escribir-api`, la convención y la skill.
- Cada ejemplo JSON de la convención pasa las reglas de `scripts/pm-alta.sh`, con un curl simulado: nunca toca la red.
"""
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".claude" / "skills"
MARKETING = SKILLS / "director-marketing" / "SKILL.md"
FUENTES = {
    "director-marketing": MARKETING,
    "pm-escribir-api": SKILLS / "pm-escribir-api" / "SKILL.md",
    "convención": ROOT / "docs" / "encargos-antigravity.md",
    "skill-encargos": ROOT / "docs" / "antigravity" / "skill-encargos.md",
}
PROYECTOS = ["ECO", "DEV", "POS", "BOT"]
# Una lista de códigos de proyecto entre comillas invertidas: «`ECO`, `DEV`, `POS` o `BOT`» (también con «y» o «ni»).
LISTA = re.compile(r"`[A-Z]{3}`(?:, `[A-Z]{3}`)*,? (?:o|y|ni) `[A-Z]{3}`")
CURL_FALSO = """#!/usr/bin/env bash
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && salida=$2; shift; done
echo '{"id":"POS-099"}' > "$salida"; printf '201'
"""


def plano(texto):
    return " ".join(texto.split())


def listas_de_proyectos(texto):
    """Cada lista de códigos de proyecto del texto, como lista de códigos."""
    return [re.findall(r"`([A-Z]{3})`", m) for m in LISTA.findall(plano(texto))]


def ejemplos_json(texto):
    return [json.loads(b) for b in re.findall(r"```json\n(.*?)\n```", texto, re.S)]


def pasa_pm_alta(datos):
    """Corre scripts/pm-alta.sh con el ejemplo y un curl falso en PATH; devuelve el proceso."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "curl").write_text(CURL_FALSO)
        (tmp / "curl").chmod(0o755)
        archivo = tmp / "tarea.json"
        archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        entorno = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}"}
        return subprocess.run(["bash", str(ROOT / "scripts" / "pm-alta.sh"), "tareas", str(archivo)],
                              env=entorno, capture_output=True, text=True, timeout=30)


class TestMismosProyectos(unittest.TestCase):
    def test_criterio_3_las_cuatro_fuentes_nombran_los_mismos_proyectos(self):
        for nombre, ruta in FUENTES.items():
            with self.subTest(fuente=nombre):
                listas = listas_de_proyectos(ruta.read_text(encoding="utf-8"))
                self.assertTrue(listas, f"{nombre} no nombra los proyectos de los encargos")
                for lista in listas:
                    self.assertEqual(lista, PROYECTOS, f"{nombre} dice {lista}")

    def test_la_prueba_detecta_una_fuente_sin_bot(self):
        self.assertEqual(listas_de_proyectos("`proyectoId` `ECO`, `DEV` o `POS`;"), [["ECO", "DEV", "POS"]])


class TestDirectorMarketing(unittest.TestCase):
    def setUp(self):
        self.texto = plano(MARKETING.read_text(encoding="utf-8"))

    def assertIn(self, frase, texto, msg=None):
        # Sin volcar la skill entera en el mensaje de fallo.
        self.assertTrue(frase in texto, msg or f"falta: {frase}")

    def test_criterio_1_bot_y_destino_de_la_botilleria(self):
        self.assertIn("`proyectoId` `ECO`, `DEV`, `POS` o `BOT`", self.texto)
        self.assertIn("la botillería va siempre con `BOT` y su destino es «Botillería…»", self.texto)

    def test_criterio_2_topes_sí_paq_y_corrida_diaria(self):
        self.assertIn("los números de los topes de cada encargo los propones tú, y solo valen los que aprueba el "
                      "propietario con el «sí PAQ» de ese paquete", self.texto)
        self.assertIn("La corrida diaria de Antigravity ejecuta 5 encargos como máximo", self.texto)
        # El máximo es el mismo que dice la skill de Antigravity.
        skill = plano(FUENTES["skill-encargos"].read_text(encoding="utf-8"))
        self.assertIn("Ejecutas como máximo 5 encargos", skill)


class TestEjemplosPasanPmAlta(unittest.TestCase):
    def setUp(self):
        self.ejemplos = ejemplos_json(FUENTES["convención"].read_text(encoding="utf-8"))

    def test_criterio_4_cada_ejemplo_de_la_convencion_pasa_pm_alta(self):
        self.assertGreaterEqual(len(self.ejemplos), 6)
        for ejemplo in self.ejemplos:
            with self.subTest(titulo=ejemplo.get("titulo")):
                r = pasa_pm_alta(ejemplo)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_la_prueba_detecta_un_ejemplo_roto(self):
        # Sin «modo: manual», el de costo variable no pasa: las reglas de pm-alta.sh sí corren sobre los ejemplos.
        variable = next(e for e in self.ejemplos if "costo_max_usd" in e["instrucciones"])
        roto = {**variable, "instrucciones": variable["instrucciones"].replace("modo: manual\n", "")}
        r = pasa_pm_alta(roto)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("modo: manual", r.stderr)


if __name__ == "__main__":
    unittest.main()
