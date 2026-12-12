"""Comprueba destinos de enlaces Markdown relativos, sin validar anclas ni usar red."""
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


def broken_links(document):
    """Devuelve (línea, destino) para archivos inexistentes respecto al documento."""
    broken = []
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
        for match in TOKENS.finditer(line):
            if match.group("code"):
                continue
            destination = match.group("angle") or match.group("path")
            url = urlsplit(destination)
            # También excluye mailto:, URLs //host y anclas del propio documento.
            if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
                continue
            target = document.parent / unquote(url.path)
            if not target.is_file():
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
