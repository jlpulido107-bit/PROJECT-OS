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
UUID = "03fab154-0aff-4017-8ed9-766462960f22"  # el conector de Sheets en la nube se llama mcp__<uuid>__…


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


    def test_conector_real_de_sheets_que_escribe(self):
        # H1 (ronda 1): en la nube el conector se llama mcp__<uuid>__… y su nombre no dice «sheet».
        for herramienta in ("update_values", "append_values", "batch_clear_values", "insert_dimension",
                            "update_formulas", "update_spreadsheet", "copy_sheet_to_another_spreadsheet"):
            with self.subTest(herramienta):
                self.bloquea(correr(f"mcp__{UUID}__{herramienta}", {}), "DEC-POS-005")

    def test_comandos_tras_palabras_del_shell(self):
        # H2 (ronda 1): then, do, {, !, sudo -u, bash -lc, git -c y gh -R.
        casos = (("if true; then git push origin main; fi", "DEC-POS-040, punto 5"),
                 ("for d in a; do clasp push; done", "DEC-POS-040, punto 4"),
                 ("if true; then ./deploy.sh; fi", "DEC-POS-036"),
                 ("if true; then gh pr merge 12; fi", "DEC-POS-033"),
                 ("{ git push origin main; }", "DEC-POS-040, punto 5"),
                 ("! git push --force origin claude/x", "DEC-POS-040, punto 5"),
                 ("sudo -u root git push origin main", "DEC-POS-040, punto 5"),
                 ("bash -lc 'git push origin main'", "DEC-POS-040, punto 5"),
                 ("sh -ec 'gh pr merge 12'", "DEC-POS-033"),
                 ("bash -l -c 'cd x && git push origin main'", "DEC-POS-040, punto 5"),
                 ("git -c k=v push origin main", "DEC-POS-040, punto 5"),
                 ("git -c k=v push --force origin claude/x", "DEC-POS-040, punto 5"),
                 ("gh -R o/r pr merge 12", "DEC-POS-033"),
                 ("gh pr -R o/r merge 12", "DEC-POS-033"),
                 ("echo \"$(git push origin main)\"", "DEC-POS-040, punto 5"),
                 ("git push --all origin", "DEC-POS-040, punto 5"),
                 ("python3 deploy.sh", "DEC-POS-036"),
                 ("cat deploy.sh | bash", "DEC-POS-036"),
                 ("bash <<EOF\ngit push origin main\nEOF", "DEC-POS-040, punto 5"))
        for c, dec in casos:
            with self.subTest(c):
                self.bloquea(bash(c), dec)

    def test_mcp_de_github(self):
        # H3 (ronda 1): fusionar y escribir en .github/workflows con el MCP de GitHub; GraphQL con variables.
        for nombre in ("mcp__github__merge_pull_request", "mcp__github__enable_pr_auto_merge"):
            with self.subTest(nombre):
                self.bloquea(correr(nombre, {"owner": "o", "repo": "r", "pullNumber": 1}), "DEC-POS-033")
        self.bloquea(correr("mcp__github__create_or_update_file", {"path": ".github/workflows/ci.yml"}),
                     "DEC-POS-036")
        self.bloquea(correr("mcp__github__push_files", {"files": [{"path": "README.md"},
                                                                   {"path": ".github/workflows/x.yml"}]}),
                     "DEC-POS-036")
        self.bloquea(bash("gh api graphql -f query='mutation($id:ID!){mergePullRequest(input:{pullRequestId:$id})"
                          "{clientMutationId}}' -f id=X"), "DEC-POS-033")

    def test_comodines_y_cd(self):
        # H4 (ronda 1): comodines hacia secretos, mayúsculas y cd hacia .github/workflows.
        for c in ("cat web/.env*", "cat .en?", "cat .ENV", "cd .github/workflows && rm ci.yml",
                  "cd .github && sed -i 's/a/b/' workflows/ci.yml"):
            with self.subTest(c):
                self.bloquea(bash(c), "DEC-POS-036" if "github" in c else "No registrar secretos")
        self.bloquea(correr("Grep", {"pattern": "x", "glob": ".env*"}), "No registrar secretos")
        self.bloquea(correr("Glob", {"pattern": "**/.env*"}), "No registrar secretos")

    # Ronda 2: regresiones de la ronda 1 que el DELTA encontró (H1 a H3).
    PELIGROSOS = (("git push origin main", "DEC-POS-040, punto 5"),
                  ("git push --force origin claude/x", "DEC-POS-040, punto 5"),
                  ("gh pr merge 12", "DEC-POS-033"), ("clasp push", "DEC-POS-040, punto 4"),
                  ("./deploy.sh", "DEC-POS-036"), ("rm .github/workflows/ci.yml", "DEC-POS-036"))

    def test_comilla_dentro_de_un_comentario(self):
        # H1: una comilla en un comentario no abre una cadena ni apaga la revisión de las líneas siguientes.
        for comentario in ("ls  # it's", "ls # don't push yet", 'ls # el "estado', "# it's\n", "ls # (sin cerrar"):
            for peligroso, dec in self.PELIGROSOS:
                c = f"{comentario}\n{peligroso}"
                with self.subTest(c):
                    self.bloquea(bash(c), dec)
        # Un # pegado a una palabra no es comentario: lo que sigue al ; se ejecuta.
        self.bloquea(bash("echo a#b; git push origin main"), "DEC-POS-040, punto 5")
        self.bloquea(bash("echo a\\ #b; git push origin main"), "DEC-POS-040, punto 5")

    def test_heredoc_mencionado_o_a_un_shell(self):
        # H2: «<<palabra» entre comillas no es un heredoc; un heredoc enviado a un shell por tubería se revisa.
        for linea in ("echo 'usa cat <<EOF'", "git log --grep '<<FIN'", 'echo "<<EOF"', "printf '%s' '<<-X'"):
            for peligroso, dec in self.PELIGROSOS:
                c = f"{linea}\n{peligroso}"
                with self.subTest(c):
                    self.bloquea(bash(c), dec)
        for c, dec in (("cat <<EOF | bash\ngit push origin main\nEOF", "DEC-POS-040, punto 5"),
                       ("cat <<'EOF' | sudo bash\n./deploy.sh\nEOF", "DEC-POS-036"),
                       ("cat <<EOF | sh -s\ngh pr merge 12\nEOF", "DEC-POS-033"),
                       ("cat <<EOF | \\\n  bash\nclasp push\nEOF", "DEC-POS-040, punto 4"),
                       ("cat <<EOF-1\nx\nEOF-1\ngit push origin main", "DEC-POS-040, punto 5"),
                       ("cat <<EOF > x.txt\n$(gh pr merge 12)\nEOF", "DEC-POS-033"),
                       ("cat <<EOF\nsin cierre\ngit push origin main", "DEC-POS-040, punto 5"),
                       ("cat <<\ngit push origin main", "DEC-POS-040, punto 5"),
                       ("bash -c \"$(cat <<'EOF'\ngit push origin main\nEOF\n)\"", "DEC-POS-040, punto 5")):
            with self.subTest(c):
                self.bloquea(bash(c), dec)

    def test_shell_con_opciones_con_valor(self):
        # H3: -o, -O y grupos que terminan en o (-euo pipefail) llevan valor; el texto de -c se revisa igual.
        for shell in ("bash -euo pipefail -c", "sh -o errexit -c", "bash -O extglob -c", "bash +o history -c",
                      "bash --rcfile x -c", "bash -o pipefail -e -c", "sudo bash -euo pipefail -c"):
            for peligroso, dec in self.PELIGROSOS:
                c = f"{shell} '{peligroso}'"
                with self.subTest(c):
                    self.bloquea(bash(c), dec)
        self.bloquea(bash("bash -o errexit deploy.sh"), "DEC-POS-036")

    def test_comillas_sin_cerrar_fallan_cerrado(self):
        # Si el texto queda con una comilla o un paréntesis sin cerrar, se revisa por partes.
        for c, dec in (("echo 'sin cerrar\ngit push origin main", "DEC-POS-040, punto 5"),
                       ('echo "x $(gh pr merge 12', "DEC-POS-033")):
            with self.subTest(c):
                self.bloquea(bash(c), dec)

    def test_tool_input_que_no_es_objeto(self):
        self.pasa(correr("Bash", "no es un objeto"))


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

    def test_lectura_del_conector_real_de_sheets(self):
        for herramienta in ("get_values", "get_spreadsheet", "get_sheet_settings"):
            with self.subTest(herramienta):
                self.pasa(correr(f"mcp__{UUID}__{herramienta}", {}))
        self.pasa(correr("mcp__github__get_file_contents", {"path": ".github/workflows/ci.yml"}))
        self.pasa(correr("mcp__github__create_or_update_file", {"path": "docs/x.md"}))

    def test_solo_mencionan_el_texto(self):
        # H5 (ronda 1): nombrar .env o deploy.sh no es leerlos ni ejecutarlos.
        for c in ("grep -rn '.env' docs", "grep -rn '\\.pem' docs", "echo .env >> .gitignore",
                  "git commit -m 'no versionar .env; gh pr merge lo hace el propietario'",
                  "git commit -am \"quita credentials.json del ejemplo\"", "bash -n deploy.sh",
                  "cp .github/workflows/ci.yml /tmp/ci.yml", "cat web/.env.local.example", "ls *",
                  "cat > notas.md <<'EOF'\nnunca leas .env ni corras deploy.sh\nEOF",
                  "grep mergePullRequest docs/operacion.md", "timeout 60 git push -u origin claude/x",
                  "nice -n 5 git push origin claude/x"):
            with self.subTest(c):
                self.pasa(bash(c))

    def test_heredocs_comentarios_y_listados(self):
        # Ronda 2: commits con heredoc (con comillas en el cuerpo), comentarios con comillas y bloqueos de más (H4).
        for c in ("git commit -m \"$(cat <<'EOF'\nTítulo: it's fine\n\nno corras deploy.sh ni gh pr merge\nEOF\n)\"",
                  "git commit -F - <<'EOF'\nno versionar .env; \"comilla\nEOF",
                  "cat > notas.md <<'EOF'\ngit push origin main\nEOF\ngit push -u origin claude/x",
                  "ls  # it's\ngit push -u origin claude/x", "bash -n deploy.sh  # don't run it",
                  "echo 'usa cat <<EOF'\ngit status", "cat <<<'git push origin main'",
                  "bash -euo pipefail -c 'git push -u origin claude/x'",
                  "ls c*", "ls x*", "ls i*", "ls -a .*", "ls web/src/lib/c*",
                  "jq -r '.[] | .key' x.json", "jq --arg k v '.key' x.json",
                  "gh api repos/o/r/pulls --jq '.[] | .key'", "gh api repos/o/r -q '.key'"):
            with self.subTest(c):
                self.pasa(bash(c))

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
