from contextlib import redirect_stderr
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import repair_agent


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/shipping_demo/shipping.py"


class RepairAgentTests(unittest.TestCase):
    def run_agent(self, replies, patch_path):
        diagnostics = io.StringIO()
        with patch("repair_agent.os.environ", {**os.environ, "REPAIR_API_KEY": "unit-test"}):
            with patch.object(repair_agent.ChatModel, "complete", side_effect=replies) as complete:
                with redirect_stderr(diagnostics):
                    status = repair_agent.main([
                        "--repo", str(ROOT), "--test-dir", "examples/shipping_demo",
                        "--edit", SOURCE, "--model", "fake", "--patch", str(patch_path),
                        "An order at the threshold should ship free.",
                    ])
        self.assertIsNotNone(complete.call_args, diagnostics.getvalue())
        return status, diagnostics.getvalue(), complete.call_args.args[0]

    def test_runs_repair_and_emits_applicable_patch(self):
        calls = [{
            "id": "replace1",
            "type": "function",
            "function": {"name": "replace_text", "arguments": json.dumps({
                "path": SOURCE, "old": "subtotal > free_threshold",
                "new": "subtotal >= free_threshold",
            })},
        }, {
            "id": "test1", "type": "function",
            "function": {"name": "run_tests", "arguments": "{}"},
        }]
        with tempfile.TemporaryDirectory() as directory:
            patch_path = Path(directory) / "repair.patch"
            status, diagnostics, messages = self.run_agent([
                {"role": "assistant", "content": None, "tool_calls": calls},
                {"role": "assistant", "content": "Fixed."},
            ], patch_path)
            self.assertEqual(status, 0, diagnostics)
            self.assertIn("Baseline test exit code: 1", diagnostics)
            self.assertIn("Final test exit code: 0", diagnostics)
            self.assertEqual(json.loads(messages[-1]["content"])["exit_code"], 0)
            self.assertIn(b"+    return 0 if subtotal >= free_threshold", patch_path.read_bytes())
            subprocess.run(["git", "apply", "--check", str(patch_path)], cwd=ROOT, check=True)

    def test_does_not_accept_a_success_claim_without_a_fix(self):
        with tempfile.TemporaryDirectory() as directory:
            patch_path = Path(directory) / "repair.patch"
            status, diagnostics, _ = self.run_agent([
                {"role": "assistant", "content": "Fixed."},
            ], patch_path)
            self.assertEqual(status, 1, diagnostics)
            self.assertIn("Final test exit code: 1", diagnostics)
            self.assertEqual(patch_path.read_bytes(), b"")
