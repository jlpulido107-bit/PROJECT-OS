"""Barandales como hook PreToolUse (ORD-POS-189): casos que se bloquean y casos que deben pasar."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".claude" / "hooks" / "barandales.py"
SETTINGS = ROOT / ".claude" / "settings.json"


def correr(tool_name, tool_input, cwd=None):
    evento = {"hook_event_name": "PreToolUse", "tool_name": tool_name, "tool_input": tool_input,
              "cwd": str(cwd or ROOT)}
    return subprocess.run(["python3", str(SCRIPT)], input=json.dumps(evento), capture_output=True, text=True,
                          timeout=30)


def bash(comando, cwd=None):
    return correr("Bash", {"command": comando}, cwd)


class Base(unittest.TestCase):
    def bloquea(self, r, dec):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("Bloqueado por un barandal de PROJECT-OS", r.stderr)
        self.assertIn(dec, r.stderr)

    def pasa(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout + r.stderr, "")


class TestBloqueados(Base):
    def test_push_a_main(self):
        for c in ("git push origin main", "git push -u origin HEAD:main", "git push origin claude/x:refs/heads/main",
                  "cd web && git push origin main", "bash -c 'git push origin main'"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-040, punto 5")

    def test_push_sin_refspec_desde_main(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            self.bloquea(bash("git push", cwd=d), "DEC-POS-040")
            self.bloquea(bash("git push origin HEAD", cwd=d), "DEC-POS-040")

    def test_push_forzado(self):
        for c in ("git push --force origin claude/x", "git push -f origin claude/x", "git push -uf origin claude/x",
                  "git push --force-with-lease origin claude/x", "git push origin +claude/x", "git push --mirror"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-040, punto 5")

    def test_fusiones(self):
        for c in ("gh pr merge 12 --merge", "gh api -X PUT repos/o/r/pulls/12/merge",
                  "gh api -X POST repos/o/r/merges -f base=main -f head=x",
                  "gh api -X PUT repos/o/r/pulls/12/ccr/auto_merge -f merge_method=squash",
                  "curl -X PUT https://api.github.com/repos/o/r/pulls/3/merge"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-033")

    def test_workflows(self):
        for herramienta in ("Edit", "Write", "MultiEdit"):
            self.bloquea(correr(herramienta, {"file_path": str(ROOT / ".github/workflows/ci.yml")}), "DEC-POS-036")
        self.bloquea(correr("NotebookEdit", {"notebook_path": ".github/workflows/x.ipynb"}), "DEC-POS-036")
        for c in ("echo x > .github/workflows/ci.yml", "sed -i 's/a/b/' .github/workflows/ci.yml",
                  "cp otro.yml .github/workflows/", "rm .github/workflows/ci.yml", "git rm .github/workflows/ci.yml",
                  "cat a | tee .github/workflows/ci.yml"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-036")

    def test_despliegue(self):
        for c in ("bash web/deploy/cloudrun/deploy.sh", "./web/deploy/cloudrun/deploy.sh", "sh deploy.sh --x",
                  "cd web/deploy/cloudrun && ./deploy.sh", "FOO=1 bash deploy.sh", "source deploy.sh",
                  "gcloud run deploy dashboard --image x", "gcloud beta run deploy x", "sudo gcloud run deploy x"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-036")

    def test_clasp_push(self):
        for c in ("clasp push", "npx clasp push -f", "npx @google/clasp push", "cd SIMPLE && clasp push"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-040, punto 4")

    def test_secretos(self):
        for herramienta, entrada in (("Read", {"file_path": "/repo/.env"}), ("Read", {"file_path": "web/.env.local"}),
                                     ("Write", {"file_path": "credentials.json"}),
                                     ("Edit", {"file_path": "/x/credentials-sa.json"}),
                                     ("Read", {"file_path": "/home/u/.ssh/id_rsa"}),
                                     ("Read", {"file_path": "llave.pem"}), ("Grep", {"path": ".env", "pattern": "x"}),
                                     ("Glob", {"pattern": "**/credentials*.json"})):
            with self.subTest(entrada):
                self.bloquea(correr(herramienta, entrada), "No registrar secretos")
        for c in ("cat .env", "grep TOKEN web/.env", "cp credentials.json /tmp/", "source .env",
                  "python3 x.py --key=llave.key", "echo x >> .env"):
            with self.subTest(c):
                self.bloquea(bash(c), "No registrar secretos")

    def test_conector_de_sheets_que_escribe(self):
        for nombre in ("mcp__google_sheets__update_values", "mcp__claude_ai_Google_Sheets__append_rows",
                       "mcp__sheets__batchUpdate", "mcp__google_drive__create_spreadsheet",
                       "mcp__sheets__clear_range", "mcp__sheets__delete_sheet"):
            with self.subTest(nombre):
                self.bloquea(correr(nombre, {}), "DEC-POS-005")


class TestPasan(Base):
    def test_push_a_rama_claude(self):
        for c in ("git push -u origin claude/confident-planck-rh26d0", "git push origin HEAD:claude/x",
                  "git push -u origin claude/x && gh api repos/o/r/pulls -f title=x"):
            with self.subTest(c):
                self.pasa(bash(c))

    def test_grep_deploy_sh_y_lecturas(self):
        for c in ("grep -n DEPLOY web/deploy/cloudrun/deploy.sh", "grep deploy.sh -r docs",
                  "cat web/deploy/cloudrun/deploy.sh", "git log -- web/deploy/cloudrun/deploy.sh",
                  "cat .github/workflows/ci.yml", "ls .github/workflows", "git diff -- .github/workflows",
                  "gcloud run services describe x", "clasp pull", "cat .env.example",
                  "gh pr view 3", "gh api repos/o/r/pulls/12",
                  "git commit -m 'menciona gh pr merge y deploy.sh'", "python -m unittest discover -s tests"):
            with self.subTest(c):
                self.pasa(bash(c))

    def test_lectura_del_conector_de_sheets(self):
        for nombre in ("mcp__google_sheets__get_values", "mcp__claude_ai_Google_Sheets__read_range",
                       "mcp__sheets__list_sheets", "mcp__google_sheets__search_spreadsheets",
                       "mcp__google_drive__read_file_content", "mcp__github__create_issue"):
            with self.subTest(nombre):
                self.pasa(correr(nombre, {}))

    def test_archivos_normales(self):
        self.pasa(correr("Read", {"file_path": str(ROOT / ".github/workflows/ci.yml")}))
        self.pasa(correr("Edit", {"file_path": str(ROOT / "docs/operacion.md")}))
        self.pasa(correr("Write", {"file_path": str(ROOT / "web/deploy/github/x.yml")}))
        self.pasa(correr("Read", {"file_path": str(ROOT / "docs/mac/managed-settings.plantilla.json")}))

    def test_entrada_invalida_no_bloquea(self):
        r = subprocess.run(["python3", str(SCRIPT)], input="no es json", capture_output=True, text=True, timeout=30)
        self.pasa(r)


class TestSettings(unittest.TestCase):
    def test_hook_y_bloqueo_de_escrituras_configurados(self):
        ajustes = json.loads(SETTINGS.read_text(encoding="utf-8"))
        self.assertIs(ajustes["permissions"]["blockWritesOutsideWorkingDirectories"], True)
        grupos = ajustes["hooks"]["PreToolUse"]
        self.assertEqual(len(grupos), 1)
        import re
        matcher = re.compile(grupos[0]["matcher"])
        for nombre in ("Bash", "Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob",
                       "mcp__google_sheets__update_values"):
            self.assertTrue(matcher.search(nombre), nombre)
        self.assertFalse(matcher.search("WebFetch"))
        comando = grupos[0]["hooks"][0]["command"]
        self.assertIn(".claude/hooks/barandales.py", comando)
        self.assertTrue(SCRIPT.exists())


if __name__ == "__main__":
    unittest.main()
