import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
EXPECTED = ["exco-bench", "exco-cdao", "exco-ceo", "exco-cfo", "exco-cio", "exco-ciso", "exco-data-ai"]


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


class Pack(unittest.TestCase):
    def test_skills_and_front_matter(self):
        self.assertEqual(sorted(os.listdir(SKILLS)), EXPECTED)
        for s in EXPECTED:
            m = re.match(r"^---\n(.*?)\n---\n", read(SKILLS, s, "SKILL.md"), re.S)
            self.assertIsNotNone(m, s)
            self.assertIn("name: %s" % s, m.group(1))
            d = re.search(r"^description: (.*)$", m.group(1), re.M).group(1)
            self.assertLess(len(d), 1024, s)

    def test_valid_json(self):
        for base, _, files in os.walk(ROOT):
            for f in files:
                if f.endswith(".json"):
                    json.loads(read(base, f))

    def test_models(self):
        m = json.loads(read(SKILLS, "exco-data-ai", "models.json"))
        for mode in ("smart", "deep"):
            for role in ("ceo", "cfo", "cio", "cdao", "ciso"):
                self.assertIn(m[mode][role], ("session", "haiku", "sonnet", "opus", "fable"))

    def test_referenced_files_exist(self):
        base = os.path.join(SKILLS, "exco-data-ai")
        text = read(base, "SKILL.md")
        for name in os.listdir(os.path.join(base, "references")):
            self.assertIn(name, text)
        for tool in re.findall(r"HERE/(tools/\w+\.py)", text):
            self.assertTrue(os.path.isfile(os.path.join(base, tool)))

    def test_install_and_package(self):
        with tempfile.TemporaryDirectory() as d:
            cmd = [sys.executable, os.path.join(ROOT, "install.py"), "--dest", os.path.join(d, "skills")]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(sorted(os.listdir(os.path.join(d, "skills"))), EXPECTED)
            subprocess.run(cmd, check=True, capture_output=True)  # update
            z = os.path.join(d, "x.zip")
            subprocess.run([sys.executable, os.path.join(ROOT, "install.py"), "--zip", z], check=True, capture_output=True)
            names = zipfile.ZipFile(z).namelist()
            self.assertEqual([n for n in names if n.endswith("SKILL.md")], ["exco-data-ai/SKILL.md"])
            for role in ("ceo", "cfo", "cio", "cdao", "ciso", "bench"):
                self.assertIn("exco-data-ai/roles/%s.md" % role, names)


if __name__ == "__main__":
    unittest.main()
