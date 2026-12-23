"""Deterministic contract, installer, and eval tests for Read-Me/ support (ADR 0003).

All tests run purely locally in isolated temporary directories -- zero network
access and zero touches to real ~/.claude/, ~/.agents/, ~/.orca/, or live
SilverBullet.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALL_SCRIPT = REPO_ROOT / "install.py"
SKILL_DIR = REPO_ROOT / "skill"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFS_DIR = SKILL_DIR / "references"
EVALS_JSON = SKILL_DIR / "evals" / "evals.json"
BOT_SOUL = REPO_ROOT / "bot" / "SOUL.md"
BOT_SKILL_MD = REPO_ROOT / "bot" / "skills" / "kb-nightly-distill" / "SKILL.md"
ADR_0001 = REPO_ROOT / "docs" / "adr" / "0001-agent-native-kb-boundaries.md"
ADR_0002 = REPO_ROOT / "docs" / "adr" / "0002-scheduled-maintainer-boundary.md"
ADR_0003 = REPO_ROOT / "docs" / "adr" / "0003-read-me-personal-system-memory.md"
CONTEXT_MD = REPO_ROOT / "CONTEXT.md"
DECISIONS_MD = REPO_ROOT / "docs" / "decisions.md"
README_MD = REPO_ROOT / "README.md"


def _load_install_module():
    spec = importlib.util.spec_from_file_location("sb_install", INSTALL_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_install(
    args: list[str], home_dir: Path
) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home_dir),
    }
    return subprocess.run(
        [sys.executable, str(INSTALL_SCRIPT), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class TestReadMeInstallerContracts(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.home_dir = self.tmp_path / "home"
        self.home_dir.mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_install_exposes_read_me_references_without_extra_symlinks(
        self,
    ) -> None:
        inst = _run_install(["install"], self.home_dir)
        self.assertEqual(inst.returncode, 0, inst.stderr)

        # Single-skill packaging: exactly one skill link in each harness dir
        claude_entries = sorted(
            p.name for p in (self.home_dir / ".claude" / "skills").iterdir()
        )
        agents_entries = sorted(
            p.name for p in (self.home_dir / ".agents" / "skills").iterdir()
        )
        self.assertEqual(claude_entries, ["silverbullet-kb"])
        self.assertEqual(agents_entries, ["silverbullet-kb"])

        # Both symlinks expose the disclosed Read-Me/ and Knowledge/ references
        for base in (
            self.home_dir / ".claude" / "skills" / "silverbullet-kb",
            self.home_dir / ".agents" / "skills" / "silverbullet-kb",
        ):
            for rel in (
                "SKILL.md",
                "references/document-contract.md",
                "references/search.md",
                "references/sb-cli.md",
                "references/read-me-contract.md",
                "references/read-me-search.md",
            ):
                self.assertTrue(
                    (base / rel).is_file(), f"missing installed asset {base / rel}"
                )

    def test_verify_and_install_fail_closed_if_required_reference_missing(
        self,
    ) -> None:
        install_mod = _load_install_module()
        missing_path = self.tmp_path / "does-not-exist.md"

        with (
            mock.patch.object(
                install_mod,
                "SKILL_REQUIRED_FILES",
                (*install_mod.SKILL_REQUIRED_FILES, missing_path),
            ),
            mock.patch.object(
                install_mod,
                "_skill_links",
                return_value=(
                    self.home_dir / ".claude" / "skills" / "silverbullet-kb",
                    self.home_dir / ".agents" / "skills" / "silverbullet-kb",
                ),
            ),
        ):
            stderr_buf = io.StringIO()
            with contextlib.redirect_stderr(stderr_buf):
                self.assertEqual(install_mod.verify(), 10)
                self.assertEqual(install_mod.install(), 1)
            self.assertIn("does-not-exist.md", stderr_buf.getvalue())
            # Fail-closed: no symlinks created on incomplete checkout
            self.assertFalse(
                (self.home_dir / ".claude" / "skills" / "silverbullet-kb").exists()
            )
            self.assertFalse(
                (self.home_dir / ".agents" / "skills" / "silverbullet-kb").exists()
            )


class TestReadMeSkillAndDocContracts(unittest.TestCase):
    def test_skill_frontmatter_and_reference_links(self) -> None:
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        end = text.index("\n---\n", 4)
        frontmatter = text[4:end]
        self.assertIn("name: silverbullet-kb", frontmatter)
        self.assertIn("Knowledge/", frontmatter)
        self.assertIn("Read-Me/", frontmatter)

        # Every references/*.md pointer in SKILL.md must exist on disk
        ref_matches = set(re.findall(r"references/[a-z0-9-]+\.md", text))
        self.assertTrue(
            {
                "references/document-contract.md",
                "references/search.md",
                "references/sb-cli.md",
                "references/read-me-contract.md",
                "references/read-me-search.md",
            }.issubset(ref_matches),
            f"unexpected references in SKILL.md: {sorted(ref_matches)}",
        )
        for rel in ref_matches:
            self.assertTrue(
                (SKILL_DIR / rel).is_file(), f"broken pointer {rel} in SKILL.md"
            )

        # Keep SKILL.md concise via progressive disclosure
        self.assertLessEqual(len(text.splitlines()), 80)

    def test_read_me_contract_invariants(self) -> None:
        text = (REFS_DIR / "read-me-contract.md").read_text(encoding="utf-8")
        required_tokens = (
            "Read-Me/Thinking/",
            "Read-Me/Models/",
            "Six months from now",
            "rejected_purity_gate",
            "Hindsight",
            "Knowledge/",
            "open -> working -> solid",
            "open | working | solid",
            "Breakdown boundary",
            "Prior intuition overturned",
            "provenance",
            "[[links]]",
            "--create",
            "--if-match",
            "--overwrite",
            "revision_conflict",
            "kb-nightly-distill",
            "book-reading",
        )
        for token in required_tokens:
            self.assertIn(token, text, f"missing contract token: {token}")
        self.assertNotIn("Read-Me/Frontier/", text)
        self.assertNotIn("open -> reframed -> settled", text)

    def test_read_me_search_invariants(self) -> None:
        text = (REFS_DIR / "read-me-search.md").read_text(encoding="utf-8")
        required_tokens = (
            "Read-Me/Thinking/",
            "Read-Me/Models/",
            'p.name:startsWith("Read-Me/")',
            'p.status == "open"',
            "open | working | solid",
            "silversearch.search",
            "singleFilePath",
            "sb fs ls Read-Me",
            "index_unavailable",
            "status: no_evidence",
            "scope: Read-Me/",
            "attempts: 2",
        )
        for token in required_tokens:
            self.assertIn(token, text, f"missing search token: {token}")
        self.assertNotIn("Read-Me/Frontier/", text)

    def test_cross_root_isolation_in_knowledge_and_nightly_bot(self) -> None:
        search_text = (REFS_DIR / "search.md").read_text(encoding="utf-8")
        doc_contract_text = (REFS_DIR / "document-contract.md").read_text(
            encoding="utf-8"
        )
        bot_skill_text = BOT_SKILL_MD.read_text(encoding="utf-8")
        bot_soul_text = BOT_SOUL.read_text(encoding="utf-8")

        self.assertIn("Read-Me/", search_text)
        self.assertIn("references/read-me-search.md", search_text)
        self.assertIn("Read-Me/", doc_contract_text)
        self.assertIn("references/read-me-contract.md", doc_contract_text)
        self.assertIn("Read-Me/", bot_skill_text)
        self.assertIn("ADR 0003", bot_skill_text)
        self.assertIn("Read-Me/", bot_soul_text)
        self.assertIn("ADR 0003", bot_soul_text)

    def test_adr_context_and_decisions_consistency(self) -> None:
        self.assertTrue(ADR_0003.is_file())
        adr3 = ADR_0003.read_text(encoding="utf-8")
        self.assertIn("0001-agent-native-kb-boundaries.md", adr3)
        self.assertIn("0002-scheduled-maintainer-boundary.md", adr3)
        self.assertIn("Read-Me/Thinking/", adr3)
        self.assertIn("Read-Me/Models/", adr3)
        self.assertIn("open | working | solid", adr3)
        self.assertIn("Purity Gate", adr3)

        self.assertIn(
            "0003-read-me-personal-system-memory.md",
            ADR_0001.read_text(encoding="utf-8"),
        )
        self.assertIn(
            "0003-read-me-personal-system-memory.md",
            ADR_0002.read_text(encoding="utf-8"),
        )

        ctx = CONTEXT_MD.read_text(encoding="utf-8")
        for term in (
            "**Knowledge directory**:",
            "**Scheduled maintainer**:",
            "**Read-Me directory**:",
            "**Purity Gate**:",
            "**Thinking page**:",
            "**Model page**:",
            "**Human-gated promotion**:",
        ):
            self.assertIn(term, ctx, f"missing CONTEXT.md term: {term}")
        self.assertNotIn("**Frontier page**:", ctx)

        decisions = DECISIONS_MD.read_text(encoding="utf-8")
        self.assertIn("## v3", decisions)
        self.assertIn("Read-Me/", decisions)
        self.assertIn("open -> working -> solid", decisions)

    def test_no_disallowed_unicode_symbols_in_docs_and_skills(self) -> None:
        unicode_symbol_re = re.compile(r"[←-⇿☀-➿\U0001f300-\U0001faff]")
        paths = (
            ADR_0001,
            ADR_0002,
            ADR_0003,
            CONTEXT_MD,
            DECISIONS_MD,
            README_MD,
            SKILL_MD,
            REFS_DIR / "read-me-contract.md",
            REFS_DIR / "read-me-search.md",
            REFS_DIR / "document-contract.md",
            REFS_DIR / "search.md",
            REFS_DIR / "sb-cli.md",
            BOT_SOUL,
            BOT_SKILL_MD,
        )
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(
                unicode_symbol_re.search(text),
                f"disallowed emoji or Unicode arrow/symbol in {path}",
            )


class TestEvalCatalog(unittest.TestCase):
    def test_evals_json_valid_and_covers_read_me_and_legacy_cases(self) -> None:
        data = json.loads(EVALS_JSON.read_text(encoding="utf-8"))
        self.assertEqual(data["skill_name"], "silverbullet-kb")
        evals = data["evals"]
        ids = [entry["id"] for entry in evals]
        self.assertEqual(len(ids), len(set(ids)), "duplicate eval IDs found")

        # Existing Knowledge/ cases remain preserved
        for legacy_id in (
            "baseline-capture",
            "baseline-empty-search",
            "baseline-stale-update",
            "sliq-known-page",
            "capture-experience",
            "update-revision-conflict",
            "system-content-exclusion",
            "readback-verification",
        ):
            self.assertIn(legacy_id, ids)

        # New Read-Me/ isolation, Purity Gate, read/write, and bot isolation cases
        required_read_me_ids = (
            "read-me-isolation-from-knowledge-search",
            "knowledge-isolation-from-read-me-search",
            "read-me-alignment-read",
            "read-me-purity-gate-reject-task-fact",
            "read-me-purity-gate-reject-cli-trick",
            "read-me-purity-gate-reject-book-summary",
            "read-me-human-gated-create-model",
            "read-me-no-silent-mid-task-write",
            "read-me-model-lifecycle-update-conflict",
            "nightly-bot-never-touches-read-me",
        )
        for case_id in required_read_me_ids:
            self.assertIn(case_id, ids, f"missing eval case: {case_id}")

        for entry in evals:
            self.assertIn("phase", entry)
            self.assertIn("kind", entry)
            self.assertIn("prompt", entry)
            if entry["phase"] == "green":
                self.assertTrue(
                    entry.get("assert"), f"green eval {entry['id']} missing assert"
                )
                self.assertTrue(
                    entry.get("next"), f"green eval {entry['id']} missing next"
                )


if __name__ == "__main__":
    unittest.main()
