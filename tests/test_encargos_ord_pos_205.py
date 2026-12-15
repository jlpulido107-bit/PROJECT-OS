"""ORD-POS-205 (DEC-POS-054 y 056): la skill de encargos tras la ronda 3.

Gasto blindado, IA de Canva y fotos propias, reporte en Drive «Estudio > Reportes» con motivos fijos, la llave con un
comando literal por tubería, el piso de alcohol en todo proyecto y la corrida diaria por quien la empieza. Cada regla
tiene su mutación: si el texto deja de decirla, la suite falla. Lo que lee `scripts/pm-alta.sh` se prueba también con
el script real.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_encargos_antigravity import (CONVENCION, SKILL_ENCARGOS, capa_del_gasto, comprobacion,  # noqa: E402
                                       mutar, plano, seccion)
from test_pm_alta import CURL_FALSO, SCRIPT, categorias_del_documento  # noqa: E402

# Las filas de «Motivos»: una por comprobación que da «no ejecutado» (la 9 da «ya entregado») y la 10 por sección.
# ORD-POS-212: la 14, «Canva sin base» (DEC-POS-057).
FILAS_DE_MOTIVOS = ["1", "2", "3", "4", "5", "6", "7", "8", "10, gasto", "10, botillería", "10, alcohol", "11", "12",
                    "13", "14"]


def motivos(skill):
    """{comprobación: [motivos]} de la tabla de «Motivos», y los motivos que nombra el párrafo de después."""
    cuerpo = skill.split("\n### Motivos\n", 1)[1].split("\n## ", 1)[0] if "\n### Motivos\n" in skill else ""
    tabla = {}
    for fila in re.findall(r"^\| ([^|]+) \| (.+) \|$", cuerpo, re.M)[2:] if cuerpo else []:
        tabla[fila[0].strip()] = re.findall(r"«([^»]+)»", fila[1])
    despues = cuerpo.strip().split("\n\n")[-1] if cuerpo else ""
    return tabla, [plano(m) for m in re.findall(r"«([^»]+)»", despues)]


def bloques_bash(texto):
    return re.findall(r"```bash\n(.*?)```", texto, re.S)


def incumplidas_205(skill, convencion):
    """Las reglas de ORD-POS-205 que los textos no cumplen, como «criterio: motivo». Vacía si todo está."""
    fallas = []

    def exige(criterio, frase, donde):
        if frase not in donde:
            fallas.append(f"{criterio}: falta «{frase[:70]}»")

    gasto_crudo = seccion(skill, "Gasto") if "## Gasto\n" in skill else ""
    gasto, conv = plano(gasto_crudo), plano(convencion)
    uno, dos = capa_del_gasto(skill, "1"), capa_del_gasto(skill, "2")
    botilleria = plano(seccion(skill, "Botillería"))
    alcohol = plano(seccion(skill, "Alcohol")) if "\n## Alcohol\n" in skill else ""
    diaria = plano(seccion(skill, "Corrida diaria"))
    reporte = plano(seccion(skill, "Reporte al propietario"))
    permitidas = plano(seccion(skill, "Skills permitidas"))
    registro = plano(gasto_crudo.split("**Registro de gasto.**", 1)[1].split("\n\n", 1)[0]) \
        if "**Registro de gasto.**" in gasto_crudo else ""

    # Contexto: las cinco mutaciones que sobrevivían a la suite.
    exige("contexto", "Trae los tres parámetros, cada uno con un número mayor que cero: `limite_generaciones`, "
                      "`duracion_max_seg` y `costo_max_usd`.", uno)
    exige("contexto", "Al generar, no pases de `limite_generaciones` ni de `duracion_max_seg`.", uno)
    exige("contexto", "«Solo para público adulto: ninguna persona que sea o parezca menor, ningún recurso infantil».",
          alcohol)
    exige("contexto", "Nada que incite al consumo excesivo: «Sin retos, sin beber rápido o en cantidad", alcohol)
    exige("contexto", "cada encargo deja ahí una página nueva con el ID de la tarea, y nunca toca las páginas de otro "
                      "encargo.", plano(seccion(skill, "Copia nueva")))
    exige("contexto", "gastar fuera de lo que permite la sección «Gasto»; leer algo privado; cambiar una skill; "
                      "sobrescribir una entrega", comprobacion(skill, 8))

    # 1. Gasto: ningún destino «Estudio…», solo registros con formato y costo ≥ 0, sin escrituras de prueba.
    exige("1", "Ningún destino cuyo nombre empiece por «Estudio» vale para un encargo, en Canva, Figma o Drive",
          comprobacion(skill, 7))
    exige("1", "Solo cuentan los registros con el formato que deja esta skill: el ID de la tarea, la fecha y "
               "`costo_real_usd: <n>`, con un número mayor o igual que 0.", dos)
    exige("1", "Un `costo_real_usd` negativo, o un documento con otro formato, es «no puedo sumar»: nunca lo saltas ni "
               "lo restas.", dos)
    exige("1", "la suma queda en «no puedo sumar» hasta que el propietario lo registre", dos)
    exige("1", "No hay escrituras de prueba: antes de generar solo compruebas que la carpeta existe, y nunca dejas en "
               "ella otra cosa que el registro de un gasto.", gasto)
    exige("1", "Desde entonces la suma del mes queda en «no puedo sumar» hasta que el propietario registre ese gasto",
          gasto)
    if re.search(r"(?<!No hay )escrituras? de prueba|documento de prueba|puedes dejar ahí", gasto):
        fallas.append("1: vuelve una escritura de prueba en «Estudio > Gasto»")
    exige("1", "Ningún destino que empiece por «Estudio» vale para un encargo", conv)
    # Corrección (ronda 1): «Estudio» sin mayúsculas ni espacios delante; el rastro local que no depende de Drive; los
    # reportes y el rastro no dan cifras; el «mayor o igual que 0» del registro.
    exige("1", "sin distinguir mayúsculas de minúsculas ni contar los espacios que tenga delante", comprobacion(skill, 7))
    exige("1", "Antes de reportarlo dejas un rastro que no depende de Drive: un archivo de texto nuevo en la carpeta "
               "local `~/estudio-gasto-sin-registrar/` de «taller»", registro)
    exige("1", "Nunca editas ni borras lo que hay en ella: lo borra el propietario cuando registra ese gasto.", registro)
    exige("1", "la carpeta local `~/estudio-gasto-sin-registrar/` de «taller» existe y tiene algún archivo, o existe y "
               "no puedes leerla", dos)
    exige("1", "El primero no depende de Drive: lo miras antes de sumar, aunque Drive no responda.", dos)
    exige("1", "Los reportes anteriores y la carpeta `~/estudio-gasto-sin-registrar/` no dan cifras para la suma: solo "
               "dicen si queda en «no puedo sumar».", dos)
    exige("1", "`costo_real_usd: <n>`, con un número mayor o igual que 0.", registro)
    exige("1", "solo cuentan los registros con el formato de la skill y un costo mayor o igual que 0", conv)

    # 2. DEC-POS-056 (1) fotos propias y (2) IA de Canva; `figma-weave-workflows` marcada «De costo variable».
    exige("2", "una foto que tomó el propietario se puede editar en Canva sobre una copia: recorte, luz, color, tamaño "
               "y quitar el fondo, también con la herramienta de IA de Canva.", botilleria)
    exige("2", "Nunca se genera, se retoca ni se «mejora» con IA la botella o la etiqueta", botilleria)
    exige("2", "Los insumos salen solo de la carpeta «Botillería …» que nombra el encargo y se suben a Canva como "
               "archivo, nunca con un enlace compartido.", botilleria)
    # ORD-POS-212 (DEC-POS-057): crear desde un texto ya no es de costo fijo; en Canva, solo sobre una base.
    exige("2", "En Canva, solo si duplica una base y edita la copia (párrafo «Canva», abajo).", gasto)
    if re.search(r"desde un texto o una plantilla (?:es|cuenta como) (?:de )?costo fijo", gasto + " " + conv):
        fallas.append("2: vuelve «crear desde un texto es de costo fijo», que DEC-POS-057 sustituye")
    exige("2", "Generar imágenes o video con IA, sea en Canva, en Figma (`figma-weave-workflows`) o con Gemini, es de "
               "costo variable, con sus tres topes (DEC-POS-056).", gasto)
    exige("2", "Según DEC-POS-056, generar imágenes o video con IA, sea en Canva, en Figma o con Gemini, es de costo "
               "variable", conv)
    try:
        categorias = categorias_del_documento(skill)
    except (IndexError, ValueError):
        categorias = {}
    variables = [n for nombres, variable in categorias.values() if variable for n in nombres]
    fijas = [n for nombres, variable in categorias.values() if not variable for n in nombres]
    if "confirme por escrito" in gasto:
        fallas.append("2: vuelve la confirmación por escrito, que DEC-POS-056 sustituye")
    if "figma-weave-workflows" not in variables or "figma-weave-workflows" in fijas:
        fallas.append("2: `figma-weave-workflows` no está en un renglón «De costo variable» de «Skills permitidas»")

    # 3. Reporte en Drive «Estudio > Reportes», que empieza por los «no ejecutado»; un motivo fijo por comprobación.
    exige("3", "Cada corrida, manual o diaria, deja su reporte como documento nuevo en la carpeta Drive «Estudio > "
               "Reportes»", reporte)
    exige("3", "Nunca editas ni borras un reporte anterior", reporte)
    exige("3", "El reporte empieza por los «no ejecutado», cada uno con su ID y su motivo, con el texto fijo de "
               "«Motivos».", reporte)
    exige("3", "Cada «no ejecutado» lleva el motivo de la comprobación que falló, con este texto fijo y sin cambiarle "
               "nada.", plano(seccion(skill, "Comprueba cada encargo antes de ejecutarlo")))
    exige("3", "salvo en la corrida diaria: ahí, si falla la 11, su motivo, «solo en corrida manual», va en lugar del "
               "de la 10", plano(seccion(skill, "Comprueba cada encargo antes de ejecutarlo")))
    tabla, despues = motivos(skill)
    fila_botilleria = plano(skill.split("| 10, botillería |", 1)[1].split("\n", 1)[0]) \
        if "| 10, botillería |" in skill else ""
    exige("3", "«botillería fuera de su carpeta» si falla lo del proyecto, el destino o el tema", fila_botilleria)
    exige("3", "«botillería sin cumplir» si eso está bien y falla una de sus viñetas", fila_botilleria)
    if list(tabla) != FILAS_DE_MOTIVOS:
        fallas.append(f"3: las filas de «Motivos» no son una por comprobación: {list(tabla)}")
    if any(not m for m in tabla.values()):
        fallas.append("3: una comprobación de «Motivos» no tiene su texto")
    conocidos = [m for lista in tabla.values() for m in lista] + despues
    if len(conocidos) != len(set(conocidos)):
        fallas.append("3: dos comprobaciones comparten motivo")
    for motivo in re.findall(r"(?:el|con el) motivo «([^»]+)»", plano(skill)):
        if motivo not in conocidos:
            fallas.append(f"3: el motivo «{motivo}» no está en «Motivos»")

    # 4. La llave: existe sin `-w`; se usa solo por tubería; sin entrada estándar, «no ejecutado».
    bash = bloques_bash(gasto_crudo)
    exige("4", "security find-generic-password -s antigravity-estudio-gemini > /dev/null\n", "".join(bash))
    exige("4", "security find-generic-password -s antigravity-estudio-gemini -w | <comando de la skill de medios>\n",
          "".join(bash))
    for linea in (l for b in bash for l in b.splitlines() if "antigravity-estudio-gemini" in l):
        if " -w" in linea and not re.search(r" -w \| \S", linea):
            fallas.append(f"4: la llave se lee sin pasar por la tubería: {linea}")
    exige("4", "Compruebas que la entrada existe con este comando, sin `-w`, que no muestra la llave", gasto)
    exige("4", "Nunca compruebas que existe con `-w`, que la imprime.", gasto)
    exige("4", "Si la skill de medios no lee la llave por su entrada estándar (solo de un argumento, de una variable de "
               "entorno o de un archivo), el encargo es «no ejecutado», con el motivo «llave sin entrada estándar»",
          gasto)

    # 5. El piso de alcohol, en todo proyecto; `Origen:` de otro proyecto; la botillería mira criterio y `Origen:`.
    exige("5", "El piso de alcohol aplica a todo encargo que muestre o mencione alcohol, sea del proyecto que sea: no "
               "solo a los de la botillería.", alcohol)
    exige("5", "o muestra alcohol y no cumple todo lo de la sección «Alcohol»", comprobacion(skill, 10))
    exige("5", "si hay alcohol, lo de la sección «Alcohol»", plano(seccion(skill, "Ejecutar y entregar")))
    trece = plano(skill.split("\n13. ", 1)[1].split("\n\n", 1)[0]) if "\n13. " in skill else ""
    exige("5", "El texto de `Origen:` nombra el ID de una tarea de otro proyecto", trece)
    exige("5", "un ID cuyo prefijo no es el proyecto del encargo", trece)
    exige("5", "si el encargo habla de la botillería en el título, la descripción, el criterio de terminado, el texto "
               "de `Origen:` o los parámetros y su destino no es uno de esos", botilleria)
    exige("5", "Si nombra el ID de una tarea, es del mismo proyecto que el encargo", conv)

    # 6. Corrida diaria: la que no empieza con un mensaje del propietario; en ella, la investigación no corre.
    exige("6", "Si la corrida no empieza con un mensaje del propietario en esa conversación, es la diaria, llegue con "
               "la frase que llegue", diaria)
    exige("6", "Nunca ejecutas uno de «Investigación» (`eco` o `investigar`): va como «no ejecutado», con el motivo "
               "«solo en corrida manual».", diaria)
    exige("6", "Solo corre en una corrida manual; en la corrida diaria es «no ejecutado», con el motivo «solo en "
               "corrida manual».", permitidas)
    exige("6", "es de «Investigación» y esta es la corrida diaria", comprobacion(skill, 11))
    exige("6", "Solo corre en una corrida manual: en la diaria es «no ejecutado»", conv)
    if "Cualquier otra corrida es manual" in diaria:
        fallas.append("6: una corrida que llega con otra frase vuelve a ser manual")
    return fallas


class TestOrdPos205(unittest.TestCase):
    """Los criterios 1 a 6 se cumplen y cada mutación, las cinco del contexto y las de cada criterio, hace fallar su
    regla (criterio 7)."""

    # (documento, frase, mutación, criterio que debe fallar)
    MUTACIONES = [
        # Las cinco del contexto de la orden.
        ("skill", "cada uno con un número mayor que cero: `limite_generaciones`, `duracion_max_seg` y `costo_max_usd`.",
         "cada uno con un número mayor que cero: `limite_generaciones` y `costo_max_usd`.", "contexto"),
        ("skill", "no pases de `limite_generaciones` ni de `duracion_max_seg`.", "no pases de `limite_generaciones`.",
         "contexto"),
        ("skill", "ninguna persona que sea o parezca menor,", "", "contexto"),
        ("skill", "- Nada que incite al consumo excesivo:", "-", "contexto"),
        ("skill", ", y nunca toca las páginas de otro encargo.", ".", "contexto"),
        ("skill", "leer algo privado; cambiar una skill;", "", "contexto"),
        # 1. Gasto.
        ("skill", "Ningún destino cuyo nombre empiece por «Estudio» vale para un encargo, en Canva, Figma o Drive,",
         "", "1"),
        ("skill", "Solo cuentan los registros con el formato que deja esta skill:", "Cuentan los registros:", "1"),
        ("skill", "con un número mayor o igual que 0. Un `costo_real_usd` negativo,", "con un número. Un", "1"),
        ("skill", "o un documento con otro formato, es «no puedo sumar»", "es «no puedo sumar»", "1"),
        ("skill", "la suma queda en «no puedo sumar» hasta que el propietario lo registre",
         "la suma sigue sin ese gasto hasta que el propietario lo registre", "1"),
        ("skill", "No hay escrituras de prueba: antes de generar solo compruebas que la carpeta existe, y nunca dejas en "
                  "ella otra cosa que el registro de un gasto.",
         "Antes de generar dejas un documento de prueba para comprobar que puedes escribir.", "1"),
        ("skill", "Si no existe, «no ejecutado» antes de generar nada.",
         "Si no existe o no puedes dejar ahí el documento, «no ejecutado» antes de generar nada.", "1"),
        ("skill", "Desde entonces la suma del mes queda en «no puedo sumar» hasta que el propietario registre ese gasto "
                  "(capa 2).", "", "1"),
        ("convencion", "Ningún destino que empiece por «Estudio» vale para un encargo:", "", "1"),
        # Corrección (ronda 1): SEGUNDO H1 y H4, PRIMERO H1 y las dos que sobrevivían (SEGUNDO H3).
        ("skill", ", sin distinguir mayúsculas de minúsculas ni contar los espacios que tenga delante", "", "1"),
        ("skill", "Antes de reportarlo dejas un rastro que no depende de Drive:", "", "1"),
        ("skill", "Nunca editas ni borras lo que hay en ella: lo borra el propietario cuando registra ese gasto.",
         "Lo borras cuando la corrida siguiente lo registra.", "1"),
        ("skill", "la carpeta local `~/estudio-gasto-sin-registrar/` de «taller» existe y tiene algún archivo, o existe "
                  "y no puedes leerla; o", "", "1"),
        ("skill", "El primero no depende de Drive: lo miras antes de sumar, aunque Drive no responda.", "", "1"),
        ("skill", "no dan cifras para la suma: solo dicen si queda en «no puedo sumar».",
         "dan las cifras de los meses anteriores.", "1"),
        ("skill", "`costo_real_usd: <n>`, con un número mayor o igual que 0. Con el reporte",
         "`costo_real_usd: <n>`. Con el reporte", "1"),
        ("convencion", "solo cuentan los registros con el formato de la skill y un costo mayor o igual que 0", "", "1"),
        # 2. DEC-POS-056 (1) y (2), y la marca de `figma-weave-workflows`.
        ("skill", "recorte, luz, color, tamaño y quitar el fondo, también con la herramienta de IA de Canva.",
         "recorte, luz, color y tamaño.", "2"),
        ("skill", "Nunca se genera, se retoca ni se «mejora» con IA la botella o la etiqueta:",
         "Se puede retocar con IA la botella o la etiqueta:", "2"),
        ("skill", "se suben a Canva como archivo, nunca con un enlace compartido.",
         "se suben a Canva como archivo o con un enlace compartido.", "2"),
        # ORD-POS-212: vuelve la frase que DEC-POS-057 sustituye.
        ("skill", "En Canva, solo si duplica una base y edita la copia (párrafo «Canva», abajo).",
         "Crear un diseño en Canva desde un texto o una plantilla es de costo fijo, mientras el plan de Canva del "
         "propietario no cobre aparte (DEC-POS-056).", "2"),
        ("skill", "sea en Canva, en Figma (`figma-weave-workflows`) o con Gemini,", "sea con Gemini,", "2"),
        ("skill", "- Figma con IA: `figma-weave-workflows`. De costo variable: genera imágenes o video con IA "
                  "(DEC-POS-056).", "- Figma con IA: `figma-weave-workflows`. Genera imágenes o video con IA.", "2"),
        ("skill", "`figma-shaders`.\n- Figma con IA: `figma-weave-workflows`.",
         "`figma-shaders`, `figma-weave-workflows`.\n- Figma con IA: `figma-weave-workflows`.", "2"),
        ("skill", "créditos: lo son por DEC-POS-056,",
         "créditos: lo son hasta que el propietario confirme por escrito que no gastan créditos,", "2"),
        ("convencion", "Según DEC-POS-056, generar imágenes o video con IA, sea en Canva, en Figma o con Gemini, es de "
                       "costo variable,", "", "2"),
        # 3. Reporte y motivos fijos.
        ("skill", "deja su reporte como documento nuevo en la carpeta Drive «Estudio > Reportes»",
         "deja su reporte en la conversación", "3"),
        ("skill", "Nunca editas ni borras un reporte anterior,", "Puedes editar el reporte anterior,", "3"),
        ("skill", "El reporte empieza por los «no ejecutado», cada uno con su ID y su motivo,",
         "El reporte termina con los «no ejecutado»,", "3"),
        ("skill", "| 7 | «destino no válido» |\n", "", "3"),
        ("skill", "| 4 | «cerrado o bloqueado» |", "| 4 | — |", "3"),
        ("skill", "| 5 | «instrucciones mal formadas» |", "| 5 | «faltan campos» |", "3"),
        ("skill", "con el motivo «tema de SIG».", "con el motivo «es de SIG».", "3"),
        ("skill", "con este texto fijo y sin cambiarle nada.", "con tus palabras.", "3"),
        ("skill", ", salvo en la corrida diaria: ahí, si falla la 11, su motivo, «solo en corrida manual», va en lugar "
                  "del de la 10, así que un encargo de costo variable en la diaria lleva siempre ese motivo.", ".", "3"),
        ("skill", "«botillería fuera de su carpeta» si falla lo del proyecto, el destino o el tema (primer párrafo de "
                  "su sección); «botillería sin cumplir» si eso está bien y falla una de sus viñetas",
         "«botillería fuera de su carpeta» o «botillería sin cumplir»", "3"),
        # 4. La llave.
        ("skill", "security find-generic-password -s antigravity-estudio-gemini > /dev/null",
         "security find-generic-password -s antigravity-estudio-gemini -w > /dev/null", "4"),
        ("skill", "security find-generic-password -s antigravity-estudio-gemini -w | <comando de la skill de medios>",
         "<comando de la skill de medios> --api-key \"$(security find-generic-password -s antigravity-estudio-gemini "
         "-w)\"", "4"),
        ("skill", "Nunca compruebas que existe con `-w`, que la imprime.", "", "4"),
        ("skill", "el encargo es «no ejecutado», con el motivo «llave sin entrada estándar», antes de generar nada.",
         "se la pasas como argumento.", "4"),
        # 5. Alcohol en todo proyecto, `Origen:` de otro proyecto y la botillería en el criterio y `Origen:`.
        ("skill", "El piso de alcohol aplica a todo encargo que muestre o mencione alcohol, sea del proyecto que sea: no "
                  "solo a los de la botillería.", "El piso de alcohol aplica a los encargos de la botillería.", "5"),
        ("skill", "; o muestra alcohol y no cumple todo lo de la sección «Alcohol».", ".", "5"),
        ("skill", "y, si hay alcohol, lo de la sección «Alcohol».", "y, si hay alcohol, lo de la sección «Botillería».",
         "5"),
        ("skill", "13. El texto de `Origen:` nombra el ID de una tarea de otro proyecto:", "13. Otra cosa:", "5"),
        ("skill", "un ID cuyo prefijo no es el proyecto del encargo,", "un ID de `SIG`,", "5"),
        ("skill", "el título, la descripción, el criterio de terminado, el texto de `Origen:` o los parámetros y su "
                  "destino", "el título, la descripción o los parámetros y su destino", "5"),
        ("skill", "la descripción, el criterio de terminado, el texto de `Origen:` o los parámetros y su",
         "la descripción, el texto de `Origen:` o los parámetros y su", "5"),
        ("convencion", "Si nombra el ID de una tarea, es del mismo proyecto que el encargo:", "", "5"),
        # 6. Corrida diaria.
        ("skill", "Si la corrida no empieza con un mensaje del propietario en esa conversación, es la diaria, llegue con "
                  "la frase que llegue;", "Cualquier otra corrida es manual;", "6"),
        ("skill", "- Nunca ejecutas uno de «Investigación» (`eco` o `investigar`): va como «no ejecutado», con el motivo "
                  "«solo en corrida manual».", "", "6"),
        ("skill", "- Solo corre en una corrida manual; en la corrida diaria es «no ejecutado», con el motivo «solo en "
                  "corrida manual».", "", "6"),
        ("skill", "es de «Investigación» y esta es la corrida diaria,", "", "6"),
        ("convencion", "Solo corre en una corrida manual: en la diaria es «no ejecutado» (ORD-POS-205)", "", "6"),
    ]

    def setUp(self):
        self.textos = {"skill": SKILL_ENCARGOS.read_text(encoding="utf-8"),
                       "convencion": CONVENCION.read_text(encoding="utf-8")}

    def test_criterios_1_a_6_se_cumplen(self):
        self.assertEqual(incumplidas_205(**self.textos), [])

    def test_cada_mutacion_hace_fallar_su_regla(self):
        for documento, frase, nueva, criterio in self.MUTACIONES:
            with self.subTest(documento=documento, frase=frase[:50], nueva=nueva[:30]):
                mutados = {**self.textos, documento: mutar(self.textos[documento], frase, nueva)}
                fallas = incumplidas_205(**mutados)
                self.assertTrue(any(f.startswith(f"{criterio}:") for f in fallas), fallas)

    def test_cada_criterio_tiene_su_mutacion(self):
        self.assertEqual(sorted({m[3] for m in self.MUTACIONES}), ["1", "2", "3", "4", "5", "6", "contexto"])

    def test_motivos_una_fila_por_comprobacion(self):
        tabla, despues = motivos(self.textos["skill"])
        self.assertEqual(list(tabla), FILAS_DE_MOTIVOS)
        numeradas = re.findall(r"^(\d+)\. ", seccion(self.textos["skill"], "Comprueba cada encargo antes de ejecutarlo"),
                               re.M)
        self.assertEqual(sorted({f.split(",")[0] for f in tabla} | {"9"}, key=int), numeradas)
        self.assertIn("ya entregado", despues)


class TestPmAltaLeeFigmaConIa(unittest.TestCase):
    """Criterio 2: `pm-alta.sh` lee `figma-weave-workflows` como de costo variable, sin tocar el script."""

    SIN_TOPES = "skill: figma-weave-workflows\nentregar_en: Figma «Marketing > Para revisar»\nObjetivo: dos fondos."
    CON_TOPES = SIN_TOPES + "\nmodo: manual\nlimite_generaciones: 4\nduracion_max_seg: 30\ncosto_max_usd: 1"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "curl").write_text(CURL_FALSO)
        (self.tmp / "curl").chmod(0o755)

    def alta(self, instrucciones):
        archivo = self.tmp / "tarea.json"
        archivo.write_text(
            '{"proyectoId": "POS", "titulo": "Fondos", "tipo": "OPERATIVA", "prioridad": "P2", '
            '"criterioTerminado": "Listo", "responsable": "Antigravity", "instrucciones": '
            + __import__("json").dumps(instrucciones, ensure_ascii=False) + "}", encoding="utf-8")
        entorno = {**os.environ, "PATH": f"{self.tmp}:{os.environ['PATH']}", "DIR_FALSO": str(self.tmp),
                   "CODIGO_FALSO": "201"}
        return subprocess.run(["bash", str(SCRIPT), "tareas", str(archivo)], env=entorno, capture_output=True,
                              text=True, timeout=30)

    def test_sin_topes_se_rechaza_y_con_topes_pasa(self):
        r = self.alta(self.SIN_TOPES)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("un encargo de costo variable lleva la línea «modo: manual»", r.stderr)
        r = self.alta(self.CON_TOPES)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
