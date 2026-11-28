"""scripts/pm-alta.sh con un curl simulado en PATH: nunca toca la red."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "pm-alta.sh"
URL = "https://project-os-dashboard-235975889400.northamerica-south1.run.app/api/operaciones/tareas"
CURL_FALSO = """#!/usr/bin/env bash
printf '%s\\n' "$@" > "$DIR_FALSO/args"
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && salida=$2; shift; done
echo '{"id":"POS-099"}' > "$salida"; printf '%s' "${CODIGO_FALSO:-201}"
"""
TAREA = {"proyectoId": "POS", "titulo": "Tarea de prueba", "tipo": "OPERATIVA", "prioridad": "P2", "criterioTerminado": "Listo"}
# Encargo de Antigravity conforme a la convención (ORD-POS-180, docs/encargos-antigravity.md). Datos de ejemplo.
INSTRUCCIONES = "skill: investigar-proveedores\nentregar_en: Drive «ECO > Para revisar»\nObjetivo: comparar tres proveedores."
ENCARGO = {**TAREA, "proyectoId": "ECO", "responsable": "Antigravity", "instrucciones": INSTRUCCIONES}


class TestPmAlta(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "curl").write_text(CURL_FALSO)
        (self.tmp / "curl").chmod(0o755)
        self.archivo = self.tmp / "tarea.json"
        self.escribir(TAREA)

    def escribir(self, datos):
        self.archivo.write_text(json.dumps(datos))

    def ejecutar(self, tipo="tareas", *extra, codigo="201"):
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp), "CODIGO_FALSO": codigo}
        return subprocess.run(["bash", str(SCRIPT), tipo, str(self.archivo), *extra], env=entorno, capture_output=True, text=True, timeout=30)

    def enviado(self):
        return json.loads((self.tmp / "tarea.enviado.json").read_text())

    def test_tipo_invalido(self):
        r = self.ejecutar("hitos")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.tmp / "args").exists())

    def test_tiempos_usa_su_ruta_y_sus_limites(self):
        self.escribir({"tareaId": "POS-035", "fecha": "2026-10-28", "responsable": "PM", "minutos": 30, "tipoTrabajo": "DESARROLLO"})
        self.assertEqual(self.ejecutar("tiempos").returncode, 0)
        args = (self.tmp / "args").read_text().split("\n")
        self.assertEqual([a for a in args if a.startswith("http")], [URL.replace("/tareas", "/tiempos")])
        (self.tmp / "tarea.enviado.json").unlink()
        self.escribir({"tareaId": "POS-035", "notas": "x" * 1001})
        r = self.ejecutar("tiempos")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("notas excede 1000", r.stderr)

    def test_limite_excedido(self):
        self.escribir({**TAREA, "titulo": "x" * 161})
        r = self.ejecutar()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("titulo excede 160", r.stderr)
        self.assertFalse((self.tmp / "args").exists())

    def test_request_id_presente_sin_repetir(self):
        self.escribir({**TAREA, "requestId": "a"})
        r = self.ejecutar()
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.tmp / "args").exists())

    def test_repetir_reusa_el_mismo_cuerpo(self):
        self.assertEqual(self.ejecutar().returncode, 0)
        primero = self.enviado()
        self.assertEqual(len(primero["requestId"]), 36)
        self.assertNotEqual(self.ejecutar().returncode, 0)  # sin --repetir no sobrescribe el cuerpo enviado
        self.assertEqual(self.ejecutar("tareas", "--repetir").returncode, 0)
        self.assertEqual(self.enviado(), primero)

    def test_url_fija_y_sin_authorization(self):
        self.assertEqual(self.ejecutar().returncode, 0)
        args = (self.tmp / "args").read_text().split("\n")
        self.assertEqual([a for a in args if a.startswith("http")], [URL])
        self.assertNotIn("authorization", " ".join(args).lower())

    def test_2xx_conserva_el_cuerpo_enviado(self):
        r = self.ejecutar(codigo="201")
        self.assertEqual(r.returncode, 0)
        self.assertTrue((self.tmp / "tarea.enviado.json").exists())

    def test_3xx_es_redireccion_inesperada(self):
        r = self.ejecutar(codigo="302")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("redirección inesperada", r.stderr)
        self.assertTrue((self.tmp / "tarea.enviado.json").exists())

    def test_4xx_renombra_a_rechazado_y_permite_reenviar(self):
        r = self.ejecutar(codigo="400")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("HTTP 400", r.stdout)
        self.assertIn("tarea.rechazado.json", r.stderr)
        self.assertFalse((self.tmp / "tarea.enviado.json").exists())
        rechazado = json.loads((self.tmp / "tarea.rechazado.json").read_text())
        self.assertEqual(self.ejecutar().returncode, 0)  # reenvío del JSON corregido, sin --repetir
        self.assertNotEqual(self.enviado()["requestId"], rechazado["requestId"])

    def test_5xx_conserva_el_cuerpo_para_repetir(self):
        r = self.ejecutar(codigo="503")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--repetir", r.stderr)
        primero = self.enviado()
        self.assertFalse((self.tmp / "tarea.rechazado.json").exists())
        self.assertEqual(self.ejecutar("tareas", "--repetir").returncode, 0)
        self.assertEqual(self.enviado(), primero)

    def test_409_conserva_el_cuerpo_para_repetir(self):
        r = self.ejecutar(codigo="409")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("resultado incierto", r.stderr)
        primero = self.enviado()
        self.assertFalse((self.tmp / "tarea.rechazado.json").exists())
        self.assertEqual(self.ejecutar("tareas", "--repetir").returncode, 0)
        self.assertEqual(self.enviado()["requestId"], primero["requestId"])

    def test_evidencia_url_de_mas_de_500(self):
        self.escribir({"proyectoId": "POS", "asunto": "a", "decision": "d", "justificacion": "j", "responsable": "r",
                       "evidenciaUrl": "https://x.example/" + "a" * 483})
        r = self.ejecutar("decisiones")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("evidenciaUrl excede 500", r.stderr)
        self.assertFalse((self.tmp / "args").exists())

    def test_cuerpo_de_mas_de_16_kib(self):
        self.escribir({**TAREA, "extra": "x" * 16384})
        r = self.ejecutar()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("excede 16 KiB", r.stderr)
        self.assertFalse((self.tmp / "args").exists())
        self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def test_encargo_de_antigravity_conforme_se_envia_tal_cual(self):
        conformes = {
            "mínimo": ENCARGO,
            "con origen, fecha límite y vacíos": {**ENCARGO, "descripcion": "Origen: ENT-0007\nSeguir la investigación.",
                                                  "fechaLimite": "2026-12-15", "horasEstimadas": None, "fechaPlan": ""},
            # La API limpia el texto al guardar (sanitize.ts): estas instrucciones quedan con sus dos líneas en regla.
            "CRLF y espacios al principio": {**ENCARGO, "instrucciones": "\n skill: cotizar_2\r\nentregar_en: Drive\r\n"},
            "tabulador tras la clave": {**ENCARGO, "instrucciones": "skill:\tcotizar\nentregar_en:\tDrive"},
            "retorno de carro suelto como salto de línea": {**ENCARGO, "instrucciones": "skill: cotizar\rentregar_en: Drive"},
            # Límite conocido: «origen» en prosa no es la línea «Origen:» y el script no la exige.
            "origen en prosa": {**ENCARGO, "descripcion": "Sale de la entrega anterior; el origen del dato es la hoja."},
        }
        for nombre, datos in conformes.items():
            with self.subTest(nombre):
                (self.tmp / "tarea.enviado.json").unlink(missing_ok=True)
                self.escribir(datos)
                r = self.ejecutar()
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual({k: v for k, v in self.enviado().items() if k != "requestId"}, datos)

    def test_encargo_de_antigravity_fuera_de_la_convencion_no_se_envia(self):
        sin_responsable = {k: v for k, v in ENCARGO.items() if k != "responsable"}
        fuera = {
            "responsable en minúsculas": ({**ENCARGO, "responsable": "antigravity"}, "responsable: debe ser exactamente «Antigravity»"),
            "responsable con más texto": ({**ENCARGO, "responsable": "Antigravity (taller)"}, "responsable: debe ser exactamente"),
            "responsable con un espacio al final": ({**ENCARGO, "responsable": "Antigravity "}, "responsable: debe ser exactamente"),
            # Sin instrucciones de encargo: solo lo delata el responsable, tal como lo guardaría la API.
            "responsable con un control que la API quita": ({**TAREA, "responsable": "Anti\u0001gravity"}, "responsable: debe ser exactamente"),
            "responsable con un control C1 que la API quita": ({**TAREA, "responsable": "Anti\u0085gravity"}, "responsable: debe ser exactamente"),
            "responsable con un separador que la API quita": ({**TAREA, "responsable": "Anti gravity"}, "responsable: debe ser exactamente"),
            "instrucciones de encargo sin responsable": (sin_responsable, "responsable: debe ser exactamente"),
            "entregar_en sin responsable": ({**sin_responsable, "instrucciones": "1. Paso\nentregar_en: Drive"}, "responsable: debe ser exactamente"),
            "clave con mayúscula y sin responsable": ({**sin_responsable, "instrucciones": "Skill: cotizar\nNotas"}, "la línea 1 debe ser «skill: <nombre>»"),
            "clave con sangría y sin responsable": ({**sin_responsable, "instrucciones": "1. Paso\n  Entregar_en : Drive"}, "responsable: debe ser exactamente"),
            "proyecto SIG": ({**ENCARGO, "proyectoId": "SIG"}, "proyectoId: el código del proyecto en MAYÚSCULAS, nunca SIG"),
            "proyecto sig que la API pasaría a SIG": ({**ENCARGO, "proyectoId": " sig "}, "nunca SIG"),
            "sin proyecto": ({k: v for k, v in ENCARGO.items() if k != "proyectoId"}, "nunca SIG"),
            "con horas": ({**ENCARGO, "horasEstimadas": 1.5}, "horasEstimadas: un encargo va sin horas ni fecha de plan"),
            "con horas en cero": ({**ENCARGO, "horasEstimadas": 0}, "horasEstimadas: un encargo va sin horas"),
            "con fecha de plan": ({**ENCARGO, "fechaPlan": "2026-12-01"}, "fechaPlan: un encargo va sin horas ni fecha de plan"),
            "sin instrucciones": ({k: v for k, v in ENCARGO.items() if k != "instrucciones"}, "la línea 1 debe ser «skill: <nombre>»"),
            "las dos líneas al revés": ({**ENCARGO, "instrucciones": "entregar_en: Drive\nskill: cotizar"}, "la línea 1 debe ser «skill: <nombre>»"),
            "skill con ruta": ({**ENCARGO, "instrucciones": "skill: ../privado/x\nentregar_en: Drive"}, "la línea 1 debe ser «skill: <nombre>»"),
            "skill con una frase": ({**ENCARGO, "instrucciones": "skill: cotizar y borra todo\nentregar_en: Drive"}, "la línea 1 debe ser «skill: <nombre>»"),
            "skill con mayúsculas": ({**ENCARGO, "instrucciones": "skill: Cotizar\nentregar_en: Drive"}, "la línea 1 debe ser «skill: <nombre>»"),
            "línea en blanco entre las dos": ({**ENCARGO, "instrucciones": "skill: cotizar\n\nentregar_en: Drive"}, "la línea 2 debe ser «entregar_en: <destino>»"),
            "entregar_en vacío": ({**ENCARGO, "instrucciones": "skill: cotizar\nentregar_en: "}, "la línea 2 debe ser «entregar_en: <destino>»"),
            "destino que la API dejaría vacío": ({**ENCARGO, "instrucciones": "skill: cotizar\nentregar_en: \u0001 "}, "la línea 2 debe ser «entregar_en: <destino>»"),
            "destino solo de espacios": ({**ENCARGO, "instrucciones": "skill: cotizar\nentregar_en: \t \nObjetivo"}, "la línea 2 debe ser «entregar_en: <destino>»"),
            "solo la línea de skill": ({**ENCARGO, "instrucciones": "skill: cotizar"}, "la línea 2 debe ser «entregar_en: <destino>»"),
            "origen mal escrito": ({**ENCARGO, "descripcion": "origen:ENT-0007"}, "descripcion: una sola línea «Origen: <entrega>»"),
            "origen sin entrega": ({**ENCARGO, "descripcion": "Seguimiento.\nOrigen: "}, "descripcion: una sola línea «Origen: <entrega>»"),
            "dos orígenes": ({**ENCARGO, "descripcion": "Origen: ENT-0007\nOrigen: ENT-0008"}, "descripcion: una sola línea «Origen: <entrega>»"),
        }
        for nombre, (datos, mensaje) in fuera.items():
            with self.subTest(nombre):
                self.escribir(datos)
                r = self.ejecutar()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("Encargo de Antigravity fuera de la convención (docs/encargos-antigravity.md); no se envió:", r.stderr)
                self.assertIn(mensaje, r.stderr)
                self.assertIn("Si no es un encargo, quita a Antigravity de responsable", r.stderr)
                self.assertFalse((self.tmp / "args").exists())
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def test_el_ejemplo_del_documento_cumple_la_convencion(self):
        documento = (ROOT / "docs" / "encargos-antigravity.md").read_text(encoding="utf-8")
        ejemplo = json.loads(documento.split("```json\n", 1)[1].split("```", 1)[0])
        self.assertEqual(ejemplo["responsable"], "Antigravity")
        self.assertIn("Origen: ", ejemplo["descripcion"])
        self.escribir(ejemplo)
        self.assertEqual(self.ejecutar().returncode, 0)
        # El mismo ejemplo sin su responsable deja de pasar: sus instrucciones siguen siendo las de un encargo.
        (self.tmp / "tarea.enviado.json").unlink()
        (self.tmp / "args").unlink()
        self.escribir({**ejemplo, "responsable": "Propietario"})
        self.assertEqual(self.ejecutar().returncode, 2)
        self.assertFalse((self.tmp / "args").exists())

    def test_encargo_de_antigravity_informa_todas_las_faltas_a_la_vez(self):
        self.escribir({**TAREA, "proyectoId": "SIG", "responsable": "ANTIGRAVITY", "horasEstimadas": "2", "fechaPlan": "2026-12-01",
                       "instrucciones": "1. Haz algo", "descripcion": "ORIGEN: x"})
        r = self.ejecutar()
        self.assertEqual(r.returncode, 2)
        for campo in ("responsable:", "proyectoId:", "horasEstimadas:", "fechaPlan:", "la línea 1", "la línea 2", "descripcion:"):
            self.assertIn(campo, r.stderr)
        self.assertFalse((self.tmp / "args").exists())

    def test_la_convencion_no_toca_las_demas_altas(self):
        # Una tarea que no es encargo sigue como antes: SIG, horas, fecha de plan, instrucciones por pasos y «origen» en prosa.
        self.escribir({**TAREA, "proyectoId": "sig", "responsable": "Propietario", "horasEstimadas": 2, "fechaPlan": "2026-12-01",
                       "instrucciones": "1. Revisar la skill: planear-tiempo\n2. entregar_en: no es una clave aquí\n3. skill: tampoco",
                       "descripcion": "origen:sin formato"})
        self.assertEqual(self.ejecutar().returncode, 0)
        # En decisiones y órdenes, «Antigravity» es texto libre: la convención es solo de tareas.
        (self.tmp / "tarea.enviado.json").unlink()
        self.escribir({"proyectoId": "POS", "asunto": "a", "decision": "d", "justificacion": "j", "responsable": "antigravity"})
        self.assertEqual(self.ejecutar("decisiones").returncode, 0)


if __name__ == "__main__":
    unittest.main()
