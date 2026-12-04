#!/usr/bin/env python3
"""Hook PreToolUse de PROJECT-OS: bloquea los «nunca» que se detectan en un comando (ORD-POS-189, POS-075).

Lee de stdin el JSON del hook (tool_name, tool_input, cwd). Si la llamada rompe un barandal, sale con código 2 y
escribe en stderr la regla y su DEC: Claude Code no ejecuta la herramienta y le muestra el motivo al agente.
Si no, sale con 0 sin escribir nada. Es un barandal, no un candado: lo que no se reconoce aquí sigue regido por el texto
de AGENTS.md. Las reglas y su fuente están en docs/operacion.md, sección «Barandales».
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

# Regla → (texto que se muestra, DEC o fuente). Un solo lugar para que cada bloqueo diga lo mismo.
REGLAS = {
    "push_main": ("Nadie empuja a main: todo entra por PR", "DEC-POS-040, punto 5"),
    "push_forzado": ("Sin push forzado: main está protegida y no se reescribe historia", "DEC-POS-040, punto 5"),
    "fusion": ("Fusiona solo el propietario; ningún agente fusiona un PR", "DEC-POS-033"),
    "workflows": ("Ningún agente modifica .github/workflows", "DEC-POS-036, corregida por DEC-POS-040"),
    "despliegue": ("Ningún agente despliega: deploy.sh y gcloud run deploy son del propietario", "DEC-POS-036, corregida por DEC-POS-040"),
    "clasp": ("clasp push solo lo usa el propietario, por sesión", "DEC-POS-040, punto 4"),
    "secretos": ("No se leen ni se escriben secretos: .env, llaves ni credentials*.json",
                 "AGENTS.md, Reglas («No registrar secretos, tokens…»); sin DEC propia"),
    "sheets": ("Nadie escribe en Sheets con el conector: el único escritor es el PM, por la API del dashboard",
               "DEC-POS-005"),
}

# Archivos de secretos. Las plantillas sin valores (.env.example y similares) sí se pueden leer.
SECRETOS = (".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa", "id_rsa.*", "id_ed25519", "id_ed25519.*",
            "id_ecdsa", "id_ecdsa.*", "credentials*.json")
PLANTILLAS_ENV = (".env.example", ".env.sample", ".env.template", ".env.dist")
SUFIJOS_PLANTILLA = (".example", ".sample", ".template", ".dist")
# Nombres de muestra para saber si un comodín (`.env*`, `.en?`) puede alcanzar un secreto.
MUESTRAS_SECRETO = (".env", ".env.local", "x.pem", "x.key", "x.p12", "x.pfx", "id_rsa", "id_ed25519", "id_ecdsa",
                    "credentials.json")

HERRAMIENTAS_DE_ARCHIVO = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob"}
HERRAMIENTAS_QUE_ESCRIBEN = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

# Herramientas MCP que escriben en Sheets, por su nombre, sea cual sea el servidor: en las sesiones en la nube el
# conector se llama mcp__<uuid>__… y su nombre no dice «sheet». Las de lectura (get_values, get_spreadsheet) pasan.
SHEETS_ESCRITURA = {"update_values", "append_values", "batch_clear_values", "insert_dimension", "update_formulas",
                    "update_spreadsheet", "copy_sheet_to_another_spreadsheet", "batch_update_values",
                    "batch_update", "clear_values", "delete_dimension", "append_dimension"}
# Además, si el servidor o la herramienta dicen «sheet», cualquier verbo de escritura (palabra completa) bloquea.
VERBOS_ESCRITURA = {"write", "update", "append", "create", "insert", "delete", "clear", "set", "add", "remove",
                    "copy", "move", "rename", "format", "sort", "merge", "duplicate", "replace", "edit", "modify",
                    "put", "upload", "protect", "resize", "freeze", "hide", "share"}
# Herramientas MCP (p. ej. el de GitHub) que fusionan, y las que escriben archivos de un repositorio.
MCP_FUSION = {"merge_pull_request", "enable_pr_auto_merge", "enable_auto_merge", "enable_pull_request_auto_merge"}
MCP_ESCRIBE_ARCHIVOS = {"create_or_update_file", "push_files", "delete_file", "create_file", "update_file"}

ASIGNACION = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Palabras del shell que preceden a un comando (if …; then git push …): se saltan para llegar al programa real.
RESERVADAS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "for", "in", "case", "esac",
              "{", "}", "!", "time", "coproc"}
ENVOLTORIOS = {"sudo", "env", "time", "nohup", "command", "exec", "xargs", "nice", "timeout", "stdbuf", "doas"}
# Opciones de cada envoltorio que llevan valor en la palabra siguiente (sudo -u root …).
OPCIONES_CON_VALOR = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-U", "-r", "-t", "-D", "-R", "-T", "--user", "--group", "--chdir"},
    "doas": {"-u", "-C"},
    "env": {"-u", "-C", "-S", "--unset", "--chdir", "--split-string"},
    "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "nice": {"-n", "--adjustment"},
    "xargs": {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a"},
    "stdbuf": {"-i", "-o", "-e"},
}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
INTERPRETES = SHELLS | {"python", "python3"}
ESCRIBE_EN_ARCHIVOS = {"mv", "rm", "tee", "touch", "truncate", "dd", "chmod", "mkdir", "rmdir", "unlink", "patch"}
# Estos escriben solo en el destino, que es el último argumento: copiar desde .github/workflows es leer.
COPIA_A_DESTINO = {"cp", "install", "rsync", "ln"}
# Programas cuyo primer argumento es un patrón o texto, no un archivo.
CON_PATRON = {"grep", "egrep", "fgrep", "rg", "ag", "ack"}
SOLO_TEXTO = {"echo", "printf"}

GIT_OPCIONES_CON_VALOR = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
                          "--exec-path"}
GH_OPCIONES_CON_VALOR = {"-R", "--repo", "--hostname", "-X", "--method", "-H", "--header", "-f", "-F", "--field",
                         "--raw-field", "--input", "-q", "--jq", "-t", "--template", "--cache", "-p", "--preview"}


def bloqueo(regla, detalle):
    texto, fuente = REGLAS[regla]
    return f"Bloqueado por un barandal de PROJECT-OS: {texto} ({fuente}). {detalle}".strip()


def es_secreto(ruta):
    nombre = os.path.basename(str(ruta).rstrip("/")).lower()  # en la Mac el disco no distingue mayúsculas
    if not nombre or nombre in PLANTILLAS_ENV or (nombre.startswith(".env") and nombre.endswith(SUFIJOS_PLANTILLA)):
        return False
    if any(fnmatch.fnmatchcase(nombre, patron) for patron in SECRETOS):
        return True
    # Comodín con parte literal al inicio (`.env*`, `.en?`, `id_rs?`): ¿alcanza un secreto? `*` solo no cuenta.
    corte = re.search(r"[*?\[]", nombre)
    if corte and corte.start() > 0:
        return any(fnmatch.fnmatchcase(m, nombre) for m in MUESTRAS_SECRETO)
    return False


def es_workflow(ruta):
    ruta = os.path.normpath(str(ruta).replace("\\", "/")).replace("\\", "/")
    return "/.github/workflows/" in "/" + ruta + "/"


def partir(comando):
    """Parte el comando en segmentos simples respetando comillas.

    Separa por ;, &&, ||, |, &, saltos de línea, paréntesis y subcomandos ($(…) y `…`, también dentro de comillas
    dobles, porque se ejecutan). Dentro de comillas simples, o dobles fuera de un subcomando, no parte.
    """
    segs, actual, pila = [], [], []
    i, n = 0, len(comando)

    def cortar():
        texto = "".join(actual).strip()
        if texto:
            segs.append(texto)
        actual.clear()

    while i < n:
        c = comando[i]
        tope = pila[-1] if pila else None
        if tope == "'":
            if c == "'":
                pila.pop()
            actual.append(c)
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            actual.append(comando[i:i + 2])
            i += 2
            continue
        if tope == '"':
            if c == '"':
                pila.pop()
                actual.append(c)
            elif comando.startswith("$(", i):
                cortar()
                pila.append("(")
                i += 1
            elif c == "`":
                cortar()
                pila.append("`")
            else:
                actual.append(c)
            i += 1
            continue
        if c in "'\"":
            pila.append(c)
            actual.append(c)
        elif c == "`":
            cortar()
            if tope == "`":
                pila.pop()
            else:
                pila.append("`")
        elif comando.startswith("$(", i) or c == "(":
            cortar()
            pila.append("(")
            i += 1 if c == "$" else 0
        elif c == ")":
            cortar()
            if tope == "(":
                pila.pop()
        elif c in ";&|\n":
            cortar()
        else:
            actual.append(c)
        i += 1
    cortar()
    return segs


def palabras_de(crudo):
    try:
        return shlex.split(crudo, comments=True)
    except ValueError:
        # atajo: comillas sin cerrar (un subcomando dentro de comillas dobles); se parte por espacios sin comillas.
        return [w.strip("'\"") for w in crudo.split() if w.strip("'\"")]


HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def quitar_heredocs(comando):
    """Quita el cuerpo de los heredocs que son datos (cat > x <<EOF). Si el heredoc alimenta a un shell, se queda."""
    lineas = comando.split("\n")
    salida, i = [], 0
    while i < len(lineas):
        linea = lineas[i]
        salida.append(linea)
        i += 1
        m = HEREDOC.search(linea.replace("<<<", "   "))
        if not m:
            continue
        delimitador = m.group(2)
        cuerpo = []
        while i < len(lineas) and lineas[i].strip() != delimitador:
            cuerpo.append(lineas[i])
            i += 1
        if i < len(lineas):
            cuerpo_cierre = lineas[i]
            i += 1
        else:
            cuerpo_cierre = None
        previos = partir(linea[:m.start()])
        programa_linea = programa(palabras_de(previos[-1]))[0] if previos else ""
        if programa_linea in INTERPRETES or programa_linea in ("eval", "ssh"):
            salida.extend(cuerpo)
        if cuerpo_cierre is not None:
            salida.append(cuerpo_cierre)
    return "\n".join(salida)


def programa(palabras):
    """Quita palabras reservadas, asignaciones VAR=… y envoltorios (sudo, env, timeout…); devuelve (programa, args)."""
    i = 0
    while i < len(palabras):
        p = palabras[i]
        if p in RESERVADAS or ASIGNACION.match(p):
            i += 1
        elif os.path.basename(p) in ENVOLTORIOS:
            con_valor = OPCIONES_CON_VALOR.get(os.path.basename(p), set())
            i += 1
            while i < len(palabras) and (palabras[i].startswith("-") or ASIGNACION.match(palabras[i])
                                         or re.fullmatch(r"\d+(\.\d+)?[smhd]?", palabras[i])):
                i += 2 if palabras[i] in con_valor else 1
        else:
            return os.path.basename(p), palabras[i + 1:]
    return "", []


def no_opciones(args, con_valor):
    """Argumentos que no son opciones, saltando el valor de las opciones que lo llevan aparte (-R o/r, -c k=v)."""
    salida, saltar = [], False
    for a in args:
        if saltar:
            saltar = False
            continue
        if a in con_valor:
            saltar = True
            continue
        if a.startswith("-"):
            continue
        salida.append(a)
    return salida


def subcomando_git(args):
    """(subcomando, argumentos que le siguen) de git, saltando las opciones globales (-c k=v, -C dir…)."""
    i = 0
    while i < len(args):
        a = args[i]
        if a in GIT_OPCIONES_CON_VALOR:
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            return a, args[i + 1:]
    return "", []


def rama_actual(cwd):
    try:
        r = subprocess.run(["git", "symbolic-ref", "--short", "-q", "HEAD"], cwd=cwd or None, capture_output=True,
                           text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def revisar_push(args, cwd):
    opciones_con_valor = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
    posicionales = []
    saltar = False
    for a in args:
        if saltar:
            saltar = False
            continue
        # --mirror reescribe todas las ramas remotas: cuenta como forzado.
        if a in ("--force", "--force-if-includes", "--mirror") or a.startswith("--force-with-lease") or \
                (re.fullmatch(r"-[a-zA-Z]+", a) and "f" in a[1:]):
            return bloqueo("push_forzado", f"Opción «{a}» en git push.")
        if a in ("--all", "--branches"):
            return bloqueo("push_main", f"«git push {a}» empuja también main.")
        if a in opciones_con_valor:
            saltar = True
            continue
        if a.startswith("-"):
            continue
        posicionales.append(a)
    refspecs = posicionales[1:]
    for ref in refspecs:
        if ref.startswith("+"):
            return bloqueo("push_forzado", f"Refspec forzado «{ref}».")
        destino = ref.split(":", 1)[1] if ":" in ref else ref
        if destino in ("main", "refs/heads/main", "HEAD") and (destino != "HEAD" or rama_actual(cwd) == "main"):
            return bloqueo("push_main", f"Destino «{ref}».")
    if not refspecs and rama_actual(cwd) == "main":
        return bloqueo("push_main", "git push sin refspec desde la rama main.")
    return None


def comando_de_shell(args):
    """Texto de `bash -c '…'`, también con opciones juntas (-lc, -ec) o separadas (-l -c)."""
    for i, a in enumerate(args):
        if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", a):
            resto = [x for x in args[i + 1:] if not x.startswith("-")]
            return resto[0] if resto else None
        if not a.startswith("-"):
            return None
    return None


def revisar_segmento(crudo, palabras, cwd, dir_virtual, profundidad):
    prog, args = programa(palabras)
    if not prog:
        return None

    # bash -c "…", bash -lc "…" y eval: se revisa el texto interior.
    if prog == "eval":
        return revisar_comando(" ".join(args), cwd, profundidad + 1)
    if prog in SHELLS:
        interior = comando_de_shell(args)
        if interior is not None:
            return revisar_comando(interior, cwd, profundidad + 1)
    if prog in INTERPRETES:
        # bash -n deploy.sh solo revisa la sintaxis: no ejecuta.
        solo_sintaxis = prog in SHELLS and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", a) for a in args)
        scripts = [a for a in args if not a.startswith("-")]
        if scripts and os.path.basename(scripts[0]) == "deploy.sh" and not solo_sintaxis:
            return bloqueo("despliegue", f"Se ejecuta «{scripts[0]}».")
    if prog in ("source", ".") and args and os.path.basename(args[0]) == "deploy.sh":
        return bloqueo("despliegue", f"Se ejecuta «{args[0]}».")
    if prog == "deploy.sh":
        return bloqueo("despliegue", f"Se ejecuta «{palabras[0]}».")

    texto_libre = set()  # argumentos que son texto (mensaje de commit, patrón de grep): no nombran archivos
    if prog == "git":
        sub, resto = subcomando_git(args)
        if sub == "push":
            return revisar_push(resto, cwd)
        if sub in ("rm", "mv", "checkout", "restore") and any(es_workflow(os.path.join(dir_virtual, a))
                                                              for a in resto):
            return bloqueo("workflows", f"git {sub} sobre .github/workflows.")
        if sub in ("commit", "tag", "stash", "notes", "merge"):
            desplazamiento = len(palabras) - len(resto)
            for i, a in enumerate(resto):
                if a == "--message" or re.fullmatch(r"-[a-zA-Z]*m", a):
                    texto_libre.add(desplazamiento + i + 1)
                elif a.startswith("--message=") or (a.startswith("-m") and len(a) > 2):
                    texto_libre.add(desplazamiento + i)  # -m"texto" o --message=texto, pegado

    if prog == "gh":
        sub = no_opciones(args, GH_OPCIONES_CON_VALOR)
        if sub[:2] == ["pr", "merge"]:
            return bloqueo("fusion", "gh pr merge.")
        if sub and sub[0] == "api":
            for a in args:
                ruta = a.split("?", 1)[0].rstrip("/")
                if re.search(r"/pulls/\d+/merge$|/merges$|/auto_merge$|/merge-upstream$", ruta):
                    return bloqueo("fusion", f"Fusión por API «{a}».")
            if re.search(r"mergePullRequest|enablePullRequestAutoMerge", crudo):
                return bloqueo("fusion", "Fusión por GraphQL.")
        if sub[:2] in (["workflow", "enable"], ["workflow", "disable"]):
            return bloqueo("workflows", f"gh {' '.join(sub[:2])}.")

    if prog in ("curl", "wget", "http", "https"):
        for a in args:
            if re.search(r"/pulls/\d+/merge(\?|$)|/repos/[^/\s]+/[^/\s]+/merges(\?|$)", a):
                return bloqueo("fusion", f"Fusión por API «{a}».")

    if prog == "gcloud":
        sub = [a for a in args if not a.startswith("-")]
        if "run" in sub and "deploy" in sub[sub.index("run"):]:
            return bloqueo("despliegue", "gcloud run deploy.")

    if prog == "clasp" or (prog in ("npx", "pnpm", "yarn", "bunx") and any(a in ("clasp", "@google/clasp")
                                                                            or a.startswith("@google/clasp@")
                                                                            for a in args)):
        if "push" in args:
            return bloqueo("clasp", "clasp push.")

    # Secretos: cualquier argumento que nombre un archivo de secretos (cat .env, cp llave.pem …). El texto de echo,
    # el patrón de grep y el mensaje de un commit no nombran archivos; las redirecciones (> .env) sí cuentan.
    inicio = len(palabras) - len(args)
    if prog in SOLO_TEXTO:
        texto_libre |= set(range(inicio, len(palabras)))
    elif prog in CON_PATRON:
        if not any(a in ("-e", "-f", "--regexp", "--file") or a.startswith(("--regexp=", "--file=")) for a in args):
            for i in range(inicio, len(palabras)):
                if not palabras[i].startswith("-"):
                    texto_libre.add(i)
                    break
    for i, a in enumerate(palabras):
        if i in texto_libre and not re.match(r"[<>]", a):
            continue
        for parte in re.split(r"[=<>]", a):
            if es_secreto(parte):
                return bloqueo("secretos", f"El comando nombra «{parte}».")
    for destino in re.findall(r"[<>]+&?\s*['\"]?([^\s'\";&|<>]+)", crudo):
        if es_secreto(destino):
            return bloqueo("secretos", f"Redirección con «{destino}».")

    # Escrituras en .github/workflows desde la terminal (con el directorio de un `cd` previo).
    def wf(a):
        return es_workflow(os.path.join(dir_virtual, a.split("=")[-1]))

    posicionales = [a for a in args if not a.startswith("-")]
    if prog in ESCRIBE_EN_ARCHIVOS and any(wf(a) for a in posicionales):
        return bloqueo("workflows", f"«{prog}» sobre .github/workflows.")
    if prog in COPIA_A_DESTINO and posicionales and wf(posicionales[-1]):
        return bloqueo("workflows", f"«{prog}» hacia .github/workflows.")
    if prog in ("sed", "perl", "ruby") and any(
            a == "-i" or a.startswith("--in-place") or re.fullmatch(r"-[a-zA-Z]*i[a-zA-Z.]*", a) for a in args) \
            and any(wf(a) for a in posicionales):
        return bloqueo("workflows", f"«{prog}» sobre .github/workflows.")
    for destino in re.findall(r">>?\s*['\"]?([^\s'\";&|<>]+)", crudo):
        if wf(destino):
            return bloqueo("workflows", "Redirección hacia .github/workflows.")
    return None


def revisar_comando(comando, cwd, profundidad=0):
    if profundidad > 3 or not comando:
        return None
    comando = quitar_heredocs(comando)
    # La mutación GraphQL con variables lleva paréntesis, que parten el segmento: se mira el comando entero.
    if re.search(r"\bmergePullRequest\b|\benablePullRequestAutoMerge\b", comando) and \
            re.search(r"\bgh\b.*\bapi\b|\bcurl\b|\bwget\b", comando, re.S):
        return bloqueo("fusion", "Fusión por GraphQL.")
    segs = partir(comando)
    # `cat deploy.sh | bash`: un shell que lee el script por la entrada estándar.
    if any(re.search(r"(^|[\s/])deploy\.sh\b", s) for s in segs):
        for s in segs:
            prog, args = programa(palabras_de(s))
            if prog in SHELLS and not [a for a in args if not a.startswith("-")] and comando_de_shell(args) is None:
                return bloqueo("despliegue", "deploy.sh pasa a un shell por la entrada estándar.")
    dir_virtual = ""
    for crudo in segs:
        palabras = palabras_de(crudo)
        motivo = revisar_segmento(crudo, palabras, cwd, dir_virtual, profundidad)
        if motivo:
            return motivo
        prog, args = programa(palabras)
        if prog == "cd":
            destino = next((a for a in args if not a.startswith("-")), "")
            dir_virtual = os.path.join(dir_virtual, destino) if destino else ""
    return None


def revisar_mcp(nombre, entrada):
    partes = nombre.split("__")
    servidor = partes[1].lower() if len(partes) > 2 else ""
    herramienta = "__".join(partes[2:]) if len(partes) > 2 else nombre
    clave = re.sub(r"([a-z])([A-Z])", r"\1_\2", herramienta).lower()
    if clave in SHEETS_ESCRITURA:
        return bloqueo("sheets", f"Herramienta «{nombre}».")
    if "sheet" in servidor or "sheet" in clave:
        if any(p in VERBOS_ESCRITURA for p in re.split(r"[^a-z]+", clave)):
            return bloqueo("sheets", f"Herramienta «{nombre}».")
    if clave in MCP_FUSION:
        return bloqueo("fusion", f"Herramienta «{nombre}».")
    if clave in MCP_ESCRIBE_ARCHIVOS:
        rutas = [entrada.get("path")] + [f.get("path") for f in entrada.get("files") or [] if isinstance(f, dict)]
        for ruta in rutas:
            if isinstance(ruta, str) and es_workflow(ruta):
                return bloqueo("workflows", f"«{nombre}» sobre «{ruta}».")
    if "graphql" in clave and re.search(r"mergePullRequest|enablePullRequestAutoMerge", json.dumps(entrada)):
        return bloqueo("fusion", f"Fusión por GraphQL con «{nombre}».")
    return None


def revisar(evento):
    nombre = evento.get("tool_name") or ""
    entrada = evento.get("tool_input")
    entrada = entrada if isinstance(entrada, dict) else {}
    cwd = evento.get("cwd") or os.getcwd()

    if nombre == "Bash":
        return revisar_comando(entrada.get("command") or "", cwd)
    if nombre in HERRAMIENTAS_DE_ARCHIVO:
        rutas = [entrada.get(k) for k in ("file_path", "notebook_path", "path") if entrada.get(k)]
        if nombre == "Glob" and entrada.get("pattern"):
            rutas.append(entrada["pattern"])
        if nombre == "Grep" and entrada.get("glob"):
            rutas.append(entrada["glob"])
        for ruta in rutas:
            if es_secreto(ruta):
                return bloqueo("secretos", f"«{nombre}» sobre «{ruta}».")
            if nombre in HERRAMIENTAS_QUE_ESCRIBEN and es_workflow(ruta):
                return bloqueo("workflows", f"«{nombre}» sobre «{ruta}».")
        return None
    if nombre.startswith("mcp__"):
        return revisar_mcp(nombre, entrada)
    return None


def main():
    try:
        evento = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0  # Sin JSON válido no hay llamada que revisar.
    motivo = revisar(evento if isinstance(evento, dict) else {})
    if motivo:
        print(motivo, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
