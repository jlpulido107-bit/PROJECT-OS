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

HERRAMIENTAS_DE_ARCHIVO = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob"}
HERRAMIENTAS_QUE_ESCRIBEN = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

# Verbos de las herramientas MCP de Sheets que escriben; las de lectura (get, read, list, search…) pasan.
VERBOS_ESCRITURA = ("write", "update", "append", "create", "insert", "delete", "clear", "batch", "set", "add",
                    "remove", "copy", "move", "rename", "format", "sort", "merge", "duplicate", "replace", "edit",
                    "modify", "put", "upload", "protect", "resize", "freeze", "hide", "share")

SEPARADORES = re.compile(r"\|\||&&|;|\||&|\n|\$\(|`|\(|\)")
ASIGNACION = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
ENVOLTORIOS = {"sudo", "env", "time", "nohup", "command", "exec", "xargs", "nice", "timeout", "stdbuf"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
ESCRIBE_EN_ARCHIVOS = {"cp", "mv", "rm", "tee", "touch", "truncate", "ln", "install", "rsync", "dd", "chmod",
                       "mkdir", "rmdir", "unlink", "patch"}


def bloqueo(regla, detalle):
    texto, fuente = REGLAS[regla]
    return f"Bloqueado por un barandal de PROJECT-OS: {texto} ({fuente}). {detalle}".strip()


def es_secreto(ruta):
    nombre = os.path.basename(str(ruta).rstrip("/"))
    if not nombre or nombre in PLANTILLAS_ENV:
        return False
    return any(fnmatch.fnmatchcase(nombre, patron) for patron in SECRETOS)


def es_workflow(ruta):
    ruta = str(ruta).replace("\\", "/")
    return "/.github/workflows/" in "/" + ruta + "/" or ruta.rstrip("/").endswith(".github/workflows")


def segmentos(comando):
    """Parte el comando en segmentos simples (por ;, &&, ||, |, &, saltos de línea y subcomandos)."""
    for crudo in SEPARADORES.split(comando):
        crudo = crudo.strip()
        if not crudo:
            continue
        try:
            yield crudo, shlex.split(crudo, comments=True)
        except ValueError:
            # atajo: comillas sin cerrar (p. ej. partidas por un separador dentro de comillas); se analiza por espacios.
            yield crudo, crudo.split()


def programa(palabras):
    """Quita asignaciones VAR=… y envoltorios (sudo, env, timeout…) y devuelve (programa, argumentos)."""
    i = 0
    while i < len(palabras):
        p = palabras[i]
        if ASIGNACION.match(p):
            i += 1
        elif os.path.basename(p) in ENVOLTORIOS:
            i += 1
            while i < len(palabras) and (palabras[i].startswith("-") or ASIGNACION.match(palabras[i])
                                         or re.fullmatch(r"\d+[smhd]?", palabras[i])):
                i += 1
        else:
            return os.path.basename(p), palabras[i + 1:]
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


def revisar_segmento(crudo, palabras, cwd, profundidad):
    prog, args = programa(palabras)
    if not prog:
        return None

    # bash -c "…" y similares: se revisa el texto interior.
    if prog in SHELLS or prog == "eval":
        if prog == "eval":
            return revisar_comando(" ".join(args), cwd, profundidad + 1)
        if "-c" in args and args.index("-c") + 1 < len(args):
            return revisar_comando(args[args.index("-c") + 1], cwd, profundidad + 1)
        scripts = [a for a in args if not a.startswith("-")]
        if scripts and os.path.basename(scripts[0]) == "deploy.sh":
            return bloqueo("despliegue", f"Se ejecuta «{scripts[0]}».")
    if prog in ("source", ".") and args and os.path.basename(args[0]) == "deploy.sh":
        return bloqueo("despliegue", f"Se ejecuta «{args[0]}».")
    if prog == "deploy.sh":
        return bloqueo("despliegue", f"Se ejecuta «{palabras[0]}».")

    if prog == "git":
        sub = [a for a in args if not a.startswith("-")]
        # git -C <dir> push …: la opción -C lleva valor.
        if "-C" in args:
            i = args.index("-C")
            sub = [a for a in args[:i] + args[i + 2:] if not a.startswith("-")]
        if sub and sub[0] == "push":
            return revisar_push(args[args.index("push") + 1:], cwd)
        if sub and sub[0] in ("rm", "mv", "checkout", "restore") and any(es_workflow(a) for a in args):
            return bloqueo("workflows", f"git {sub[0]} sobre .github/workflows.")

    if prog == "gh":
        sub = [a for a in args if not a.startswith("-")]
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

    # Secretos: cualquier argumento que nombre un archivo de secretos (cat .env, cp llave.pem …).
    for a in palabras:
        for parte in re.split(r"[=<>]", a):
            if es_secreto(parte):
                return bloqueo("secretos", f"El comando nombra «{parte}».")

    # Escrituras en .github/workflows desde la terminal.
    if any(es_workflow(a) for a in palabras):
        if prog in ESCRIBE_EN_ARCHIVOS or (prog in ("sed", "perl", "ruby") and any(
                a == "-i" or a.startswith("-i") or a.startswith("--in-place") or re.fullmatch(r"-[a-zA-Z]*i[a-zA-Z]*", a)
                for a in args)):
            return bloqueo("workflows", f"«{prog}» sobre .github/workflows.")
    if re.search(r">>?\s*['\"]?[^\s'\"]*\.github/workflows", crudo):
        return bloqueo("workflows", "Redirección hacia .github/workflows.")
    return None


def revisar_comando(comando, cwd, profundidad=0):
    if profundidad > 3 or not comando:
        return None
    for crudo, palabras in segmentos(comando):
        motivo = revisar_segmento(crudo, palabras, cwd, profundidad)
        if motivo:
            return motivo
    return None


def revisar_mcp(nombre):
    partes = nombre.split("__")
    servidor = partes[1].lower() if len(partes) > 2 else ""
    herramienta = "__".join(partes[2:]).lower() if len(partes) > 2 else nombre.lower()
    de_sheets = "sheet" in servidor or "sheet" in herramienta
    if not de_sheets:
        return None
    palabras = re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1_\2", "__".join(partes[2:])).lower())
    if any(p.startswith(v) for p in palabras for v in VERBOS_ESCRITURA):
        return bloqueo("sheets", f"Herramienta «{nombre}».")
    return None


def revisar(evento):
    nombre = evento.get("tool_name") or ""
    entrada = evento.get("tool_input") or {}
    cwd = evento.get("cwd") or os.getcwd()

    if nombre == "Bash":
        return revisar_comando(entrada.get("command") or "", cwd)
    if nombre in HERRAMIENTAS_DE_ARCHIVO:
        rutas = [entrada.get(k) for k in ("file_path", "notebook_path", "path") if entrada.get(k)]
        if nombre == "Glob" and entrada.get("pattern"):
            rutas.append(entrada["pattern"])
        for ruta in rutas:
            if es_secreto(ruta):
                return bloqueo("secretos", f"«{nombre}» sobre «{ruta}».")
            if nombre in HERRAMIENTAS_QUE_ESCRIBEN and es_workflow(ruta):
                return bloqueo("workflows", f"«{nombre}» sobre «{ruta}».")
        return None
    if nombre.startswith("mcp__"):
        return revisar_mcp(nombre)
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
