"""Keep the public evaluation interface usable without private infrastructure."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from compare import TRIAL_SCHEMA

ROOT = Path(__file__).resolve().parents[2]


class Interface(unittest.TestCase):
    def test_public_entrypoints(self):
        interface = json.loads((ROOT / "evals/interface.json").read_text())
        self.assertEqual(interface["interface_version"], 1)
        self.assertEqual(interface["trial_schema"], TRIAL_SCHEMA)
        package = json.loads((ROOT / "package.json").read_text())
        self.assertIn(interface["regression"], package["scripts"])
        subprocess.run([sys.executable, "-B", ROOT / interface["compare"], "--help"],
                       check=True, stdout=subprocess.PIPE, timeout=10)
        skill = ROOT / "skills/software-factory"
        spec = interface["skills"]["software-factory"]
        self.assertIn(f'  version: "{spec["version"]}"', (skill / "SKILL.md").read_text().splitlines())
        for command in spec["commands"]:
            with self.subTest(command=command):
                subprocess.run([sys.executable, "-B", skill / "scripts/factory.py", command, "--help"],
                               check=True, stdout=subprocess.PIPE, timeout=10)
