"""Comprueba destinos de enlaces Markdown relativos y sus anclas `#` (ORD-POS-200), sin usar red."""
import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
# Plantillas que se copian a la raíz de OTROS repositorios (SIGSAH, RADAROS): sus enlaces relativos apuntan a archivos
# de ese repositorio (README.md, CLAUDE.md) y solo son válidos allá. Se excluyen las subcarpetas, no su README.
TEMPLATE_DIRS = ("delegacion-codex",)
# Primero reconoce código inline para no interpretar sus ejemplos como enlaces.
TOKENS = re.compile(
    r"(?P<code>`+)(?:(?!(?P=code)).)*?(?P=code)"
    r'|(?<!!)\[[^\]\n]*\]\(\s*(?:<(?P<angle>[^>\n]+)>|'
    r'(?P<path>[^\s)]+))(?:\s+"[^"\n]*")?\s*\)'
)


def prose_lines(document):
    """(número, línea) del documento fuera de los bloques de código cercados."""
    fence = None
    for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence is not None:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        yield number, line


def link_destinations(document):
    """(línea, destino, url) de cada enlace Markdown fuera del código."""
    for number, line in prose_lines(document):
        for match in TOKENS.finditer(line):
            if not match.group("code"):
                destination = match.group("angle") or match.group("path")
                yield number, destination, urlsplit(destination)


def broken_links(document):
    """Devuelve (línea, destino) para archivos inexistentes respecto al documento."""
    broken = []
    for number, destination, url in link_destinations(document):
        # También excluye mailto:, URLs //host y anclas del propio documento.
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            continue
        target = document.parent / unquote(url.path)
        if not target.is_file():
            broken.append((number, destination))
    return broken


def heading_anchors(document):
    """Las anclas que GitHub da a los títulos `#` del documento: texto visible en minúsculas, sin signos salvo `-` y
    `_`, espacios como `-` y `-1`, `-2`… para los títulos repetidos. También las de `<a id>` o `<a name>`."""
    anchors, seen = set(), {}
    for _, line in prose_lines(document):
        anchors.update(re.findall(r"<a\s+(?:id|name)=\"([^\"]+)\"", line))
        heading = re.match(r"^ {0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$", line)
        if not heading:
            continue
        text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading[1]).replace("`", "")
        slug = re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")
        repeticiones = seen.get(slug, 0)
        seen[slug] = repeticiones + 1
        anchors.add(slug if repeticiones == 0 else f"{slug}-{repeticiones}")
    return anchors


def broken_anchors(document):
    """Devuelve (línea, destino) para anclas `#` que no existen en el Markdown al que apuntan (el propio documento
    si el enlace es solo `#ancla`). Los archivos inexistentes y los que no son .md los deja a broken_links."""
    broken = []
    for number, destination, url in link_destinations(document):
        if url.scheme or url.netloc or not url.fragment or url.path.startswith("/"):
            continue
        target = document.parent / unquote(url.path) if url.path else document
        if target.suffix == ".md" and target.is_file() and unquote(url.fragment) not in heading_anchors(target):
            broken.append((number, destination))
    return broken


def docs_documents(docs):
    """Documentos de docs/ a revisar: todos menos los que viven en subcarpetas de TEMPLATE_DIRS."""
    documents = []
    for document in sorted(docs.rglob("*.md")):
        parts = document.relative_to(docs).parts
        if len(parts) > 2 and parts[0] in TEMPLATE_DIRS:
            continue
        documents.append(document)
    return documents


def agent_documents(root):
    """Instrucciones de agentes fuera de docs/ (ORD-POS-195): AGENTS.md, CLAUDE.md y .claude/skills/*/SKILL.md."""
    documents = [root / name for name in ("AGENTS.md", "CLAUDE.md") if (root / name).is_file()]
    return documents + sorted((root / ".claude" / "skills").glob("*/SKILL.md"))


class TestDocsLinks(unittest.TestCase):
    def test_anchors_in_docs_agents_claude_and_skills(self):
        # ORD-POS-200 (H4 del SEGUNDO de #426): un ancla rota en docs/, AGENTS.md, CLAUDE.md o una skill hace fallar.
        documents = docs_documents(ROOT / "docs") + agent_documents(ROOT)
        broken = [
            f"{doc.relative_to(ROOT).as_posix()}:{line}: {destination}"
            for doc in documents
            for line, destination in broken_anchors(doc)
        ]
        self.assertEqual(broken, [], "Anclas rotas:\n" + "\n".join(broken))

    def test_heading_anchors_like_github(self):
        with tempfile.TemporaryDirectory() as directory:
            doc = Path(directory) / "guia.md"
            doc.write_text(
                "# Política de revisión por riesgo (DEC-POS-003, vigente con DEC-POS-008)\n"
                "## 16. Lectura de encargos por Antigravity (ORD-POS-185, DEC-POS-052)\n"
                "## `pm-alta.sh` y [enlace](otro.md) «comillas»\n"
                "## Repetido\n## Repetido\n"
                '<a id="ancla-html"></a>\n'
                "```md\n# Dentro de código\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(heading_anchors(doc), {
                "política-de-revisión-por-riesgo-dec-pos-003-vigente-con-dec-pos-008",
                "16-lectura-de-encargos-por-antigravity-ord-pos-185-dec-pos-052",
                "pm-altash-y-enlace-comillas", "repetido", "repetido-1", "ancla-html"})

    def test_detects_broken_anchors_in_other_and_same_document(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "destino.md").write_text("## Sección buena\n", encoding="utf-8")
            (root / "script.sh").write_text("echo\n", encoding="utf-8")
            doc = root / "index.md"
            doc.write_text(
                "# Índice\n"
                "[Bien](destino.md#sección-buena)\n"
                "[Codificada](destino.md#secci%C3%B3n-buena)\n"
                "[Rota](destino.md#sección-mala)\n"
                "[Propia](#índice)\n"
                "[Propia rota](#otra)\n"
                "[No es Markdown](script.sh#L1)\n"
                "[Externa](https://example.com/x.md#nada)\n"
                "`[Ejemplo](destino.md#nada)`\n"
                "[Sin archivo](falta.md#nada)\n",
                encoding="utf-8",
            )
            self.assertEqual(broken_anchors(doc), [(4, "destino.md#sección-mala"), (6, "#otra")])
            self.assertEqual(broken_links(doc), [(10, "falta.md#nada")])

    def test_agent_instruction_links(self):
        documents = agent_documents(ROOT)
        nombres = [doc.relative_to(ROOT).as_posix() for doc in documents]
        for esperado in ("AGENTS.md", "CLAUDE.md", ".claude/skills/ejecutar-orden/SKILL.md"):
            self.assertIn(esperado, nombres)
        broken = [
            f"{doc.relative_to(ROOT).as_posix()}:{line}: {destination}"
            for doc in documents
            for line, destination in broken_links(doc)
        ]
        self.assertEqual(broken, [], "Enlaces relativos rotos:\n" + "\n".join(broken))

    def test_agent_documents_finds_root_files_and_skills(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".claude" / "skills" / "una").mkdir(parents=True)
            (root / ".claude" / "skills" / "una" / "SKILL.md").write_text("[Roto](falta.md)\n", encoding="utf-8")
            (root / ".claude" / "skills" / "una" / "otra.md").write_text("[Roto](falta.md)\n", encoding="utf-8")
            (root / "AGENTS.md").write_text("[Bien](CLAUDE.md)\n[Roto](docs/falta.md)\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            documentos = agent_documents(root)
            self.assertEqual([d.relative_to(root).as_posix() for d in documentos],
                             ["AGENTS.md", "CLAUDE.md", ".claude/skills/una/SKILL.md"])
            self.assertEqual([broken_links(d) for d in documentos], [[(2, "docs/falta.md")], [], [(1, "falta.md")]])

    def test_docs_links(self):
        documents = docs_documents(ROOT / "docs")
        self.assertTrue(documents, "No se encontraron documentos en docs/")
        broken = [
            f"{doc.relative_to(ROOT).as_posix()}:{line}: {destination}"
            for doc in documents
            for line, destination in broken_links(doc)
        ]
        self.assertEqual(broken, [], "Enlaces relativos rotos:\n" + "\n".join(broken))

    def test_template_exclusion_only_skips_template_subfolders(self):
        with tempfile.TemporaryDirectory() as directory:
            docs = Path(directory) / "docs"
            (docs / "delegacion-codex" / "radaros").mkdir(parents=True)
            (docs / "delegacion-codex" / "radaros" / "AGENTS.md").write_text("[R](README.md)\n", encoding="utf-8")
            (docs / "delegacion-codex" / "README.md").write_text("[Roto](falta.md)\n", encoding="utf-8")
            (docs / "guia.md").write_text("[Roto](falta.md)\n", encoding="utf-8")
            revisados = [d.relative_to(docs).as_posix() for d in docs_documents(docs)]
            self.assertEqual(revisados, ["delegacion-codex/README.md", "guia.md"])
            self.assertEqual([broken_links(d) for d in docs_documents(docs)], [[(1, "falta.md")], [(1, "falta.md")]])

    def test_detects_missing_files_with_and_without_anchor(self):
        with tempfile.TemporaryDirectory() as directory:
            doc = Path(directory) / "index.md"
            doc.write_text("[Uno](missing.md)\n[Dos](missing.md#seccion)\n", encoding="utf-8")
            self.assertEqual(broken_links(doc), [(1, "missing.md"), (2, "missing.md#seccion")])

    def test_resolves_relative_paths_and_ignores_anchor_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "archivo con espacio.md").touch()
            doc = root / "docs" / "index.md"
            doc.write_text(
                '[Archivo](../archivo%20con%20espacio.md#sin-validar)\n'
                '[Otro](<../archivo con espacio.md>)\n'
                '[Con título](../archivo%20con%20espacio.md "Descripción")\n',
                encoding="utf-8",
            )
            self.assertEqual(broken_links(doc), [])

    def test_ignores_external_links_and_code_examples(self):
        with tempfile.TemporaryDirectory() as directory:
            doc = Path(directory) / "index.md"
            doc.write_text(
                '[HTTP](http://example.com/missing.md)\n'
                '[HTTPS](https://example.com/missing.md)\n'
                '[Local](#seccion)\n'
                '`[Ejemplo](missing.md)`\n'
                '```md\n[Ejemplo](missing.md)\n```\n'
                '~~~md\n[Ejemplo](missing.md)\n~~~\n',
                encoding="utf-8",
            )
            self.assertEqual(broken_links(doc), [])


if __name__ == "__main__":
    unittest.main()
