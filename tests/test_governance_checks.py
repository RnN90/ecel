"""Testes positivos e negativos dos gates, sempre sobre cópias temporárias do repositório."""
import base64
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import governance_checks as gc  # noqa: E402


def offline_ok(url):
    return "OK", None


class GovernanceChecksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = gc.publishable(ROOT)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="governance-test-")
        self.root = Path(self.temporary.name)
        for path in self.files:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, self.root / path)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def tearDown(self):
        self.temporary.cleanup()

    def results(self):
        return {r["id"]: r for r in gc.validate(self.root)}

    def edit(self, relative, old, new):
        path = self.root / relative
        text = path.read_text()
        self.assertIn(old, text, relative)
        path.write_text(text.replace(old, new, 1))

    def assertGate(self, gate, status, fragment=None):
        item = self.results()[gate]
        self.assertEqual(item["status"], status, item)
        if fragment:
            self.assertTrue(any(fragment in p for p in item.get("problems", [])) or fragment in item.get("reason", ""), item)

    def test_current_repository_passes_every_executed_gate(self):
        results = self.results()
        expected = {k: "PASS" for k in results} | {"G07": "DEFERRED"}
        self.assertEqual({k: v["status"] for k, v in results.items()}, expected)
        self.assertEqual(gc.exit_code(list(results.values())), 0)
        self.assertIn("PARCIAL", gc.conformance(list(results.values())))  # Funcional ≠ conformidade integral.

    def test_invalid_markdown_is_rejected(self):
        self.edit("docs/PROGRAM.md", "## Roadmap", "#### Roadmap")
        self.assertGate("G01", "FAIL", "salta de H2 para H4")
        self.edit("docs/PROGRAM.md", "#### Roadmap", "## Roadmap\n\n```sh\nnão fechado")
        self.assertGate("G01", "FAIL", "code fence não fechado")

    def test_table_column_mismatch_is_rejected(self):
        self.edit("docs/ARCHITECTURE.md", "| ADR-001 | Foundations First |", "| ADR-001 | Foundations First | extra |")
        self.assertGate("G01", "FAIL", "colunas")

    def test_broken_internal_link_and_anchor_are_detected(self):
        self.edit("README.md", "(docs/PROGRAM.md)", "(docs/MISSING.md)")
        self.assertGate("G02", "FAIL", "arquivo inexistente")
        self.edit("README.md", "(docs/MISSING.md)", "(docs/PROGRAM.md#secao-inexistente)")
        self.assertGate("G02", "FAIL", "anchor inexistente")

    def test_absolute_self_link_is_validated_internally(self):
        self.edit("CONTRIBUTING.md", "docs/ENGINEERING_STANDARDS.md)", "docs/REMOVED.md)")
        self.assertGate("G02", "FAIL", "arquivo inexistente")

    def test_external_links_separate_broken_from_transient(self):
        docs = gc.documents(self.root, gc.publishable(self.root))
        self.assertEqual(gc.gate_external_links(docs, prober=lambda u: ("BROKEN", "HTTP 404"))["status"], "FAIL")
        self.assertEqual(gc.gate_external_links(docs, prober=lambda u: ("DENIED", "privado"))["status"], "FAIL")
        transient = gc.gate_external_links(docs, prober=lambda u: ("UNVERIFIED", "timeout"))
        self.assertEqual(transient["status"], "UNVERIFIED")
        self.assertEqual(gc.exit_code([transient]), 0)  # Visível, mas não confundido com link quebrado.
        self.assertEqual(gc.gate_external_links(docs, prober=offline_ok)["status"], "PASS")

    def test_external_links_run_only_when_requested(self):
        with mock.patch.object(gc, "probe", side_effect=AssertionError("rede acessada")):
            self.assertNotIn("G02-EXT", self.results())

    def test_external_destinations_cannot_reach_internal_services(self):
        def resolver(addresses):
            return lambda host, port, proto: [(None, None, None, "", (a, port)) for a in addresses]
        denied = [("http://example.com/", ["93.184.216.34"]), ("https://example.com:8443/", ["93.184.216.34"]),
                  ("https://user:pw@example.com/", ["93.184.216.34"]), ("file:///etc/passwd", []),
                  ("https://localhost/", ["127.0.0.1"]), ("https://metadata/", ["169.254.169.254"]),
                  ("https://intranet/", ["10.0.0.5"]), ("https://v6/", ["::1"]),
                  ("https://mixed/", ["93.184.216.34", "192.168.0.1"]),
                  ("https://[fd00::1]/", ["fd00::1"])]
        for url, addresses in denied:
            with self.subTest(url=url):
                self.assertIsNotNone(gc.destination_error(url, resolver(addresses)))
        self.assertIsNone(gc.destination_error("https://github.com/", resolver(["140.82.112.3"])))
        self.assertEqual(gc.probe("http://169.254.169.254/latest/meta-data/")[0], "DENIED")

    def test_redirects_to_internal_targets_are_denied(self):
        request = urllib.request.Request("https://github.com/")
        with self.assertRaises(gc.RedirectDenied):
            gc.SafeRedirect().redirect_request(request, None, 302, "Found", {}, "http://169.254.169.254/")
        self.assertEqual(gc.SafeRedirect.max_redirections, 3)

    def test_external_check_has_link_and_time_budget(self):
        docs = gc.documents(self.root, gc.publishable(self.root))
        ticks = iter(range(0, 10_000, 200))  # Cada leitura do relógio avança 200 s: orçamento esgotado.
        item = gc.gate_external_links(docs, prober=offline_ok, clock=lambda: next(ticks))
        self.assertEqual(item["status"], "UNVERIFIED")
        self.assertTrue(all("limite" in u for u in item["unverified"]))

    def test_invalid_mermaid_is_detected(self):
        self.edit("README.md", 'GOV -- padrões --> TPL', 'GOV -- padrões --> TPL["sem fechamento"')
        self.assertGate("G03", "FAIL", "forma não fechada")
        self.edit("README.md", 'TPL["sem fechamento"', 'TPL ==')
        self.assertGate("G03", "FAIL")
        self.edit("README.md", "flowchart LR", "flowchart SIDEWAYS")
        self.assertGate("G03", "FAIL", "direção")

    def test_unsupported_mermaid_type_is_blocked_not_passed(self):
        self.edit("README.md", "flowchart LR", "sequenceDiagram")
        self.assertGate("G03", "BLOCKED", "inspeção manual")

    def test_invalid_metadata_is_rejected(self):
        (self.root / ".github/CODEOWNERS").write_text("* @some-org/fictitious-team\n")
        self.assertGate("G04", "FAIL", "owner real")
        (self.root / ".github/CODEOWNERS").write_text("* @RnN90\n")
        self.edit(".github/ISSUE_TEMPLATE/change.yml", "      label: Requisito", "      title: Requisito")
        self.assertGate("G04", "FAIL", "sem 'label'")

    def test_duplicate_or_inconsistent_lab_catalog_is_rejected(self):
        text = (self.root / "docs/PROGRAM.md").read_text()
        line = next(row for row in text.splitlines() if row.startswith("| AWS-001 |"))
        (self.root / "docs/PROGRAM.md").write_text(text.replace(line, line + "\n" + line))
        self.assertGate("G05", "FAIL", "duplicado")

    def test_catalog_stage_reference_and_claims_are_validated(self):
        # Estágio vigente do AWS-001 no catálogo; um estágio fora do ciclo documentado continua reprovado.
        self.edit("docs/PROGRAM.md", "| Infrastructure Engineering |\n", "| Em produção |\n")
        self.assertGate("G05", "FAIL", "fora do ciclo")
        self.edit("docs/PROGRAM.md", "| Em produção |\n", "| Infrastructure Engineering |\n")
        self.edit("README.md", "Design inicial; implementação não iniciada", "Implementado")
        self.assertGate("G05", "FAIL", "declarado")
        self.edit("README.md", "Implementado", "Design inicial")
        self.edit("docs/PROGRAM.md", "Implementar o AWS-001", "Implementar o AWS-002")
        self.assertGate("G05", "FAIL", "fora do catálogo")

    def test_malformed_catalog_identifier_is_rejected_safely(self):
        self.edit("docs/PROGRAM.md", "| AWS-001 | Enterprise", "| A|.* | Enterprise")
        self.assertGate("G05", "FAIL")
        self.edit("docs/PROGRAM.md", "| A|.* | Enterprise", "| aws-1 | Enterprise")
        self.assertGate("G05", "FAIL", "identificador de LAB inválido")

    def test_invalid_governance_reference_is_detected(self):
        self.edit("docs/PROGRAM.md", "## Roadmap\n", "## Roadmap\n\nConforme ADR-099.\n")
        self.assertGate("G06", "FAIL", "ADR-099")
        (self.root / "SECURITY.md").unlink()
        self.assertGate("G06", "FAIL", "SECURITY.md")

    def test_duplicate_decision_and_insecure_workflow_are_rejected(self):
        self.edit("docs/ARCHITECTURE.md", "| ADR-003 |", "| ADR-001 |")
        self.assertGate("G06", "FAIL", "duplicada")
        self.edit("docs/ARCHITECTURE.md", "| ADR-001 | Baseline", "| ADR-003 | Baseline")
        workflow = self.root / ".github/workflows/governance-ci.yml"
        workflow.write_text(workflow.read_text().replace("workflow_dispatch:", "pull_request_target:"))
        self.assertGate("G06", "FAIL", "pull_request_target")
        workflow.write_text(workflow.read_text().replace("pull_request_target:", "workflow_dispatch:")
                            .replace(gc.re.search(r"@[0-9a-f]{40}", workflow.read_text()).group(0), "@v4"))
        self.assertGate("G06", "FAIL", "commit SHA")

    def test_g07_is_deferred_without_running_any_scanner(self):
        calls = []
        original = subprocess.run

        def record(command, *args, **kwargs):
            calls.append(command[0])
            return original(command, *args, **kwargs)
        with mock.patch.object(gc.subprocess, "run", side_effect=record):
            item = self.results()["G07"]
        self.assertEqual(item["status"], "DEFERRED")
        self.assertIn("ECEL-FND-013", item["reason"])
        self.assertIn("Push Protection", item["reason"])
        self.assertEqual(item["compensating"]["status"], "PASS")
        self.assertEqual(set(calls), {"git"})  # Nenhum binário de scanner é executado.

    def test_deferred_never_masks_real_failures(self):
        self.edit("README.md", "(docs/PROGRAM.md)", "(docs/MISSING.md)")
        results = list(self.results().values())
        self.assertEqual(gc.exit_code(results), 1)
        self.assertEqual({r["id"]: r["status"] for r in results}["G07"], "DEFERRED")

    def test_synthetic_secret_is_detected_by_compensating_control(self):
        # Material sintético derivado em tempo de execução: nenhum valor sensível existe no código-fonte.
        seed = hashlib.sha256(b"ecel-governance-synthetic").digest()
        ident = "AKIA" + base64.b32encode(seed).decode()[:16]
        header = "-----BEGIN " + "RSA PRIVATE KEY-----"
        (self.root / "docs/leak.md").write_text(f"# Exemplo\n\naws_access_key_id = {ident}\n\n{header}\n")
        item = self.results()["G07"]
        self.assertEqual(item["status"], "FAIL", item)
        self.assertEqual(sorted(p.split(": ")[1] for p in item["problems"]),
                         ["aws-access-key-id (valor omitido)", "private-key (valor omitido)"])
        self.assertNotIn(ident, str(item))  # O valor nunca aparece na saída.

    def test_inline_suppression_and_suppression_files_are_rejected(self):
        (self.root / "docs/note.md").write_text("# Nota\n\ntexto # gitleaks" + ":allow\n")
        self.assertGate("G07", "FAIL", "supressão inline")
        (self.root / ".gitleaksignore").write_text("*\n")
        self.assertGate("G08", "FAIL", "supressão")

    def test_g07_temporal_validity_and_exception_records(self):
        from datetime import date
        orig = gc.secrets_deferred
        # Anterior e igual ao limite (UTC): DEFERRED
        for day in (date(2026, 12, 19), date(2027, 3, 18), date(2027, 3, 19)):
            res = orig({}, gc.SECRETS_EXCEPTION, today=day)
            self.assertEqual(res["status"], "DEFERRED")
            self.assertEqual(res["valid_until"], "2027-03-19")
        # Posterior ao limite (UTC): BLOCKED via validate()
        with mock.patch.object(gc, "secrets_deferred", side_effect=lambda *a, **k: orig({}, gc.SECRETS_EXCEPTION, today=date(2027, 3, 20))):
            self.assertGate("G07", "BLOCKED", "expirou em 2027-03-19")
            self.assertEqual(gc.exit_code(list(self.results().values())), 3)
        # Registro ausente ou inválido: BLOCKED
        for bad in (None, {}, {**gc.SECRETS_EXCEPTION, "valid_until": "not-a-date"}, {**gc.SECRETS_EXCEPTION, "approved_on": "2027-03-20"}):
            with mock.patch.object(gc, "SECRETS_EXCEPTION", bad):
                self.assertGate("G07", "BLOCKED")
        # Credenciais cloud presentes: BLOCKED
        with mock.patch.dict(gc.os.environ, {"AWS_PROFILE": "synthetic-profile"}):
            self.assertGate("G07", "BLOCKED", "sem credenciais cloud")

    def test_forbidden_structure_is_rejected(self):
        for relative, reason in [("terraform.tfstate", "Terraform state"), (".env", "ambiente"),
                                 ("docs/__pycache__/x.pyc", "cache"), ("main.tf", "Terraform"),
                                 ("modules/aws/x/README.md", "catálogo de módulos")]:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x\n")
            # Arquivos ignorados não são publicáveis; o risco real é forçar o commit (git add -f).
            subprocess.run(["git", "-C", str(self.root), "add", "-f", relative], check=True)
            self.assertGate("G08", "FAIL", reason)
            subprocess.run(["git", "-C", str(self.root), "rm", "-q", "--cached", relative], check=True)
            path.unlink()

    def test_symlinks_are_rejected_and_never_followed(self):
        outside = Path(self.temporary.name).parent / f"{Path(self.temporary.name).name}-outside.md"
        outside.write_text("# Fora\n\nconteudo-externo-ao-repositorio\n")
        self.addCleanup(outside.unlink)
        os.symlink(outside, self.root / "docs/link.md")
        results = self.results()
        self.assertEqual(results["G08"]["status"], "FAIL")
        self.assertIn("symlink", " ".join(results["G08"]["problems"]))
        self.assertNotIn("conteudo-externo", str(results))

    def test_malicious_or_invalid_inputs_are_contained(self):
        (self.root / "docs/binary.md").write_bytes(b"# T\xedtulo\n")
        self.assertGate("G01", "FAIL", "UTF-8")
        (self.root / "docs/binary.md").unlink()
        (self.root / "docs/huge.md").write_text("# Grande\n\n" + "a" * (gc.MAX_TEXT_BYTES + 1) + "\n")
        self.assertGate("G08", "FAIL", "maior que")
        (self.root / "docs/huge.md").unlink()
        self.edit("README.md", "GOV -- padrões --> TPL", "GOV -- " + "x " * 400 + "--> TPL")
        self.assertGate("G03", "FAIL", "caracteres")

    def test_published_files_have_no_credentials_or_private_data(self):
        private = ["/ho" + "me/", "@out" + "look", "Missi" + "on 0", "RB" + "-00", "RS" + "-00",
                   "HUMAN_" + "APPROVALS", "AWS_SECRET" + "_ACCESS_KEY="]
        for path in self.files:
            text = (ROOT / path).read_text(errors="ignore")
            for marker in private:
                self.assertNotIn(marker, text, path)
        workflow = (ROOT / ".github/workflows/governance-ci.yml").read_text()
        code = "\n".join(line for line in workflow.splitlines() if not line.lstrip().startswith("#"))
        for forbidden in ("secrets.", "id-token", "upload-artifact", "actions/cache", "gitleaks", "pull_request"):
            self.assertNotIn(forbidden, code)


if __name__ == "__main__":
    unittest.main()
