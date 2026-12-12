"""scripts/pm-alta.sh con un curl simulado en PATH: nunca toca la red."""
import json
import os
import re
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
INSTRUCCIONES = "skill: investigar\nentregar_en: Drive «ECO > Para revisar»\nObjetivo: comparar tres proveedores."
# De costo variable (skill de una categoría marcada «De costo variable»): con «modo: manual» y los tres topes.
INSTRUCCIONES_VARIABLE = ("skill: image-generator\nentregar_en: Drive «ECO > Para revisar»\nObjetivo: cuatro fondos.\n"
                          "modo: manual\nlimite_generaciones: 8\nduracion_max_seg: 30\ncosto_max_usd: 1")
ENCARGO = {**TAREA, "proyectoId": "ECO", "responsable": "Antigravity", "instrucciones": INSTRUCCIONES}
# De costo fijo y fuera de «Investigación» (ORD-POS-198: la investigación no lleva topes ni «modo: manual»).
INSTRUCCIONES_CANVA = "skill: canva-instagram-post\nentregar_en: Canva «ECO > Para revisar»\nObjetivo: tres posts."


DOC_SKILLS = ROOT / "docs" / "antigravity" / "skill-encargos.md"


def categorias_del_documento(texto):
    """{categoría: (nombres, de costo variable)} del primer bloque de viñetas de «Skills permitidas» (ORD-POS-200)."""
    seccion = texto.split("\n## Skills permitidas\n", 1)[1].split("\n## ", 1)[0]
    bloque = "\n- " + seccion.split("\n- ", 1)[1].split("\n\n", 1)[0]
    categorias = {}
    for renglon in bloque.split("\n- ")[1:]:
        renglon = " ".join(renglon.split())
        nombre, resto = renglon.split(":", 1)
        categorias[nombre] = (re.findall(r"`([a-z0-9]+(?:[_-][a-z0-9]+)*)`", resto),
                              bool(re.search(r"(?:^|\. )De costo variable:", resto.strip())))
    return categorias


def nombre_completo(nombre):
    """Patrón que solo encuentra `nombre` entero: «eco» no aparece dentro de «ecosistema» ni de «eco-x»."""
    return rf"(?<![A-Za-z0-9_-]){re.escape(nombre)}(?![A-Za-z0-9_-])"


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

    def ejecutar_json(self, datos, raiz=ROOT):
        # Un alta nueva, desde cero, con el script de `raiz` (una copia en las pruebas de la lista blanca).
        for nombre in ("args", "tarea.enviado.json"):
            (self.tmp / nombre).unlink(missing_ok=True)
        self.escribir(datos)
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp), "CODIGO_FALSO": "201"}
        return subprocess.run(["bash", str(raiz / "scripts" / "pm-alta.sh"), "tareas", str(self.archivo)],
                              env=entorno, capture_output=True, text=True, timeout=30)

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
            "CRLF y espacios al principio": {**ENCARGO, "instrucciones": "\n skill: investigar\r\nentregar_en: Drive «ECO»\r\n"},
            "tabulador tras la clave": {**ENCARGO, "instrucciones": "skill:\tinvestigar\nentregar_en:\tDrive «ECO»"},
            "retorno de carro suelto como salto de línea": {**ENCARGO, "instrucciones": "skill: investigar\rentregar_en: Drive «ECO»"},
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
            "proyecto SIG": ({**ENCARGO, "proyectoId": "SIG"}, "proyectoId: ECO, DEV, POS o BOT, en MAYÚSCULAS; nunca SIG"),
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

    def test_todos_los_ejemplos_del_documento_pasan(self):
        documento = (ROOT / "docs" / "encargos-antigravity.md").read_text(encoding="utf-8")
        ejemplos = [json.loads(b.split("```", 1)[0]) for b in documento.split("```json\n")[1:]]
        self.assertGreaterEqual(len(ejemplos), 6)
        for ejemplo in ejemplos:
            with self.subTest(ejemplo["titulo"]):
                (self.tmp / "tarea.enviado.json").unlink(missing_ok=True)
                self.escribir(ejemplo)
                r = self.ejecutar()
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual({k: v for k, v in self.enviado().items() if k != "requestId"}, ejemplo)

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

    def test_dec_pos_054_rechaza_lo_que_antigravity_no_ejecutaria(self):
        # ORD-POS-196: destino, proyecto, lista blanca y topes del costo variable (docs/antigravity/skill-encargos.md).
        variable = {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE}
        sin = lambda linea: {**ENCARGO, "instrucciones": "\n".join(l for l in INSTRUCCIONES_VARIABLE.split("\n") if l != linea)}
        con = lambda vieja, nueva: {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace(vieja, nueva)}
        destino = "instrucciones: el destino debe ser Canva «carpeta», Figma «proyecto» o Drive «carpeta»"
        lista = "no está en la lista blanca (docs/antigravity/skill-encargos.md, «Skills permitidas»)"
        manual = "instrucciones: un encargo de costo variable lleva la línea «modo: manual»"
        tope = lambda k: (f"instrucciones: un encargo de costo variable lleva una sola línea «{k}: <entero mayor que cero>»"
                          if k != "costo_max_usd" else "instrucciones: un encargo de costo variable lleva una sola línea "
                          "«costo_max_usd: <número mayor que cero y no mayor que el tope mensual de US$ 20>»")
        fuera = {
            "destino sin forma": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive"}, destino),
            "destino por correo": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: correo «a»"}, destino),
            "destino en una URL": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: https://drive.example/x"}, destino),
            "destino en minúsculas": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: drive «ECO»"}, destino),
            "destino con comillas rectas": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive \"ECO\""}, destino),
            "destino vacío entre comillas": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive « »"}, destino),
            "destino con texto después": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive «ECO» y Canva"}, destino),
            "proyecto DOC": ({**ENCARGO, "proyectoId": "DOC"}, "proyectoId: ECO, DEV, POS o BOT"),
            "proyecto en minúsculas": ({**ENCARGO, "proyectoId": "eco"}, "proyectoId: ECO, DEV, POS o BOT"),
            "skill fuera de la lista": ({**ENCARGO, "instrucciones": "skill: gmail\nentregar_en: Drive «ECO»"}, "la skill «gmail» " + lista),
            "la skill encargos": ({**ENCARGO, "instrucciones": "skill: encargos\nentregar_en: Drive «ECO»"}, "la skill «encargos» " + lista),
            "medios sin modo manual": (sin("modo: manual"), manual),
            "modo distinto de manual": (con("modo: manual", "modo: diario"), manual),
            "medios sin topes": ({**ENCARGO, "instrucciones": "skill: gemini-api-cli\nentregar_en: Drive «ECO»\nmodo: manual"},
                                 tope("limite_generaciones")),
            "sin limite_generaciones": (sin("limite_generaciones: 8"), tope("limite_generaciones")),
            "sin duracion_max_seg": (sin("duracion_max_seg: 30"), tope("duracion_max_seg")),
            "sin costo_max_usd": (sin("costo_max_usd: 1"), tope("costo_max_usd")),
            "tope en cero": (con("costo_max_usd: 1", "costo_max_usd: 0"), tope("costo_max_usd")),
            "tope en 0.0": (con("costo_max_usd: 1", "costo_max_usd: 0.0"), tope("costo_max_usd")),
            "tope negativo": (con("duracion_max_seg: 30", "duracion_max_seg: -30"), tope("duracion_max_seg")),
            "tope que no es número": (con("limite_generaciones: 8", "limite_generaciones: ocho"), tope("limite_generaciones")),
            "tope con unidad": (con("costo_max_usd: 1", "costo_max_usd: 1 USD"), tope("costo_max_usd")),
            "tope repetido": (con("costo_max_usd: 1", "costo_max_usd: 1\ncosto_max_usd: 50"), tope("costo_max_usd")),
            # Un parámetro de gasto vuelve de costo variable a cualquier skill (sección «Gasto»).
            "parámetro de gasto en una skill de costo fijo": ({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\ncosto_max_usd: 1"}, manual),
            "parámetro de gasto con mayúsculas": ({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nCosto_Max_USD: 1"}, tope("costo_max_usd")),
        }
        self.assertEqual(self.ejecutar_json(variable).returncode, 0)
        for nombre, (datos, mensaje) in fuera.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("no se envió:", r.stderr)
                self.assertIn(mensaje, r.stderr)
                self.assertFalse((self.tmp / "args").exists())
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def test_dec_pos_054_lo_que_cumple_pasa_igual(self):
        pasan = {
            "Canva": {**ENCARGO, "instrucciones": "skill: canva-instagram-post\nentregar_en: Canva «ECO > Para revisar»"},
            "Figma": {**ENCARGO, "proyectoId": "DEV", "instrucciones": "skill: figma-use\nentregar_en: Figma «Marketing»\nObjetivo: x"},
            "Drive": {**ENCARGO, "proyectoId": "POS"},
            "BOT": {**ENCARGO, "proyectoId": "BOT", "instrucciones": "skill: investigar\nentregar_en: Drive «Botillería > Para revisar»"},
            "costo variable completo": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE},
            "topes decimales y espacio final": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 0.5 ")},
            "costo fijo con modo manual": {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nmodo: manual"},
            "parámetro de gasto en prosa, en costo fijo": {**ENCARGO, "instrucciones": INSTRUCCIONES + "\nLímite: sin costo_max_usd que valga"},
            # ORD-POS-198: lo que sigue cumpliendo pasa igual.
            "costo en el tope mensual": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 20")},
            "costo decimal bajo el tope": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 19.99")},
            "subcarpetas con >": {**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive «ECO > 2026 > Para revisar»"},
            "BOT en Canva": {**ENCARGO, "proyectoId": "BOT", "instrucciones": "skill: canva-thumbnail-maker\nentregar_en: Canva «Botillería > Para revisar»"},
            "botillería en prosa, en ECO": {**ENCARGO, "instrucciones": INSTRUCCIONES + "\nLímite: nada de la botillería"},
            "Cf en otro campo": {**ENCARGO, "titulo": "Tarea\u200b de prueba"},
        }
        for nombre, datos in pasan.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual({k: v for k, v in self.enviado().items() if k != "requestId"}, datos)
                primero = self.enviado()
                self.assertEqual(self.ejecutar("tareas", "--repetir").returncode, 0)
                self.assertEqual(self.enviado(), primero)  # mismo cuerpo y mismo requestId al repetir

    def test_ord_pos_198_rechaza_lo_que_la_simulacion_dejo_pasar(self):
        # ORD-POS-198: un caso por cada rechazo nuevo (issue #440). La skill ya los rechaza; el script, antes del alta.
        variable = lambda vieja, nueva: {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace(vieja, nueva)}
        destino = lambda d, proyecto="ECO", skill="investigar": {**ENCARGO, "proyectoId": proyecto,
                                                                 "instrucciones": f"skill: {skill}\nentregar_en: {d}"}
        cf = "lleva caracteres de formato invisibles (Unicode Cf, como U+200B o U+FEFF)"
        modo = "instrucciones: a lo sumo una línea de modo, y solo «modo: manual»"
        ruta = "instrucciones: el destino no lleva «/», «..» ni una URL entre las comillas; las subcarpetas van con « > »"
        bot = "instrucciones: un encargo de BOT entrega en un destino que empieza por «Botillería»"
        solo_bot = "proyectoId: un destino «Botillería…» es solo de BOT"
        inv = "instrucciones: una skill de «Investigación»"
        entero = lambda k: f"instrucciones: un encargo de costo variable lleva una sola línea «{k}: <entero mayor que cero>»"
        costo = "«costo_max_usd: <número mayor que cero y no mayor que el tope mensual de US$ 20>»"
        fuera = {
            # Criterio 1: Cf en responsable, proyectoId e instrucciones.
            "tope oculto tras U+200B": (variable("costo_max_usd: 1", "costo_max_usd: 1\n\u200bcosto_max_usd: 500"), "instrucciones: " + cf),
            "tope oculto tras U+FEFF": (variable("costo_max_usd: 1", "costo_max_usd: 1\n\ufeffcosto_max_usd: 500"), "instrucciones: " + cf),
            "U+00AD en instrucciones": ({**ENCARGO, "instrucciones": INSTRUCCIONES.replace("comparar", "com\u00adparar")}, "instrucciones: " + cf),
            "U+200B en responsable": ({**ENCARGO, "responsable": "Anti\u200bgravity"}, "responsable: " + cf),
            "U+FEFF al inicio del responsable": ({**ENCARGO, "responsable": "\ufeffAntigravity"}, "responsable: " + cf),
            "U+200B en proyectoId": ({**ENCARGO, "proyectoId": "ECO\u200b"}, "proyectoId: " + cf),
            "solo Cf delata el encargo": ({**TAREA, "responsable": "Anti\u2060gravity"}, "responsable: " + cf),
            "skill tras U+200B, sin responsable": ({**TAREA, "instrucciones": "\u200bskill: investigar\nentregar_en: Drive «ECO»"},
                                                   "instrucciones: " + cf),
            # Criterio 2: una sola línea «modo:», y solo «modo: manual».
            "manual y diario": (variable("modo: manual", "modo: manual\nmodo: diario"), modo),
            "diario y manual": (variable("modo: manual", "modo: diario\nmodo: manual"), modo),
            "dos veces manual": (variable("modo: manual", "modo: manual\nmodo: manual"), modo),
            "modo diario en costo fijo": ({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nmodo: diario"}, modo),
            "Modo con mayúsculas": ({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nModo: Manual"}, modo),
            # Criterio 3: BOT ↔ «Botillería…».
            "BOT con destino de ECO": (destino("Drive «ECO > Para revisar»", "BOT"), bot),
            "BOT con Botillería en medio": (destino("Drive «Marketing > Botillería»", "BOT"), bot),
            "ECO con destino de la botillería": (destino("Drive «Botillería > Para revisar»"), solo_bot),
            "POS con botillería en minúsculas": (destino("Canva «botilleria»", "POS", "canva-instagram-post"), solo_bot),
            # Criterio 4: «Investigación» solo en Drive, sin topes ni «modo: manual».
            "eco con destino Canva": (destino("Canva «ECO»", skill="eco"), inv + " solo entrega en Drive «carpeta»"),
            "investigar en Figma": (destino("Figma «ECO»"), inv + " solo entrega en Drive «carpeta»"),
            "investigar con topes": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive «ECO»\nmodo: manual\n"
                                     "limite_generaciones: 8\nduracion_max_seg: 30\ncosto_max_usd: 1"}, inv + " es de costo fijo"),
            "eco con un tope": ({**ENCARGO, "instrucciones": "skill: eco\nentregar_en: Drive «ECO»\ncosto_max_usd: 1"}, inv + " es de costo fijo"),
            "investigar con modo manual": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nmodo: manual"}, inv + " no lleva «modo: manual»"),
            # Criterio 5: enteros mayores que cero y costo hasta el tope mensual.
            "generaciones decimales": (variable("limite_generaciones: 8", "limite_generaciones: 0.5"), entero("limite_generaciones")),
            "generaciones 8.0": (variable("limite_generaciones: 8", "limite_generaciones: 8.0"), entero("limite_generaciones")),
            "duración decimal": (variable("duracion_max_seg: 30", "duracion_max_seg: 7.5"), entero("duracion_max_seg")),
            "duración en cero": (variable("duracion_max_seg: 30", "duracion_max_seg: 0"), entero("duracion_max_seg")),
            "costo de un millón": (variable("costo_max_usd: 1", "costo_max_usd: 1000000"), costo),
            "costo apenas sobre el tope": (variable("costo_max_usd: 1", "costo_max_usd: 20.01"), costo),
            # Criterio 6: ni URL, ni «..», ni «/» dentro de las comillas.
            "URL entre las comillas": (destino("Drive «https://drive.example/x»"), ruta),
            "esquema sin barra final": (destino("Drive «ECO > file://x»"), ruta),
            "subir de carpeta": (destino("Drive «ECO > ..»"), ruta),
            "puntos en el nombre": (destino("Drive «ECO..privado»"), ruta),
            "barra como separador": (destino("Drive «ECO/Para revisar»"), ruta),
        }
        for nombre, (datos, mensaje) in fuera.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("no se envió:", r.stderr)
                self.assertIn(mensaje, r.stderr)
                self.assertFalse((self.tmp / "args").exists())
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def test_ord_pos_198_tareas_que_no_son_encargos_no_cambian(self):
        # Un Cf, un «modo:», un destino con barra o «botillería» fuera de un encargo no lo vuelven encargo.
        tareas = {
            "Cf en el responsable": {**TAREA, "responsable": "Propie\u200btario"},
            "Cf en instrucciones": {**TAREA, "instrucciones": "\ufeff1. Revisar\nmodo: diario\nDrive «a/b» de la botillería"},
            "BOT sin encargo": {**TAREA, "proyectoId": "BOT", "responsable": "Propietario"},
        }
        for nombre, datos in tareas.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual({k: v for k, v in self.enviado().items() if k != "requestId"}, datos)

    def test_tope_mensual_se_lee_del_documento(self):
        # El tope mensual vive en la sección «Gasto» de skill-encargos.md; sin él, todo encargo de costo variable se rechaza.
        documento = (ROOT / "docs" / "antigravity" / "skill-encargos.md").read_text(encoding="utf-8")
        self.assertIn("pasa de US$ 20", documento)
        self.assertNotIn("20", re.findall(r"tope_mes[^\n]*", SCRIPT.read_text(encoding="utf-8"))[0])
        copia = self.tmp / "copia"
        (copia / "scripts").mkdir(parents=True)
        (copia / "docs" / "antigravity").mkdir(parents=True)
        (copia / "scripts" / "pm-alta.sh").write_text(SCRIPT.read_text(encoding="utf-8"))
        doc = copia / "docs" / "antigravity" / "skill-encargos.md"
        treinta = {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 30")}
        doc.write_text(documento.replace("pasa de US$ 20", "pasa de US$ 50"))
        self.assertEqual(self.ejecutar_json(treinta, copia).returncode, 0)
        doc.write_text(documento.replace("pasa de US$ 20", "pasa de veinte dólares"))
        r = self.ejecutar_json({**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE}, copia)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no se pudo leer el tope mensual", r.stderr)
        self.assertEqual(self.ejecutar_json(ENCARGO, copia).returncode, 0)  # uno de costo fijo no lo necesita

    def test_lista_blanca_se_lee_del_documento(self):
        # La lista vive en docs/antigravity/skill-encargos.md («Skills permitidas»); el script no la copia.
        documento = DOC_SKILLS.read_text(encoding="utf-8")
        # ORD-POS-200: los nombres de costo variable salen del documento (la marca «De costo variable:»), no de una lista
        # escrita aquí, y se comparan enteros.
        categorias = categorias_del_documento(documento)
        nombres = [n for skills, _ in categorias.values() for n in skills]
        variables = {n for skills, variable in categorias.values() if variable for n in skills}
        self.assertTrue({"eco", "investigar", "canva-instagram-post", "figma-use", "image-generator"} <= set(nombres))
        self.assertTrue(variables)
        self.assertNotIn("investigar", variables)
        script = SCRIPT.read_text(encoding="utf-8")
        for nombre in nombres:
            with self.subTest(nombre):
                self.assertNotRegex(script, nombre_completo(nombre))
                resto = INSTRUCCIONES_VARIABLE.split("\n", 2)[2] if nombre in variables else "Objetivo: x"
                datos = {**ENCARGO, "instrucciones": f"skill: {nombre}\nentregar_en: Drive «ECO»\n{resto}"}
                self.assertEqual(self.ejecutar_json(datos).returncode, 0)
        # Con una copia del script y del documento, lo que cambia en el documento cambia lo que pasa.
        copia = self.tmp / "copia"
        (copia / "scripts").mkdir(parents=True)
        (copia / "docs" / "antigravity").mkdir(parents=True)
        (copia / "scripts" / "pm-alta.sh").write_text(script)
        nueva = "skill: nueva-skill\nentregar_en: Drive «ECO»"
        cambiado = documento.replace("- Investigación: `eco`, `investigar`.", "- Investigación: `eco`, `nueva-skill`.")
        self.assertNotEqual(cambiado, documento)
        (copia / "docs" / "antigravity" / "skill-encargos.md").write_text(cambiado)
        self.assertEqual(self.ejecutar_json({**ENCARGO, "instrucciones": nueva}, copia).returncode, 0)
        r = self.ejecutar_json(ENCARGO, copia)  # «investigar» salió de la lista copiada
        self.assertEqual(r.returncode, 2)
        self.assertIn("la skill «investigar» no está en la lista blanca", r.stderr)
        # Sin documento no hay lista: todo encargo se rechaza; una tarea que no es encargo pasa.
        (copia / "docs" / "antigravity" / "skill-encargos.md").unlink()
        r = self.ejecutar_json(ENCARGO, copia)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no se pudo leer la lista blanca", r.stderr)
        self.assertEqual(self.ejecutar_json(TAREA, copia).returncode, 0)

    def test_nombre_completo_no_casa_con_subcadenas(self):
        self.assertRegex("skill: eco\n", nombre_completo("eco"))
        for texto in ("ecosistema", "eco-x", "x-eco", "eco_2", "ECO"):
            with self.subTest(texto):
                self.assertNotRegex(texto, nombre_completo("eco"))

    def test_ord_pos_200_rechaza_repeticiones(self):
        # H1 del SEGUNDO de #435: «skill:» o «entregar_en:» repetidos, y un tope repetido con viñeta, sangría o mayúsculas.
        una_skill = "instrucciones: una sola línea «skill:»; hay más de una"
        un_destino = "instrucciones: una sola línea «entregar_en:»; hay más de una"
        costo = "lleva una sola línea «costo_max_usd: <número"
        variable = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE + extra}
        casos = {
            "skill repetida": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nskill: eco"}, una_skill),
            "skill repetida con viñeta y mayúsculas": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n- SKILL: eco"}, una_skill),
            "skill repetida con sangría": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n    Skill : investigar"}, una_skill),
            "entregar_en repetido": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nentregar_en: Drive «ECO»"}, un_destino),
            "entregar_en con viñeta": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n* Entregar_En: Canva «ECO»"}, un_destino),
            "entregar_en tras U+200B": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n\u200bentregar_en: Drive «ECO»"}, un_destino),
            "costo con viñeta": (variable("\n- costo_max_usd: 500"), costo),
            "costo con sangría": (variable("\n   costo_max_usd: 0.5"), costo),
            "costo en mayúsculas": (variable("\nCOSTO_MAX_USD: 1"), costo),
            "costo con viñeta •": (variable("\n• costo_max_usd: 1"), costo),
            "límite con viñeta +": (variable("\n+ limite_generaciones: 9"), "una sola línea «limite_generaciones: <entero"),
            "duración con viñeta *": (variable("\n* Duracion_Max_Seg: 5"), "una sola línea «duracion_max_seg: <entero"),
            # Un tope con viñeta también hace de costo variable un encargo de Canva, y no cabe en uno de investigación.
            "tope con viñeta en Canva": ({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n- costo_max_usd: 1"},
                                         "un encargo de costo variable lleva la línea «modo: manual»"),
            "tope con viñeta en investigación": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n- costo_max_usd: 1"},
                                                 "una skill de «Investigación» es de costo fijo"),
        }
        for nombre, (datos, mensaje) in casos.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(mensaje, r.stderr)
                self.assertFalse((self.tmp / "args").exists())
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())
        # Lo que cumple pasa igual, con el mismo cuerpo y un requestId: una línea de cada clave, y «skill» o
        # «entregar_en» en prosa, sin dos puntos tras la clave, no cuentan.
        for datos in ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nLímite: la skill entregar_en Drive es la de arriba."},
                      variable(""), {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA}):
            with self.subTest(datos["instrucciones"][:40]):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 0, r.stderr)
                enviado = self.enviado()
                self.assertRegex(enviado.pop("requestId"), r"^[0-9a-f-]{36}$")
                self.assertEqual(enviado, datos)

    def test_ord_pos_200_costo_variable_lo_marca_el_documento(self):
        # H2 del SEGUNDO de #435: renombrar «Medios» no vuelve de costo fijo a sus skills; sin la marca, nada pasa.
        documento = DOC_SKILLS.read_text(encoding="utf-8")
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("Medios", script)
        copia = self.tmp / "copia"
        (copia / "scripts").mkdir(parents=True)
        (copia / "docs" / "antigravity").mkdir(parents=True)
        (copia / "scripts" / "pm-alta.sh").write_text(script)
        doc = copia / "docs" / "antigravity" / "skill-encargos.md"
        sin_topes = {**ENCARGO, "instrucciones": "skill: image-generator\nentregar_en: Drive «ECO»\nObjetivo: x"}
        con_topes = {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE}
        renombrado = documento.replace("\n- Medios: ", "\n- Generativos: ")
        self.assertNotEqual(renombrado, documento)
        doc.write_text(renombrado)
        self.assertEqual(categorias_del_documento(renombrado)["Generativos"][1], True)
        r = self.ejecutar_json(sin_topes, copia)
        self.assertEqual(r.returncode, 2)
        self.assertIn("un encargo de costo variable lleva la línea «modo: manual»", r.stderr)
        self.assertEqual(self.ejecutar_json(con_topes, copia).returncode, 0)
        # La marca, en otra categoría, cambia qué es de costo variable.
        movido = documento.replace(" De costo variable: usan la API de\n  Gemini.", "").replace(
            "`canva-template-autofill-setup` ❓.", "`canva-template-autofill-setup` ❓. De costo variable: prueba.")
        self.assertNotIn("De costo variable: usan", movido)
        doc.write_text(movido)
        self.assertEqual(self.ejecutar_json(sin_topes, copia).returncode, 0)
        r = self.ejecutar_json({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA}, copia)
        self.assertEqual(r.returncode, 2)
        self.assertIn("lleva la línea «modo: manual»", r.stderr)
        # Sin ninguna marca, todo encargo se rechaza; una tarea que no es encargo pasa.
        doc.write_text(documento.replace("De costo variable:", "Usan la API de Gemini:"))
        r = self.ejecutar_json(ENCARGO, copia)
        self.assertEqual(r.returncode, 2)
        self.assertIn("qué categoría es «De costo variable»", r.stderr)
        self.assertEqual(self.ejecutar_json(TAREA, copia).returncode, 0)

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
