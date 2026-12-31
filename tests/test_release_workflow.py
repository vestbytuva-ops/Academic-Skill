"""Structural release safety checks. Live dispatch is not part of CI."""
from pathlib import Path
import re
import unittest

import yaml


class ReleaseWorkflow(unittest.TestCase):
    def setUp(self):
        file = Path(__file__).resolve().parents[1] / ".github/workflows/verified-assets.yml"
        self.source = file.read_text(encoding="utf-8")
        self.workflow = yaml.load(self.source, Loader=yaml.BaseLoader)
        self.jobs = self.workflow["jobs"]

    def test_manual_only_with_explicit_inputs_and_trusted_revision(self):
        self.assertEqual(list(self.workflow["on"]), ["workflow_dispatch"])
        fields = self.workflow["on"]["workflow_dispatch"]["inputs"]
        self.assertEqual(set(fields), {"tag", "release_id", "confirmation"})
        self.assertTrue(all(field["required"] == "true" for field in fields.values()))
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(self.jobs), {"validate", "attach"})
        self.assertIn('== "ATTACH $TAG $RELEASE_ID"', self.source)
        for job in self.jobs.values():
            self.assertIn("github.ref == 'refs/heads/main'", job["if"])
            for step in job["steps"]:
                self.assertNotIn("${{", step.get("run", ""))
                if "uses" in step:
                    self.assertRegex(step["uses"], r"^actions/[\w-]+@[0-9a-f]{40}$")
                    if step["uses"].startswith("actions/checkout"):
                        self.assertEqual(step["with"]["ref"], "${{ github.sha }}")
                        self.assertEqual(step["with"]["persist-credentials"], "false")

    def test_tests_and_reproducibility_precede_handoff_without_write_access(self):
        job = self.jobs["validate"]
        self.assertNotIn("permissions", job)
        commands = "\n".join(step.get("run", "") for step in job["steps"])
        self.assertNotIn("GITHUB_TOKEN", commands)
        stages = ["tools/release_check.py", "python tools/build.py", "unittest discover -s tests",
                  "tools/build.py --check", "--stage", "sha256sum"]
        positions = [commands.index(stage) for stage in stages]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(job["outputs"]["digest"], "${{ steps.sums.outputs.digest }}")
        self.assertIn("actions/upload-artifact@", job["steps"][-1]["uses"])

    def test_only_the_final_delivery_command_gets_token_access(self):
        job = self.jobs["attach"]
        self.assertEqual(job["permissions"], {"contents": "write"})
        self.assertEqual(job["needs"], "validate")
        steps = job["steps"]
        self.assertEqual([s["uses"].split("@")[0] for s in steps[:-1]],
                         ["actions/checkout", "actions/download-artifact"])
        self.assertEqual(steps[-2]["with"]["digest-mismatch"], "error")
        last = steps[-1]
        self.assertEqual(last["env"]["DIGEST"], "${{ needs.validate.outputs.digest }}")
        self.assertIn("--mode attach", last["run"])
        self.assertIn("--approval", last["run"])
        self.assertIn("tools/github_delivery.py", last["run"])
        self.assertEqual(len(re.findall("github.token", self.source)), 1)
        self.assertNotIn("gh release", self.source)
