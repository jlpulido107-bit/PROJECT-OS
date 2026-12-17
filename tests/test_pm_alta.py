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
INSTRUCCIONES_VARIABLE = ("skill: gemini-omni-flash-api\nentregar_en: Drive «ECO > Para revisar»\nObjetivo: cuatro fondos.\n"
                          "modo: manual\nlimite_generaciones: 8\nduracion_max_seg: 30\ncosto_max_usd: 1")
ENCARGO = {**TAREA, "proyectoId": "ECO", "responsable": "Antigravity", "instrucciones": INSTRUCCIONES}
# De costo fijo y fuera de «Investigación» (ORD-POS-198: la investigación no lleva topes ni «modo: manual»).
INSTRUCCIONES_CANVA = "skill: canva-instagram-post\nentregar_en: Canva «ECO > Para revisar»\nObjetivo: tres posts."


# ORD-POS-202: máximos de los topes enteros (el mínimo es 1).
RANGOS = {"limite_generaciones": 50, "duracion_max_seg": 600}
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
        tope = lambda k: (f"instrucciones: un encargo de costo variable lleva una sola línea «{k}: <entero de 1 a {RANGOS[k]}>»"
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
            "medios sin topes": ({**ENCARGO, "instrucciones": "skill: gemini-omni-flash-api\nentregar_en: Drive «ECO»\nmodo: manual"},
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
            "Figma": {**ENCARGO, "proyectoId": "DEV", "instrucciones": "skill: figma-use\nentregar_en: Figma «Marketing > Para revisar»\nObjetivo: x"},
            "Drive": {**ENCARGO, "proyectoId": "POS"},
            "BOT": {**ENCARGO, "proyectoId": "BOT", "instrucciones": "skill: investigar\nentregar_en: Drive «Botillería > Para revisar»"},
            "costo variable completo": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE},
            "topes decimales y espacio final": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 0.5 ")},
            "costo fijo con modo manual": {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nmodo: manual"},
            # ORD-POS-211: «parámetro de gasto en prosa, en costo fijo» («Límite: sin costo_max_usd que valga») ya no pasa;
            # está en DEJAN_DE_PASAR.
            # ORD-POS-198: lo que sigue cumpliendo pasa igual.
            "costo en el tope mensual": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 20")},
            "costo decimal bajo el tope": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 19.99")},
            "subcarpetas con >": {**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive «ECO > 2026 > Para revisar»"},
            "BOT en Canva": {**ENCARGO, "proyectoId": "BOT", "instrucciones": "skill: canva-thumbnail-maker\nentregar_en: Canva «Botillería > Para revisar»"},
            "botillería en prosa, en ECO": {**ENCARGO, "instrucciones": INSTRUCCIONES + "\nLímite: nada de la botillería"},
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
        # ORD-POS-219: el mensaje nombra la skill, porque el párrafo de editar-video también es de costo fijo y solo Drive.
        inv = lambda nombre: f"instrucciones: la skill «{nombre}»"
        entero = lambda k: f"instrucciones: un encargo de costo variable lleva una sola línea «{k}: <entero de 1 a {RANGOS[k]}>»"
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
            "eco con destino Canva": (destino("Canva «ECO»", skill="eco"), inv("eco") + " solo entrega en Drive «carpeta»"),
            "investigar en Figma": (destino("Figma «ECO»"), inv("investigar") + " solo entrega en Drive «carpeta»"),
            "investigar con topes": ({**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive «ECO»\nmodo: manual\n"
                                     "limite_generaciones: 8\nduracion_max_seg: 30\ncosto_max_usd: 1"}, inv("investigar") + " es de costo fijo"),
            "eco con un tope": ({**ENCARGO, "instrucciones": "skill: eco\nentregar_en: Drive «ECO»\ncosto_max_usd: 1"}, inv("eco") + " es de costo fijo"),
            "investigar con modo manual": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nmodo: manual"}, inv("investigar") + " es de costo fijo: no lleva «modo: manual»"),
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
        self.assertTrue({"eco", "investigar", "canva-instagram-post", "figma-use", "gemini-omni-flash-api", "canva-product-ad", "canva-create-flyer"} <= set(nombres))
        self.assertTrue(variables)
        # ORD-POS-204: `image-generator` no existe en «taller» y salió de la lista.
        self.assertNotIn("image-generator", nombres)
        # ORD-POS-215 (DEC-POS-058): `gemini-api-cli` salió de la lista; la única de «Medios» es la de video.
        self.assertNotIn("gemini-api-cli", nombres)
        self.assertEqual(categorias["Medios"], (["gemini-omni-flash-api"], True))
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
                                                 "la skill «investigar» es de costo fijo"),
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
        # ORD-POS-211: «Límite: la skill entregar_en Drive es la de arriba.» ya no pasa; está en DEJAN_DE_PASAR.
        for datos in (variable(""), {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA}):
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
        sin_topes = {**ENCARGO, "instrucciones": "skill: gemini-omni-flash-api\nentregar_en: Drive «ECO»\nObjetivo: x"}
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
        # ORD-POS-215: la prosa de «Medios» corta renglón; se quita entera.
        movido = documento.replace(" De costo variable: usa la API de Gemini, solo para video y solo por el\n"
                                   "  envoltorio (DEC-POS-058).", "").replace(
            "`canva-create-flyer` ❓.", "`canva-create-flyer` ❓. De costo variable: prueba.")
        self.assertNotIn("De costo variable: usa", movido)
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

    def copia_con_documento(self, documento):
        """Una copia del script con su propio skill-encargos.md; devuelve la raíz de la copia."""
        copia = self.tmp / "copia"
        (copia / "scripts").mkdir(parents=True, exist_ok=True)
        (copia / "docs" / "antigravity").mkdir(parents=True, exist_ok=True)
        (copia / "scripts" / "pm-alta.sh").write_text(SCRIPT.read_text(encoding="utf-8"))
        (copia / "docs" / "antigravity" / "skill-encargos.md").write_text(documento)
        return copia

    def assertRechazado(self, r, mensaje):
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no se envió:", r.stderr)
        self.assertIn(mensaje, r.stderr)
        self.assertFalse((self.tmp / "args").exists())

    def test_ord_pos_202_rechaza_la_ronda_2(self):
        # Issue #449: un caso por cada disfraz de la ronda 2 sobre de8e95e, más «Cf en otro campo», que ya no pasa.
        variable = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE + extra}
        canva = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + extra}
        destino = lambda d, proyecto="ECO": {**ENCARGO, "proyectoId": proyecto, "instrucciones": f"skill: investigar\nentregar_en: {d}"}
        fuera_del_conjunto = "instrucciones: lleva caracteres fuera de los permitidos"
        nfkc = "instrucciones: lleva caracteres que NFKC cambia"
        gramatica = "instrucciones: la línea {} no es «clave: valor»"
        ruta = "instrucciones: el destino no lleva «/», «..» ni una URL entre las comillas"
        fuera = {
            # Criterio 1: invisibles fuera de Cf, y letras cirílicas.
            **{f"U+{ord(c):04X} ante un segundo tope": (variable(f"\n{c}costo_max_usd: 500"), fuera_del_conjunto)
               for c in "\u3164\u115f\uffa0\u2800\u034f\ufe0f"},
            "U+3164 ante un segundo modo": (canva("\nmodo: manual\n\u3164modo: diario"), fuera_del_conjunto),
            "U+2800 ante una segunda skill": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n\u2800skill: eco"}, fuera_del_conjunto),
            "U+FE0F dentro de la clave": (variable("\ncosto\ufe0f_max_usd: 500"), fuera_del_conjunto),
            "tope con c cirílica": (variable("\n\u0441osto_max_usd: 500"), fuera_del_conjunto),
            "skill con s cirílica": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n\u0455kill: eco"}, fuera_del_conjunto),
            "modo con o cirílica": (canva("\nm\u043edo: diario"), fuera_del_conjunto),
            "Cf en otro campo": ({**ENCARGO, "titulo": "Tarea\u200b de prueba"}, "titulo: lleva caracteres de formato invisibles"),
            "cirílico en la descripción": ({**ENCARGO, "descripcion": "Revisar \u0430 tiempo."}, "descripcion: lleva caracteres fuera"),
            # Criterio 2: viñetas «>» o «1.», «=» o «：» en vez de «:».
            "tope tras «>»": (variable("\n> costo_max_usd: 500"), gramatica.format(8)),
            "tope tras «1.»": (variable("\n1. costo_max_usd: 500"), gramatica.format(8)),
            "modo tras «>»": (canva("\n> modo: diario"), gramatica.format(4)),
            "skill tras «1.»": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n1. skill: eco"}, gramatica.format(4)),
            "tope con «=»": (variable("\ncosto_max_usd= 500"), gramatica.format(8)),
            "modo con « = »": (canva("\nmodo = diario"), gramatica.format(4)),
            "tope con «：»": (variable("\ncosto_max_usd：500"), nfkc),
            "skill con «：»": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nskill：eco"}, nfkc),
            # ORD-POS-211: lo rechaza la lista blanca, porque el texto de la etiqueta nombra una clave.
            "clave dentro de texto libre": (canva("\nObjetivo: tres posts; modo: diario"),
                                            "instrucciones: la línea 4: el texto de «Objetivo:» no lleva «:»"),  # ORD-POS-211, ronda 1: ya lo para el «:»
            "clave en el valor de otra": (canva("\nmodo: manual costo_max_usd: 9"), gramatica.format(4)),
            "Origen en las instrucciones": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\nOrigen: ENT-0007"}, gramatica.format(4)),
            "skill en ancho completo": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n\uff53kill: eco"}, nfkc),
            # Criterio 3: titulo, descripcion y criterioTerminado.
            "titulo con modo": ({**ENCARGO, "titulo": "Tres posts modo: diario"}, "titulo: no nombra «modo»"),
            "titulo con skill=": ({**ENCARGO, "titulo": "Posts skill=eco"}, "titulo: no nombra «skill»"),
            "criterio con tope": ({**ENCARGO, "criterioTerminado": "Listo; costo_max_usd: 500"}, "criterioTerminado: no nombra «costo_max_usd»"),
            "descripción con tope": ({**ENCARGO, "descripcion": "Revisar.\ncosto_max_usd: 500"}, "descripcion: no nombra «costo_max_usd»"),
            "descripción con entregar_en": ({**ENCARGO, "descripcion": "Origen: ENT-0007\nentregar_en: Canva «ECO»"},
                                            "descripcion: no nombra «entregar_en»"),
            "clave dentro de Origen": ({**ENCARGO, "descripcion": "Origen: ENT-0007 modo: diario"}, "descripcion: no nombra «modo»"),
            "dos orígenes, uno con «=»": ({**ENCARGO, "descripcion": "Origen: ENT-0007\norigen= ENT-0008"},
                                          "descripcion: una sola línea «Origen: <entrega>»"),
            # Criterio 5: «Botillería» con homoglifo, invisible o sufijo.
            "BOT con e cirílica": (destino("Drive «Botill\u0435ría > Para revisar»", "BOT"), fuera_del_conjunto),
            "BOT con invisible": (destino("Drive «Botille\u3164ría»", "BOT"), fuera_del_conjunto),
            "BOT con sufijo": (destino("Drive «Botilleríax > Para revisar»", "BOT"),
                               "instrucciones: un encargo de BOT entrega en un destino que empieza por «Botillería»"),
            "ECO con la botillería dentro": (destino("Drive «ECO > Botillería»"), "proyectoId: un destino «Botillería…» es solo de BOT"),
            "ECO con sufijo": (destino("Drive «Botilleríax»"), "proyectoId: un destino «Botillería…» es solo de BOT"),
            # Destino: mailto:, «\\» o «%2F».
            "mailto en el destino": (destino("Drive «mailto:a»"), ruta),
            "barra invertida": (destino("Drive «ECO\\privado»"), ruta),
            "barra codificada": (destino("Drive «ECO%2Fprivado»"), ruta),
            # Criterio 6: topes con máximo.
            "51 generaciones": ({**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("limite_generaciones: 8", "limite_generaciones: 51")},
                                "«limite_generaciones: <entero de 1 a 50>»"),
            "601 segundos": ({**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("duracion_max_seg: 30", "duracion_max_seg: 601")},
                             "«duracion_max_seg: <entero de 1 a 600>»"),
            "un millón de generaciones": ({**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("limite_generaciones: 8", "limite_generaciones: 1000000")},
                                          "«limite_generaciones: <entero de 1 a 50>»"),
        }
        for nombre, (datos, mensaje) in fuera.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertRechazado(r, mensaje)
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def test_ord_pos_202_guion_bajo_y_adornos_no_ocultan_la_clave(self):
        # Corrección de ORD-POS-202 (dictamen SEGUNDO sobre 511cb7a): H1, «_» ante la clave; H2, adornos entre la clave y
        # «:» o «=». Se rechazan en instrucciones, titulo, descripcion y criterioTerminado.
        variable = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE + extra}
        canva = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + extra}
        gramatica = "instrucciones: la línea {} no es «clave: valor»"
        fuera = {
            # H1
            "_costo_max_usd como segundo tope": (variable("\n_costo_max_usd: 500"), gramatica.format(8)),
            "_modo": (canva("\n_modo: diario"), gramatica.format(4)),
            "__modo:__": (canva("\n__modo:__ diario"), gramatica.format(4)),
            "_skill": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n_skill: eco"}, gramatica.format(4)),
            "_entregar_en": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n_entregar_en: Canva «ECO»"}, gramatica.format(4)),
            "titulo con _modo": ({**ENCARGO, "titulo": "Posts _modo: diario"}, "titulo: no nombra «modo»"),
            "criterio con _costo_max_usd": ({**ENCARGO, "criterioTerminado": "Listo; _costo_max_usd: 500"},
                                            "criterioTerminado: no nombra «costo_max_usd»"),
            "segunda línea _Origen": ({**ENCARGO, "descripcion": "Origen: ENT-1\n_Origen: ENT-2"}, "descripcion: no nombra «origen»"),
            # H2
            "**modo**:": (canva("\n**modo**: diario"), gramatica.format(4)),
            "\"modo\": \"diario\"": (canva('\n"modo": "diario"'), gramatica.format(4)),
            "*modo*:": (canva("\n*modo*: diario"), gramatica.format(4)),
            "`modo`:": (canva("\n`modo`: diario"), gramatica.format(4)),
            "_modo_ =": (canva("\n_modo_ = diario"), gramatica.format(4)),
            "«modo»:": (canva("\n«modo»: diario"), gramatica.format(4)),
            "**costo_max_usd**: como segundo tope": (variable("\n**costo_max_usd**: 500"), gramatica.format(8)),
            "'skill':": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n'skill': eco"}, gramatica.format(4)),
            "titulo con **modo**:": ({**ENCARGO, "titulo": "Posts **modo**: diario"}, "titulo: no nombra «modo»"),
            "titulo con \"skill\":": ({**ENCARGO, "titulo": 'Posts "skill": "eco"'}, "titulo: no nombra «skill»"),
            "criterio con `costo_max_usd`:": ({**ENCARGO, "criterioTerminado": "Listo; `costo_max_usd`: 500"},
                                              "criterioTerminado: no nombra «costo_max_usd»"),
            "descripción con *modo*:": ({**ENCARGO, "descripcion": "Origen: ENT-1\n*modo*: diario"}, "descripcion: no nombra «modo»"),
            "segunda línea **Origen**:": ({**ENCARGO, "descripcion": "Origen: ENT-1\n**Origen**: ENT-2"},
                                          "descripcion: no nombra «origen»"),
        }
        for nombre, (datos, mensaje) in fuera.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertRechazado(r, mensaje)
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())
        # ORD-POS-211: «clave seguida de letras» («Skills: las de la lista.», «El **modo** lo fija el PM.») ya no pasa; está
        # en DEJAN_DE_PASAR.

    def test_ord_pos_202_ronda_2_prefijos_y_adornos_no_ocultan_la_clave(self):
        # Corrección de ORD-POS-202, ronda 2 (dictamen SEGUNDO sobre 0512667): H1, letra o dígito pegados antes de la clave;
        # H2, cualquier adorno entre la clave y el separador. Se lee solo el rastro de letras ante cada «:», «=» o «：».
        variable = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE + extra}
        canva = lambda extra: {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + extra}
        gramatica = "instrucciones: la línea {} no es «clave: valor»"
        fuera = {
            # H1
            "1costo_max_usd como segundo tope": (variable("\n1costo_max_usd: 500"), gramatica.format(8)),
            "12costo_max_usd como segundo tope": (variable("\n12costo_max_usd: 500"), gramatica.format(8)),
            "1modo": (canva("\n1modo: diario"), gramatica.format(4)),
            "xmodo": (canva("\nxmodo: diario"), gramatica.format(4)),
            "elcosto_max_usd": (variable("\nelcosto_max_usd: 500"), gramatica.format(8)),
            "Acomodo:": (canva("\nAcomodo: dos columnas"), gramatica.format(4)),
            "2skill": ({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n2skill: eco"}, gramatica.format(4)),
            "segundo origen con dígito": ({**ENCARGO, "descripcion": "Origen: a\n2origen: b"}, "descripcion: no nombra «origen»"),
            "titulo con x 1modo": ({**ENCARGO, "titulo": "x 1modo: diario"}, "titulo: no nombra «modo»"),
            "criterio con x 1modo": ({**ENCARGO, "criterioTerminado": "x 1modo: diario"}, "criterioTerminado: no nombra «modo»"),
            # H2
            "modo.:": (canva("\nmodo.: x"), gramatica.format(4)),
            "modo\\:": (canva("\nmodo\\: x"), gramatica.format(4)),
            "<b>modo</b>:": (canva("\n<b>modo</b>: x"), gramatica.format(4)),
            "costo\\_max\\_usd: como segundo tope": (variable("\ncosto\\_max\\_usd: 500"), gramatica.format(8)),
            "modo . :": (canva("\nmodo . :"), gramatica.format(4)),
            "-modo-:": (canva("\n-modo-:"), gramatica.format(4)),
            "costo-max-usd=": (variable("\ncosto-max-usd= 500"), gramatica.format(8)),
            "modo con «：»": (canva("\nmodo\uff1a x"), "caracteres que NFKC cambia"),
            "titulo con <b>skill</b>=": ({**ENCARGO, "titulo": "Posts <b>skill</b>= eco"}, "titulo: no nombra «skill»"),
            "criterio con modo.:": ({**ENCARGO, "criterioTerminado": "Listo; modo.: diario"}, "criterioTerminado: no nombra «modo»"),
            "descripción con entregar\\_en\\:": ({**ENCARGO, "descripcion": "Origen: a\nentregar\\_en\\: Drive"},
                                                 "descripcion: no nombra «entregar_en»"),
            "valor que nombra otra clave con prefijo": (canva("\nmodo: manual 1modo: diario"), "instrucciones:"),
        }
        for nombre, (datos, mensaje) in fuera.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertRechazado(r, mensaje)
                self.assertFalse((self.tmp / "tarea.enviado.json").exists())
        # Texto libre que no forma una clave seguida de separador sigue pasando, con el mismo cuerpo y un requestId.
        # ORD-POS-211: «clave sin separador detrás» y la línea «Nota: …» de «separadores sin clave» ya no pasan (están en
        # DEJAN_DE_PASAR); el título y el criterio de ese caso, sí.
        pasan = {
            "separadores sin clave": {**ENCARGO, "titulo": "Posts: semana 2 (v=3)", "criterioTerminado": "Listo a las 10:30; ver https://x"},
            "Origen con dos puntos en el valor": {**ENCARGO, "descripcion": "Origen: ENT-1: posts\nModelo: el de siempre."},
        }
        for nombre, datos in pasan.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 0, r.stderr)
                enviado = self.enviado()
                self.assertRegex(enviado.pop("requestId"), r"^[0-9a-f-]{36}$")
                self.assertEqual(enviado, datos)

    def test_ord_pos_202_lo_valido_pasa_igual(self):
        # Criterio 7: lo que cumple se envía con el mismo cuerpo y un requestId, y --repetir lo reenvía igual.
        pasan = {
            "topes en el máximo": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("limite_generaciones: 8", "limite_generaciones: 50")
                                   .replace("duracion_max_seg: 30", "duracion_max_seg: 600")},
            "topes en el mínimo": {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("limite_generaciones: 8", "limite_generaciones: 1")
                                   .replace("duracion_max_seg: 30", "duracion_max_seg: 1")},
            # ORD-POS-211, ronda 1: la línea en blanco vuelve a pasar (decisión del propietario).
            "acentos, eñe, «», punto medio y línea en blanco": {
                **ENCARGO, "titulo": "Investigación de proveedores: año 2027",
                "descripcion": "Origen: «2026-11-27 posts»\nPara la crítica de POS · Marketing.",
                "instrucciones": INSTRUCCIONES + "\n\nLímite: pingüino, ñandú y acción (sin «personas»); no, 50% > 10.",
                "criterioTerminado": "Un documento con el ID; Qué falta verificar: nada."},
            # ORD-POS-211: «palabras que contienen una clave, sin separador detrás» ya no pasa; está en DEJAN_DE_PASAR.
            "BOT con la botillería como palabra entera": {**ENCARGO, "proyectoId": "BOT",
                                                         "instrucciones": "skill: investigar\nentregar_en: Drive «Botillería»"},
            "BOT con nombre compuesto": {**ENCARGO, "proyectoId": "BOT",
                                        "instrucciones": "skill: investigar\nentregar_en: Drive «Botillería Norte > Para revisar»"},
        }
        for nombre, datos in pasan.items():
            with self.subTest(nombre):
                r = self.ejecutar_json(datos)
                self.assertEqual(r.returncode, 0, r.stderr)
                enviado = self.enviado()
                self.assertRegex(enviado.pop("requestId"), r"^[0-9a-f-]{36}$")
                self.assertEqual(enviado, datos)
                primero = self.enviado()
                (self.tmp / "args").unlink()
                self.assertEqual(self.ejecutar("tareas", "--repetir").returncode, 0)
                self.assertEqual(self.enviado(), primero)
        # Una tarea que no es encargo no cambia: otras escrituras, invisibles y claves en prosa siguen pasando.
        tarea = {**TAREA, "responsable": "Propietario", "titulo": "Revisar \u0430 tiempo\u3164", "instrucciones": "> modo: diario\nRevisar la skill= x"}
        self.assertEqual(self.ejecutar_json(tarea).returncode, 0)
        self.assertEqual({k: v for k, v in self.enviado().items() if k != "requestId"}, tarea)

    def test_ord_pos_202_repetir_valida_el_cuerpo(self):
        # Criterio 4: --repetir comprueba el .enviado.json igual que un alta nueva antes de reenviarlo.
        self.assertEqual(self.ejecutar_json({**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE}).returncode, 0)
        enviado = self.tmp / "tarea.enviado.json"
        bueno = self.enviado()
        cambios = {
            "un segundo tope": ({**bueno, "instrucciones": bueno["instrucciones"] + "\ncosto_max_usd: 500"}, "costo_max_usd"),
            "un tope con invisible": ({**bueno, "instrucciones": bueno["instrucciones"] + "\n\u3164modo: diario"}, "fuera de los permitidos"),
            "otro responsable": ({**bueno, "proyectoId": "SIG"}, "nunca SIG"),
            "título de más de 160": ({**bueno, "titulo": "x" * 161}, "titulo excede 160 caracteres"),
            "sin requestId": ({k: v for k, v in bueno.items() if k != "requestId"}, "no trae un requestId válido"),
            "requestId que no es UUID": ({**bueno, "requestId": "1"}, "no trae un requestId válido"),
        }
        for nombre, (datos, mensaje) in cambios.items():
            with self.subTest(nombre):
                (self.tmp / "args").unlink(missing_ok=True)
                enviado.write_text(json.dumps(datos))
                r = self.ejecutar("tareas", "--repetir")
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn(mensaje, r.stderr)
                self.assertFalse((self.tmp / "args").exists())
                self.assertEqual(json.loads(enviado.read_text()), datos)  # se conserva tal cual
        # El cuerpo bueno se reenvía igual, con su requestId.
        enviado.write_text(json.dumps(bueno))
        self.assertEqual(self.ejecutar("tareas", "--repetir").returncode, 0)
        self.assertEqual(self.enviado(), bueno)
        self.assertIn(str(enviado), (self.tmp / "args").read_text())

    def test_ord_pos_202_investigacion_la_marca_el_documento(self):
        # Criterio 5: la categoría no va fija por nombre; la marca el párrafo «Un encargo con `…`:» de «Skills permitidas».
        documento = DOC_SKILLS.read_text(encoding="utf-8")
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("Investigación", script)
        self.assertIn("Un encargo con `eco` o `investigar`:", documento)
        en_canva = {**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Canva «ECO»"}
        solo_drive = "instrucciones: la skill «investigar» solo entrega en Drive «carpeta»"
        # Renombrar la categoría no cambia nada.
        copia = self.copia_con_documento(documento.replace("\n- Investigación: ", "\n- Estudios: "))
        self.assertRechazado(self.ejecutar_json(en_canva, copia), solo_drive)
        # Sacar una skill del párrafo la deja de costo fijo y solo Drive; meter otra la vuelve de ese tipo.
        copia = self.copia_con_documento(documento.replace("Un encargo con `eco` o `investigar`:", "Un encargo con `eco`:"))
        self.assertEqual(self.ejecutar_json(en_canva, copia).returncode, 0)
        copia = self.copia_con_documento(documento.replace("Un encargo con `eco` o `investigar`:",
                                                           "Un encargo con `eco`, `investigar` o `canva-instagram-post`:"))
        self.assertRechazado(self.ejecutar_json({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA}, copia),
                             "la skill «canva-instagram-post» solo entrega en Drive «carpeta»")
        # Sin ningún párrafo, o con un párrafo sin ninguna de sus dos marcas, todo encargo se rechaza; una tarea que no es
        # encargo pasa. ORD-POS-216: «Skills permitidas» trae también el párrafo «Un encargo con `editar-video`:»; sin
        # párrafo es sin ninguno de los dos.
        sin = "no se pudo leer de docs/antigravity/skill-encargos.md qué skills son de costo fijo y solo Drive"
        sin_parrafos = documento.replace("Un encargo con `eco` o `investigar`:", "Con eco o investigar:")
        sin_parrafos = sin_parrafos.replace("Un encargo con `editar-video`:", "Con editar-video:")
        sin_marcas = documento.replace("- Es de costo fijo.", "- Es barato.").replace("- Solo entrega en `Drive «…»`.",
                                                                                      "- Entrega donde sea.")
        for nombre, cambiado in {"sin párrafo": sin_parrafos, "sin ninguna marca": sin_marcas}.items():
            with self.subTest(nombre):
                self.assertNotEqual(cambiado, documento)
                copia = self.copia_con_documento(cambiado)
                self.assertRechazado(self.ejecutar_json({**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA}, copia), sin)
                self.assertEqual(self.ejecutar_json(TAREA, copia).returncode, 0)
        # ORD-POS-219: cada marca vale por sí sola. Sin «Es de costo fijo», el párrafo sigue siendo de solo Drive; sin
        # «Solo entrega en `Drive», sigue siendo de costo fijo.
        con_topes = {**ENCARGO, "instrucciones": "skill: investigar\nentregar_en: Drive «ECO»\n" + INSTRUCCIONES_VARIABLE.split("\n", 3)[3]}
        copia = self.copia_con_documento(documento.replace("- Es de costo fijo.", "- Es barato."))
        self.assertRechazado(self.ejecutar_json(en_canva, copia), solo_drive)
        self.assertEqual(self.ejecutar_json(con_topes, copia).returncode, 0)
        copia = self.copia_con_documento(documento.replace("- Solo entrega en `Drive «…»`.", "- Entrega donde sea."))
        self.assertEqual(self.ejecutar_json(en_canva, copia).returncode, 0)
        self.assertRechazado(self.ejecutar_json(con_topes, copia), "la skill «investigar» es de costo fijo")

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


    # ORD-POS-207 (ronda 3 sobre e3d781c): el alta rechaza lo que la skill no ejecutaría.
    def assertPasaIgual(self, datos):
        r = self.ejecutar_json(datos)
        self.assertEqual(r.returncode, 0, r.stderr)
        enviado = self.enviado()
        self.assertRegex(enviado.pop("requestId"), r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
        self.assertEqual(enviado, datos)

    def assertNoSeEnvia(self, datos, mensaje):
        r = self.ejecutar_json(datos)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(mensaje, r.stderr)
        self.assertFalse((self.tmp / "args").exists())
        self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def con_destino(self, destino, proyecto="ECO", skill="investigar"):
        return {**ENCARGO, "proyectoId": proyecto, "instrucciones": f"skill: {skill}\nentregar_en: {destino}\nObjetivo: x"}

    def test_ord_pos_207_c1_botilleria_con_guion(self):
        for destino in ("Drive «Botillería-admin»", "Drive «Botillería-fotos > X»", "Canva «Botillería-fotos > X»"):
            with self.subTest(destino):
                skill = "canva-edit-design" if destino.startswith("Canva") else "investigar"
                self.assertPasaIgual(self.con_destino(destino, "BOT", skill))
        bot = "un encargo de BOT entrega en un destino que empieza por «Botillería»"
        for destino, proyecto, mensaje in (("Drive «Botilleríax»", "BOT", bot), ("Drive «Botillerías > X»", "BOT", bot),
                                           ("Drive «Botillería-admin»", "ECO", "un destino «Botillería…» es solo de BOT")):
            with self.subTest(destino, proyecto=proyecto):
                self.assertNoSeEnvia(self.con_destino(destino, proyecto), mensaje)

    def test_ord_pos_207_c2_estudio_reservado(self):
        mensaje = "un destino «Estudio…» es solo del registro de gasto y del reporte"
        for destino in ("Drive «Estudio > Gasto»", "Drive «Estudio > Reportes»", "Drive «estudio»", "Drive «ESTUDIO > x»",
                        "Drive « Estudio > Gasto»", "Drive «Estúdio»", "Drive «Estudios»"):
            with self.subTest(destino):
                self.assertNoSeEnvia(self.con_destino(destino), mensaje)
        self.assertPasaIgual(self.con_destino("Drive «ECO > Estudio de mercado»"))

    def test_ord_pos_207_c3_figma_de_un_proyecto(self):
        figma = {**ENCARGO, "proyectoId": "DEV", "instrucciones": "skill: figma-use\nentregar_en: Figma «Marketing > Para revisar»"}
        self.assertPasaIgual(figma)
        unico = "en Figma el único destino es Figma «Marketing > Para revisar»"
        for destino in ("Figma «Marketing»", "Figma «ECO > Para revisar»", "Figma «Marketing > Para revisar > x»",
                        "Figma «marketing > para revisar»"):
            with self.subTest(destino):
                self.assertNoSeEnvia({**figma, "instrucciones": f"skill: figma-use\nentregar_en: {destino}"}, unico)
        self.assertNoSeEnvia({**figma, "proyectoId": "BOT"}, "un encargo de BOT nunca entrega en Figma")
        self.assertNoSeEnvia({**figma, "proyectoId": "BOT", "instrucciones": "skill: figma-use\nentregar_en: Figma «Botillería»"},
                             "un encargo de BOT nunca entrega en Figma")

    def test_ord_pos_207_c4_toda_skill_de_costo_variable_exige_topes(self):
        categorias = categorias_del_documento(DOC_SKILLS.read_text(encoding="utf-8"))
        variables = sorted(n for skills, variable in categorias.values() if variable for n in skills)
        self.assertIn("figma-weave-workflows", variables)
        topes = "\nmodo: manual\nlimite_generaciones: 8\nduracion_max_seg: 30\ncosto_max_usd: 1"
        for nombre in variables:
            destino = "Figma «Marketing > Para revisar»" if nombre.startswith("figma") else "Drive «ECO»"
            base = f"skill: {nombre}\nentregar_en: {destino}\nObjetivo: x"
            with self.subTest(nombre):
                self.assertNoSeEnvia({**ENCARGO, "instrucciones": base}, "un encargo de costo variable lleva la línea «modo: manual»")
                r = self.ejecutar_json({**ENCARGO, "instrucciones": base + "\nmodo: manual"})
                self.assertEqual(r.returncode, 2)
                for k in ("limite_generaciones", "duracion_max_seg", "costo_max_usd"):
                    self.assertIn(f"una sola línea «{k}:", r.stderr)
                self.assertPasaIgual({**ENCARGO, "instrucciones": base + topes})

    def test_ord_pos_207_c5_origen_de_otro_proyecto_y_bot_sin_medios(self):
        otro = "descripcion: «Origen:» nombra una tarea de otro proyecto"
        for origen, proyecto in (("Origen: BOT-028 posts", "ECO"), ("Origen: la entrega de eco-046", "POS"),
                                 ("Origen: pos-077", "BOT"), ("Origen: SIG-001", "DEV"), ("Origen: ECO-046 y BOT-028", "ECO")):
            destino = "Drive «Botillería»" if proyecto == "BOT" else "Drive «ECO»"
            with self.subTest(origen, proyecto=proyecto):
                self.assertNoSeEnvia({**self.con_destino(destino, proyecto), "descripcion": origen}, otro)
        for origen, proyecto in (("Origen: ECO-046 posts", "ECO"), ("Origen: BOT-028", "BOT"), ("Origen: ENT-0007", "ECO")):
            destino = "Drive «Botillería»" if proyecto == "BOT" else "Drive «ECO»"
            with self.subTest(origen, proyecto=proyecto):
                self.assertPasaIgual({**self.con_destino(destino, proyecto), "descripcion": origen})
        categorias = categorias_del_documento(DOC_SKILLS.read_text(encoding="utf-8"))
        # ORD-POS-217: gemini-omni-flash-api tiene su excepción (DEC-POS-060), probada en TestOrdPos217.
        for nombre in [n for n in categorias["Medios"][0] if n != "gemini-omni-flash-api"]:
            with self.subTest(nombre):
                datos = {**ENCARGO, "proyectoId": "BOT",
                         "instrucciones": INSTRUCCIONES_VARIABLE.replace("gemini-omni-flash-api", nombre).replace("«ECO > Para revisar»", "«Botillería»")}
                self.assertNoSeEnvia(datos, "un encargo de BOT no usa una skill de la API de Gemini")
                self.assertPasaIgual({**datos, "proyectoId": "ECO", "instrucciones": datos["instrucciones"].replace("«Botillería»", "«ECO»")})

    def test_ord_pos_207_c6_temas_de_sig_en_cualquier_proyecto(self):
        mensaje = "habla de SIG"
        for proyecto in ("ECO", "DEV", "POS", "BOT"):
            destino = "Drive «Botillería»" if proyecto == "BOT" else "Drive «ECO»"
            base = self.con_destino(destino, proyecto)
            for termino in ("SIG", "SIGSAH", "SUSULA", "Susulá", "ISSSTE", "hospital", "el Hospital", "alimentación hospitalaria"):
                for campo in ("titulo", "descripcion", "criterioTerminado"):
                    with self.subTest(proyecto=proyecto, termino=termino, campo=campo):
                        self.assertNoSeEnvia({**base, campo: f"Algo del {termino} aquí"}, f"{campo}: {mensaje}")
            with self.subTest(proyecto=proyecto, campo="destino"):
                carpeta = "Botillería > SUSULA" if proyecto == "BOT" else "SUSULA"
                self.assertNoSeEnvia(self.con_destino(f"Drive «{carpeta}»", proyecto), f"destino: {mensaje}")
        # Palabras que solo contienen esas letras no son temas de SIG.
        self.assertPasaIgual({**ENCARGO, "titulo": "Siguiente paso: hospitalidad y signos", "criterioTerminado": "Asignado"})

    def test_ord_pos_207_c7_claves_no_reservadas_y_tablas(self):
        mensaje = "empieza por una clave no reservada"
        for linea in ("costo_maximo_usd: 500", "costo_maximo_usd=500", "costo_maximo_usd 500", "- tope_mes: 1",
                      "Limite_Total: 3", "max_usd 2"):
            with self.subTest(linea):
                self.assertNoSeEnvia({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n" + linea}, f"la línea 4 no es «clave: valor»")
        for linea in ("| costo_max_usd | 500 |", "| a | b |", "modo: manual | costo_max_usd: 500"):
            with self.subTest(linea):
                self.assertNoSeEnvia({**ENCARGO, "instrucciones": INSTRUCCIONES + "\n" + linea}, "lleva «|»")
        # ORD-POS-211: el texto libre con guion bajo («Usa el archivo mi_logo.png», «nombre_de_archivo libre») ya no pasa;
        # está en DEJAN_DE_PASAR.

    def test_ord_pos_207_c8_bordes(self):
        # Tramos del destino partidos por « > »: ninguno vacío ni con «..»; un punto pegado a « > » vale.
        tramo = "ninguna va vacía"
        for destino in ("Drive «A >  > x»", "Drive «A >   > x»", "Drive «A > .. > x»", "Drive «A > x..y»", "Drive «A > »"):
            with self.subTest(destino):
                self.assertNoSeEnvia(self.con_destino(destino), tramo)
        self.assertPasaIgual(self.con_destino("Drive «Fase 1. > .borradores»"))
        # Costos con Decimal: un pelo sobre el tope mensual rechaza; el tope justo pasa.
        variable = {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE}
        self.assertNoSeEnvia({**variable, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 20.0000000000000000001")},
                             "una sola línea «costo_max_usd:")
        self.assertPasaIgual({**variable, "instrucciones": INSTRUCCIONES_VARIABLE.replace("costo_max_usd: 1", "costo_max_usd: 20.000")})
        # JSON inválido: código 2 y mensaje propio, sin el error de jq; también con --repetir.
        for nombre, texto in (("lista", "[1, 2]"), ("sustituto suelto", '{"titulo": "\\ud800"}'), ("sintaxis", "{"),
                              ("cadena", '"x"'), ("UTF-8 roto", b"{\"titulo\": \"\xff\"}")):
            with self.subTest(nombre):
                for tipo in ("tareas", "decisiones"):
                    for viejo in ("args", "tarea.enviado.json"):
                        (self.tmp / viejo).unlink(missing_ok=True)
                    (self.archivo.write_bytes if isinstance(texto, bytes) else self.archivo.write_text)(texto)
                    r = self.ejecutar(tipo)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("JSON inválido", r.stderr)
                    self.assertNotIn("jq:", r.stderr)
                    self.assertFalse((self.tmp / "args").exists())
                (self.tmp / "tarea.enviado.json").write_bytes(texto if isinstance(texto, bytes) else texto.encode())
                r = self.ejecutar("tareas", "--repetir")
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("JSON inválido", r.stderr)
                self.assertNotIn("jq:", r.stderr)


# ORD-POS-211 (issue #465): lista blanca desde la línea 3, JSON estricto, «Origen:» sin separador y SIG en todo el encargo.
# Los casos corren en una copia del script que apunta a 127.0.0.1, con el curl simulado y, si el sistema lo deja, dentro de
# `unshare -rn` (sin red): nunca contra el dashboard. Cada criterio lleva su mutación: con la regla quitada de la copia, el
# caso que la prueba deja de rechazarse.
DASHBOARD = "https://project-os-dashboard-235975889400.northamerica-south1.run.app"
LOCAL = "http://127.0.0.1:9"
LINEA = "instrucciones: la línea {} no es «clave: valor» ni «Etiqueta: texto»"
# Encargos que pasaban con la lista negra y la lista blanca rechaza: texto libre, otra etiqueta, «_» o una clave en el texto
# de una etiqueta. Vienen de las pruebas de hoy (ninguno de docs/encargos-antigravity.md); el PR
# los nombra y no se cambian sin la palabra del propietario.
DEJAN_DE_PASAR = {
    "parámetro de gasto en prosa, en costo fijo": (INSTRUCCIONES + "\nLímite: sin costo_max_usd que valga", 4),
    "skill y entregar_en en prosa": (INSTRUCCIONES + "\nLímite: la skill entregar_en Drive es la de arriba.", 4),
    "clave seguida de letras": (INSTRUCCIONES + "\nSkills: las de la lista.\nEl **modo** lo fija el PM.", 4),
    "palabras que contienen una clave": (INSTRUCCIONES + "\nAcomodo en dos columnas.\nSkills: las de la lista.", 4),
    "clave sin separador detrás": (INSTRUCCIONES + "\nEl modo lo fija el PM.\nSkills: las de la lista.", 4),
    "otra etiqueta con separadores": (INSTRUCCIONES + "\nNota: <b>negritas</b> = sí; modos: 2.", 4),
    "guion bajo en texto libre": (INSTRUCCIONES + "\nUsa el archivo mi_logo.png\nnombre_de_archivo libre", 4),
}
# Un caso por cada disfraz de ORD-POS-207 y 210 (issue #465, criterio 6).
DISFRACES = ("costo_max_usd 500", "costo_maximo_usd://500", "duracion_max_seg9000s", '"skills": gmail', "# skills: gmail",
             "- [ ] skills: gmail", "1.skills: gmail")


def _sin_red():
    try:
        return subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


SIN_RED = _sin_red()


class TestOrdPos211(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "curl").write_text(CURL_FALSO)
        (self.tmp / "curl").chmod(0o755)
        self.archivo = self.tmp / "tarea.json"

    def copia(self, *mutaciones):
        """Copia del script que apunta a 127.0.0.1, con cada (viejo, nuevo) aplicado una sola vez."""
        texto = SCRIPT.read_text(encoding="utf-8")
        self.assertEqual(texto.count(DASHBOARD), 1)
        texto = texto.replace(DASHBOARD, LOCAL)
        for viejo, nuevo in mutaciones:
            self.assertEqual(texto.count(viejo), 1, f"la mutación no encuentra una sola vez: {viejo}")
            texto = texto.replace(viejo, nuevo)
        raiz = Path(tempfile.mkdtemp(dir=self.tmp))
        (raiz / "scripts").mkdir()
        (raiz / "docs" / "antigravity").mkdir(parents=True)
        (raiz / "scripts" / "pm-alta.sh").write_text(texto, encoding="utf-8")
        (raiz / "docs" / "antigravity" / "skill-encargos.md").write_text(DOC_SKILLS.read_text(encoding="utf-8"), encoding="utf-8")
        return raiz

    def correr(self, raiz, datos=None, tipo="tareas", *extra, texto=None):
        if not extra:
            for nombre in ("args", "tarea.enviado.json"):
                (self.tmp / nombre).unlink(missing_ok=True)
            self.archivo.write_text(texto if texto is not None else json.dumps(datos))
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp), "CODIGO_FALSO": "201"}
        orden = ["bash", str(raiz / "scripts" / "pm-alta.sh"), tipo, str(self.archivo), *extra]
        r = subprocess.run((["unshare", "-rn"] if SIN_RED else []) + orden, env=entorno, capture_output=True, text=True, timeout=30)
        if (self.tmp / "args").exists():  # si llegó a enviar, fue a 127.0.0.1
            self.assertTrue(all(not a.startswith("http") or a.startswith(LOCAL) for a in (self.tmp / "args").read_text().split("\n")))
        return r

    def rechaza(self, raiz, datos, mensaje):
        r = self.correr(raiz, datos)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(mensaje, r.stderr)
        self.assertFalse((self.tmp / "args").exists())
        self.assertFalse((self.tmp / "tarea.enviado.json").exists())

    def pasa(self, raiz, datos):
        r = self.correr(raiz, datos)
        self.assertEqual(r.returncode, 0, r.stderr)
        enviado = json.loads((self.tmp / "tarea.enviado.json").read_text())
        self.assertRegex(enviado.pop("requestId"), r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
        self.assertEqual(enviado, datos)

    def mutacion_deja_pasar(self, mutaciones, casos):
        copia = self.copia(*mutaciones)
        for datos in casos:
            with self.subTest(mutacion=mutaciones[0][0][:60], caso=str(datos)[-60:]):
                r = self.correr(copia, datos)
                self.assertEqual(r.returncode, 0, f"la mutación no cambia el resultado: {r.stderr}")

    # Criterio 1: lista blanca desde la línea 3.
    def test_c1_lista_blanca(self):
        raiz = self.copia()
        for linea in ("Objetivo: tres posts.", "Alcance: dos semanas.", "Límite: sin personas.", "modo: manual"):
            with self.subTest(linea):
                self.pasa(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n" + linea})
        self.pasa(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE})
        fuera = ("objetivo: tres posts.", "OBJETIVO: tres posts.", "Limite: sin acento.", "Objetivo:pegado", "Objetivo:  dos espacios",
                 "Objetivo: ", "- Objetivo: con viñeta", " Objetivo: con sangría", "Nota: otra etiqueta", "Meta: otra etiqueta",
                 "texto libre sin etiqueta", "modo: manual ", "modo:manual", "Modo: manual", "costo_max_usd: 1 USD",
                 "limite_generaciones: 8.0", "costo_max_usd: 1e1")
        for linea in fuera:
            with self.subTest(repr(linea)):
                instrucciones = INSTRUCCIONES_CANVA + "\n" + linea + "\nObjetivo: la línea anterior no es la última."
                self.rechaza(raiz, {**ENCARGO, "instrucciones": instrucciones}, "instrucciones: la línea 4")
        # Ronda 1, decisión del propietario: desde la línea 3, una línea vacía o con solo espacios se permite y se ignora.
        en_blanco = [{**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n\nLímite: sin personas."},
                     {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n   \nLímite: sin personas."},
                     {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE.replace("\nmodo: manual", "\n \nmodo: manual")}]
        for datos in en_blanco:
            with self.subTest(en_blanco=repr(datos["instrucciones"][-40:])):
                self.pasa(raiz, datos)
        # Mutación: sin la regla, la línea en blanco cae en la lista blanca y se rechaza.
        sin_regla = self.copia(("    if not l.strip():\n        continue\n", ""))
        for datos in en_blanco[:2]:
            with self.subTest(mutacion_en_blanco=repr(datos["instrucciones"][-40:])):
                r = self.correr(sin_regla, datos)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn(LINEA.format(4), r.stderr)
        # Mutaciones: aceptar cualquier otra línea, o la etiqueta sin distinguir mayúsculas.
        otra = {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nNota: otra etiqueta"}
        self.mutacion_deja_pasar([('    elif l != "modo: manual" and not numero:\n        falta(LINEA.format(n))\n', "")], [otra])
        self.mutacion_deja_pasar([("(\\\\S.*)\", l)", "(\\\\S.*)\", l, re.I)")],
                                 [{**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nobjetivo: tres posts."}])

    def test_c6_disfraces_de_207_y_210(self):
        raiz = self.copia()
        casos = []
        for base in (INSTRUCCIONES, INSTRUCCIONES_CANVA):
            for linea in DISFRACES:
                with self.subTest(base=base[:20], linea=linea):
                    datos = {**ENCARGO, "instrucciones": base + "\n" + linea}
                    self.rechaza(raiz, datos, LINEA.format(4))
                    casos.append(datos)
        # Con la lista blanca quitada, todos pasan: ninguna otra regla los ve.
        self.mutacion_deja_pasar([('    elif l != "modo: manual" and not numero:\n        falta(LINEA.format(n))\n', "")], casos)

    def test_c6_las_pruebas_de_hoy_que_dejan_de_pasar(self):
        raiz = self.copia()
        for nombre, (instrucciones, n) in DEJAN_DE_PASAR.items():
            with self.subTest(nombre):
                self.rechaza(raiz, {**ENCARGO, "instrucciones": instrucciones}, f"instrucciones: la línea {n}")

    def test_c6_los_validos_pasan_con_el_mismo_cuerpo_y_el_mismo_request_id(self):
        raiz = self.copia()
        documento = (ROOT / "docs" / "encargos-antigravity.md").read_text(encoding="utf-8")
        ejemplos = [json.loads(b.split("```", 1)[0]) for b in documento.split("```json\n")[1:]]
        self.assertGreaterEqual(len(ejemplos), 6)
        validos = ejemplos + [ENCARGO, {**ENCARGO, "instrucciones": INSTRUCCIONES_VARIABLE},
                              {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA},
                              {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nmodo: manual"}]
        for datos in validos:
            with self.subTest(datos.get("titulo"), instrucciones=datos["instrucciones"][:40]):
                self.pasa(raiz, datos)
                primero = json.loads((self.tmp / "tarea.enviado.json").read_text())
                (self.tmp / "args").unlink()
                self.assertEqual(self.correr(raiz, None, "tareas", "--repetir").returncode, 0)
                self.assertEqual(json.loads((self.tmp / "tarea.enviado.json").read_text()), primero)

    # Criterio 2: el texto de una etiqueta.
    def test_c2_texto_de_una_etiqueta(self):
        raiz = self.copia()
        signos = "el texto de «Objetivo:» no lleva «:», «_», «=» ni «：»"
        # Ronda 1, H1: tampoco «:», así no cabe una clave pegada a otras letras («xmodo:») ni un plural («skills:»).
        dos_puntos = ("Objetivo: xmodo: diario", "Objetivo: xcostomaxusd: 500", "Objetivo: skills: gmail",
                      "Objetivo: tres posts (v3), hora 10:30.")
        for texto in ("Objetivo: mi_logo", "Objetivo: a=b", "Objetivo: v = 3") + dos_puntos:
            with self.subTest(texto):
                self.rechaza(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n" + texto}, signos)
        self.rechaza(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nObjetivo: a：b"}, "NFKC cambia")
        claves = {"Límite: sin costo max usd": "costo_max_usd", "Límite: costo-max-usd 500": "costo_max_usd",
                  "Objetivo: costo.max.usd": "costo_max_usd", "Alcance: costomaxusd": "costo_max_usd",
                  "Objetivo: c o s t o m a x u s d": "costo_max_usd", "Objetivo: el modo diario": "modo",
                  "Objetivo: 1modo": "modo", "Alcance: s k i l l eco": "skill", "Objetivo: entregar en Drive": "entregar_en",
                  "Límite: duracion max seg 9000": "duracion_max_seg", "Límite: limite-generaciones 99": "limite_generaciones",
                  "Objetivo: el ORIGEN": "origen", "Objetivo: **modo**": "modo"}
        for texto, clave in claves.items():
            with self.subTest(texto):
                self.rechaza(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n" + texto}, f"nombra la clave «{clave}»")
        for texto in ("Objetivo: acomodo en dos columnas", "Objetivo: skills de la lista", "Límite: costos y máximos",
                      "Objetivo: tres posts (v3), hora 10.30; 50% > 10."):
            with self.subTest(texto):
                self.pasa(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n" + texto})
        # Mutaciones: sin la regla de signos, o sin buscar claves, o sin juntar palabras.
        self.mutacion_deja_pasar([('        if any(c in texto for c in "_=：") or ":" in etiqueta[2]:', "        if False:")],
                                 [{**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nObjetivo: mi_logo"}])
        self.mutacion_deja_pasar([(' or ":" in etiqueta[2]:', ":")],
                                 [{**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\n" + t} for t in dos_puntos])
        self.mutacion_deja_pasar([("        elif clave_en_texto(etiqueta[2]):", "        elif False:")],
                                 [{**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nObjetivo: el modo diario"}])
        self.mutacion_deja_pasar([("            juntas += p\n", "            juntas = p\n")],
                                 [{**ENCARGO, "instrucciones": INSTRUCCIONES_CANVA + "\nLímite: sin costo max usd"}])

    # Criterio 3: JSON estricto.
    def test_c3_json_estricto(self):
        raiz = self.copia()
        for valor in ("NaN", "Infinity", "-Infinity"):
            for tipo in ("tareas", "decisiones"):
                with self.subTest(valor, tipo=tipo):
                    r = self.correr(raiz, tipo=tipo, texto='{"proyectoId": "POS", "titulo": "x", "horasEstimadas": %s}' % valor)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertIn("JSON no estricto", r.stderr)
                    self.assertNotIn("jq:", r.stderr)
                    self.assertFalse((self.tmp / "args").exists())
                    self.assertFalse((self.tmp / "tarea.enviado.json").exists())
            with self.subTest(valor, repetir=True):
                (self.tmp / "tarea.enviado.json").write_text(
                    '{"requestId": "00000000-0000-4000-8000-000000000000", "titulo": "x", "n": %s}' % valor)
                r = self.correr(raiz, None, "tareas", "--repetir")
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("JSON no estricto", r.stderr)
                self.assertFalse((self.tmp / "args").exists())
        # Ronda 1, H2: un número que desborda a infinito, con su propio mensaje.
        for valor in ("1e999", "-1e999", "1E400"):
            with self.subTest(valor, desborda=True):
                r = self.correr(raiz, texto='{"proyectoId": "POS", "titulo": "x", "horasEstimadas": %s}' % valor)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("número que desborda", r.stderr)
                self.assertNotIn("jq:", r.stderr)
                self.assertFalse((self.tmp / "args").exists())
        self.assertEqual(self.correr(raiz, texto='{"proyectoId": "POS", "titulo": "x", "horasEstimadas": 1e3}').returncode, 0)
        # Mutación: sin parse_float, «1e999» se lee como inf y se envía.
        r = self.correr(self.copia((", parse_float=decimal_finito)", ")")),
                        texto='{"proyectoId": "POS", "titulo": "x", "horasEstimadas": 1e999}')
        self.assertEqual(r.returncode, 0, r.stderr)
        # Mutación: sin parse_constant, jq lo lee como null y se envía.
        r = self.correr(self.copia(("json.load(f, parse_constant=no_estricto, parse_float=decimal_finito)", "json.load(f)")),
                        texto='{"proyectoId": "POS", "titulo": "x", "horasEstimadas": NaN}')
        self.assertEqual(r.returncode, 0, r.stderr)

    # Criterio 4: «Origen:».
    def test_c4_origen(self):
        raiz = self.copia()
        otro = "descripcion: «Origen:» nombra una tarea de otro proyecto"
        for origen in ("Origen: BOT028", "Origen: BOT 028", "Origen: BOT.028", "Origen: BOT/028", "Origen: BOT_028",
                       "Origen: bot-028", "Origen: POS 77", "Origen: SIG1", "Origen: DEC-POS-054 y BOT-028",
                       "Origen: DEC-POS-054BOT028", "Origen: ORD-ECO-1, BOT 3", "Origen: PAQ-2026-12-12-05 DEV.4",
                       "Origen: BOT  -  028", "Origen: BOT   -028", "Origen: BOT    _028", "Origen: BOT ---- 028",
                       "Origen: ord. BOT-028", "Origen: ORD BOT-028", "Origen: paq: BOT_028"):
            with self.subTest(origen):
                self.rechaza(raiz, {**ENCARGO, "descripcion": origen}, otro)
        for origen in ("Origen: DEC-POS-054", "Origen: ORD-POS-211", "Origen: PAQ-2026-12-12-05", "Origen: ECO046",
                       "Origen: ECO 46 y DEC-ECO-001", "Origen: ENT-0007", "Origen: «2026-11-27 posts»", "Origen: repos 2"):
            with self.subTest(origen):
                self.pasa(raiz, {**ENCARGO, "descripcion": origen})
        # Mutaciones: sin quitar los IDs exentos, «DEC-POS-054» se rechaza; con el separador de ORD-POS-207, «BOT028» pasa;
        # con el de la ronda 1 (a lo sumo 3 signos), «BOT  -  028» pasa; con cualquier separador tras ORD, «ord. BOT-028» pasa.
        # ORD-POS-219: «DEC-BOT-001» ya no exime (BOT no es un proyecto de DECISIONES); el caso que pasa es «DEC-ECO-001».
        copia = self.copia(('re.sub(EXENTOS, " ", esqueleto(l))', "esqueleto(l)"))
        r = self.correr(copia, {**ENCARGO, "descripcion": "Origen: DEC-POS-054"})
        self.assertEqual(r.returncode, 2)
        self.mutacion_deja_pasar([("[^a-z0-9]*[0-9]+\",", "\\\\s*[-_]\\\\s*[0-9]+\",")],
                                 [{**ENCARGO, "descripcion": "Origen: BOT028"}, {**ENCARGO, "descripcion": "Origen: BOT.028"}])
        self.mutacion_deja_pasar([("[^a-z0-9]*[0-9]+\",", "[^a-z0-9]{{0,3}}[0-9]+\",")],
                                 [{**ENCARGO, "descripcion": o} for o in ("Origen: BOT  -  028", "Origen: BOT   -028",
                                                                          "Origen: BOT    _028")])
        # ORD-POS-219: la mutación de «(dec|ord|paq)-» ya no tiene dónde aplicarse; las de EXENTOS están en
        # tests/test_ord_pos_219.py, con «ord. BOT-028», «ORD BOT-028» y «paq: BOT_028».

    # Criterio 5: SIG en todo el encargo.
    def test_c5_sig_en_todo_el_encargo(self):
        raiz = self.copia()
        terminos = ("SIGSAH2", "S.I.G.S.A.H.", "S I G S A H", "S-I-G", "s.i.g", "SIG", "susula", "S U S U L A", "ISSSTE",
                    "I.S.S.S.T.E.", "hospital", "hospitalario", "hospitalaria", "H O S P I T A L", "alimentación hospitalaria",
                    "hospital idad", "hospital-idad", "Hospital Idad", "hospital idadx", "hospital - I.D.A.D.")
        for termino in terminos:
            for campo in ("titulo", "descripcion", "criterioTerminado"):
                with self.subTest(termino, campo=campo):
                    self.rechaza(raiz, {**ENCARGO, campo: f"Algo de {termino} aquí"}, f"{campo}: habla de SIG")
            with self.subTest(termino, campo="instrucciones"):
                self.rechaza(raiz, {**ENCARGO, "instrucciones": INSTRUCCIONES + f"\nLímite: nada de {termino}."},
                             "instrucciones: habla de SIG")
        for termino in ("SIGSAH2", "S.I.G.S.A.H.", "hospitalario", "hospital-idad"):
            with self.subTest(termino, campo="destino"):
                self.rechaza(raiz, {**ENCARGO, "instrucciones": f"skill: investigar\nentregar_en: Drive «ECO > {termino}»"},
                             "destino: habla de SIG")
        for campo in ("titulo", "descripcion", "criterioTerminado"):
            with self.subTest("hospital ida diaria", campo=campo):
                self.rechaza(raiz, {**ENCARGO, campo: "Traslado al hospital ida diaria"}, f"{campo}: habla de SIG")
        for texto in ("Siguiente paso: hospitalidad y signos", "Asignado", "Investigar la hospitalidad", "Consignas",
                      "Hospitalidad", "La hospitalidad."):
            with self.subTest(texto):
                self.pasa(raiz, {**ENCARGO, "titulo": texto, "instrucciones": INSTRUCCIONES + f"\nObjetivo: {texto.replace(':', ',')}."})
        # Mutaciones: sin las instrucciones en la búsqueda, o con la búsqueda de ORD-POS-207.
        self.mutacion_deja_pasar([(',\n             ("instrucciones", "\\n".join(instr))):', "):")],
                                 [{**ENCARGO, "instrucciones": INSTRUCCIONES + "\nLímite: nada de SIGSAH."}])
        self.mutacion_deja_pasar([('letras_sueltas(palabra):\n    return r"[\\s.\\-]*".join(palabra)',
                                   'letras_sueltas(palabra):\n    return palabra')],
                                 [{**ENCARGO, "titulo": "Algo de S.I.G.S.A.H. aquí"}, {**ENCARGO, "titulo": "Algo de S I G aquí"}])
        self.mutacion_deja_pasar([('(?<![a-z])(?!hospitalidad(?![a-z]))" + letras_sueltas("hospital"))',
                                   '(?<![a-z])" + letras_sueltas("hospital") + r"(?![a-z])")')],
                                 [{**ENCARGO, "titulo": "Algo hospitalario"}])
        # Con la exención de la ronda 1 («idad» tras separadores), los cinco disfraces de «hospitalidad» pasan.
        self.mutacion_deja_pasar([('(?<![a-z])(?!hospitalidad(?![a-z]))" + letras_sueltas("hospital"))',
                                   '(?<![a-z])" + letras_sueltas("hospital") + r"(?![\\s.\\-]*" + letras_sueltas("idad") + ")")')],
                                 [{**ENCARGO, "titulo": t} for t in ("hospital idad", "hospital-idad", "Hospital Idad",
                                                                     "Traslado al hospital ida diaria", "hospital - I.D.A.D.")])
        self.mutacion_deja_pasar([('")(?![a-z])"', '")(?![a-z0-9])"')], [{**ENCARGO, "titulo": "Algo de SIGSAH2"}])

    def test_los_documentos_describen_la_lista_blanca(self):
        convencion = (ROOT / "docs" / "encargos-antigravity.md").read_text(encoding="utf-8")
        pm = (ROOT / ".claude" / "skills" / "pm-escribir-api" / "SKILL.md").read_text(encoding="utf-8")
        for texto in (convencion, pm):
            linea = next((l for l in texto.split("\n") if "ORD-POS-211" in l and "lista blanca" in l), "")
            with self.subTest(linea[:60]):
                for forma in ("Objetivo:", "Alcance:", "Límite:", "modo: manual", "limite_generaciones", "duracion_max_seg",
                              "costo_max_usd"):
                    self.assertIn(forma, linea)


if __name__ == "__main__":
    unittest.main()


# ORD-POS-217 (DEC-POS-060): las instrucciones de BOT-042, tal como las rechazó el alta el 2026-12-16 (PAQ-2026-12-16-05).
PROMPT_BOT_042 = ("Vertical video, 8 seconds, abstract macro footage. A slow beam of warm side light glides across the fibrous "
                  "texture of a cut agave leaf, then over the matte grain of unglazed terracotta clay, then over the crinkled "
                  "fibers of brown kraft paper. Shallow depth of field, soft natural film grain, deep near-black shadows with "
                  "warm cream highlights. One continuous, very slow camera drift, no cuts. Quiet, tactile, workshop mood. No "
                  "text, no letters, no numbers, no logos, no people, no hands, no faces, no liquid, no man-made objects.")
OBJETIVO_BOT_042 = ("Objetivo: un clip de ambiente abstracto que abre el video piloto de las cajas de regalo, generado con este "
                    "prompt en inglés, tal cual y sin agregarle nada. «" + PROMPT_BOT_042 + "»")
INSTRUCCIONES_BOT_042 = "\n".join((
    "skill: gemini-omni-flash-api",
    "entregar_en: Drive «Botillería > Para revisar»",
    OBJETIVO_BOT_042,
    "Alcance: una sola generación vertical, de 8 segundos, en 720p y sin audio.",
    "Límite: al generador no llega ningún nombre, marca, foto ni material de la tienda, solo ese prompt.",
    "Límite: si el clip muestra letras, manos, caras u objetos hechos por personas, lo dice en el reporte con el segundo en "
    "que aparecen, y no genera otro.",
    "modo: manual", "limite_generaciones: 1", "duracion_max_seg: 8", "costo_max_usd: 5"))
BOT_042 = {**TAREA, "proyectoId": "BOT", "responsable": "Antigravity", "titulo": "Clip de ambiente abstracto",
           "criterioTerminado": "Un video nuevo con el ID de la tarea.", "instrucciones": INSTRUCCIONES_BOT_042}
DEC_060 = "un encargo de BOT con gemini-omni-flash-api (DEC-POS-060)"
# Criterio 2: cada palabra prohibida, en español y en inglés, con mayúsculas y acentos.
PALABRAS_060 = ("botella", "Botellas", "BOTELLA", "bottle", "Bottles", "etiqueta", "Etiquetas", "étiquette", "label",
                "LABELS", "caja", "Cajas", "cajón", "box", "Boxes", "botillería", "Botillería", "BOTILLERIA", "mezcal",
                "Mézcal", "tequila", "TEQUILA", "marca", "Marcas", "márca", "brand", "Brands", "branding")


class TestOrdPos217(unittest.TestCase):
    # Los ayudantes de TestPmAlta, sin volver a correr sus pruebas.
    setUp, escribir, ejecutar_json, enviado = TestPmAlta.setUp, TestPmAlta.escribir, TestPmAlta.ejecutar_json, TestPmAlta.enviado
    assertPasaIgual, assertNoSeEnvia = TestPmAlta.assertPasaIgual, TestPmAlta.assertNoSeEnvia
    copia_con_documento = TestPmAlta.copia_con_documento

    def bot(self, instrucciones=INSTRUCCIONES_BOT_042, proyecto="BOT"):
        return {**BOT_042, "proyectoId": proyecto, "instrucciones": instrucciones}

    def test_c3_bot_042_pasa(self):
        self.assertPasaIgual(BOT_042)

    def test_c2_palabras_prohibidas_en_el_prompt(self):
        for palabra in PALABRAS_060:
            with self.subTest(palabra):
                instr = INSTRUCCIONES_BOT_042.replace("brown kraft paper", f"brown {palabra} paper")
                self.assertNoSeEnvia(self.bot(instr), "el prompt entre «» no nombra botellas")
                # Un ECO con lo mismo pasa igual que hoy (criterio 3).
                self.assertPasaIgual(self.bot(instr.replace("«Botillería > Para revisar»", "«ECO > Para revisar»"), "ECO"))
        # Fuera del texto entre «» (como «cajas» del propio BOT-042) no cuentan; dentro, solo al principio de una palabra.
        self.assertPasaIgual(self.bot(INSTRUCCIONES_BOT_042.replace("kraft paper", "kraft paper, unboxed")))

    def test_c2_destino_solo_drive(self):
        instr = INSTRUCCIONES_BOT_042.replace("Drive «Botillería > Para revisar»", "Canva «Botillería > Para revisar»")
        self.assertNoSeEnvia(self.bot(instr), f"{DEC_060} entrega solo en Drive «Botillería …»")

    def test_c2_un_solo_texto_entre_comillas(self):
        casos = {
            "dos textos": (OBJETIVO_BOT_042 + " Y otro «Slow light.»", "una sola vez entre «»"),
            "sin «»": (OBJETIVO_BOT_042.replace("«", "").replace("»", ""), "una sola vez entre «»"),
            "vacío": (OBJETIVO_BOT_042.split("«")[0] + "«   »", "que no está vacío"),
            "solo abre": (OBJETIVO_BOT_042.replace("»", ""), "una sola vez entre «»"),
        }
        for nombre, (objetivo, mensaje) in casos.items():
            with self.subTest(nombre):
                self.assertNoSeEnvia(self.bot(INSTRUCCIONES_BOT_042.replace(OBJETIVO_BOT_042, objetivo)), mensaje)

    def test_c2_prompt_en_alcance(self):
        instr = INSTRUCCIONES_BOT_042.replace(OBJETIVO_BOT_042, "Objetivo: un clip de ambiente abstracto.").replace(
            "Alcance: una sola generación", "Alcance: «" + PROMPT_BOT_042 + "» una sola generación")
        r = self.ejecutar_json(self.bot(instr))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("una sola vez entre «»", r.stderr)
        self.assertIn("lleva «» solo en la línea «Objetivo:»", r.stderr)
        # Con el prompt también en `Objetivo:`, el de `Alcance:` sigue rechazando.
        doble = INSTRUCCIONES_BOT_042.replace("Alcance: una sola generación", "Alcance: «Slow light.» una sola generación")
        self.assertNoSeEnvia(self.bot(doble), "lleva «» solo en la línea «Objetivo:»")

    def test_c2_dos_lineas_objetivo(self):
        instr = INSTRUCCIONES_BOT_042 + "\nObjetivo: otro clip."
        self.assertNoSeEnvia(self.bot(instr), "lleva una sola línea «Objetivo:»")
        sin = INSTRUCCIONES_BOT_042.replace(OBJETIVO_BOT_042 + "\n", "")
        self.assertNoSeEnvia(self.bot(sin), "lleva una sola línea «Objetivo:»")

    def test_c3_eco_con_lo_mismo_pasa(self):
        eco = INSTRUCCIONES_BOT_042.replace("«Botillería > Para revisar»", "«ECO > Para revisar»")
        self.assertPasaIgual(self.bot(eco, "ECO"))
        self.assertPasaIgual(self.bot(eco.replace("Drive «ECO", "Canva «ECO"), "ECO"))
        self.assertPasaIgual(self.bot(eco.replace(OBJETIVO_BOT_042, "Objetivo: cuatro fondos."), "ECO"))

    def test_c1_otra_skill_de_gemini_sigue_rechazando(self):
        documento = DOC_SKILLS.read_text(encoding="utf-8")
        otra = documento.replace("- Medios: `gemini-omni-flash-api`.", "- Medios: `gemini-omni-flash-api`, `gemini-otra-api`.")
        self.assertNotEqual(otra, documento)
        copia = self.copia_con_documento(otra)
        instr = INSTRUCCIONES_BOT_042.replace("skill: gemini-omni-flash-api", "skill: gemini-otra-api")
        r = self.ejecutar_json(self.bot(instr), copia)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("instrucciones: un encargo de BOT no usa una skill de la API de Gemini", r.stderr)
        self.assertNotIn("DEC-POS-060", r.stderr)
        # Si la categoría de Gemini no se puede leer, tampoco pasa gemini-omni-flash-api.
        r = self.ejecutar_json(BOT_042, self.copia_con_documento(documento.replace("API de Gemini", "API de G")))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no se pudo leer cuáles son de docs/antigravity/skill-encargos.md", r.stderr)
        # Sin la viñeta DEC-POS-060 de «Botillería», no hay excepción: BOT-042 vuelve al rechazo de ORD-POS-207.
        sin_vineta = documento.replace("(DEC-POS-060, que enmienda", "(DEC-POS-06x, que enmienda")
        self.assertNotEqual(sin_vineta, documento)
        r = self.ejecutar_json(BOT_042, self.copia_con_documento(sin_vineta))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("instrucciones: un encargo de BOT no usa una skill de la API de Gemini", r.stderr)
        # gemini-api-cli sigue fuera de la lista blanca.
        self.assertNoSeEnvia(self.bot(INSTRUCCIONES_BOT_042.replace("gemini-omni-flash-api", "gemini-api-cli")),
                             "no está en la lista blanca")
