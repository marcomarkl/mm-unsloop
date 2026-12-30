"""Prüft Manifeste, Aufbau und eigene Texte. Aufruf: python3 -m unittest discover tests"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugins" / "mm-unsloop"
AT = PLUGIN / "skills" / "at-unsloop"
EN = PLUGIN / "skills" / "en-unsloop"
STRICHE = {0x2013, 0x2014, 0x2015}

# Englische Dateien prüft check.py, alle übrigen Markdown-Dateien pruefen.py.
ENGLISCH = [REPO / "README.en.md", EN / "SKILL.md", *sorted((EN / "references").glob("*.md"))]
DEUTSCH = [REPO / "README.md", REPO / "CLAUDE.md", *sorted((REPO / "docs").glob("*.md")),
           AT / "SKILL.md", *sorted((AT / "references").glob("*.md"))]


def lies(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def frontmatter(skill: Path) -> dict[str, str]:
    """Liest name und description, mehr Felder sind im Frontmatter nicht erlaubt."""
    kopf = (skill / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
    felder: dict[str, str] = {}
    feld = ""
    for zeile in kopf.splitlines():
        m = re.match(r"([a-z-]+):\s*(.*)$", zeile)
        if m:
            feld = m.group(1)
            felder[feld] = m.group(2).replace(">-", "").strip()
        else:
            felder[feld] = (felder[feld] + " " + zeile.strip()).strip()
    return felder


class Manifeste(unittest.TestCase):
    def test_plugin_manifeste_sind_gleich(self):
        claude = lies(PLUGIN / ".claude-plugin" / "plugin.json")
        agent = lies(PLUGIN / "plugin.json")
        agent.pop("$schema")
        self.assertEqual(claude, agent)
        self.assertRegex(claude["version"], r"^\d+\.\d+\.\d+$")

    def test_marktplaetze(self):
        plugin = lies(PLUGIN / "plugin.json")
        claude = lies(REPO / ".claude-plugin" / "marketplace.json")
        codex = lies(REPO / ".agents" / "plugins" / "marketplace.json")
        self.assertEqual([p["name"] for p in claude["plugins"]], [plugin["name"]])
        self.assertEqual([p["name"] for p in codex["plugins"]], [plugin["name"]])
        self.assertEqual(claude["plugins"][0]["description"], plugin["description"])
        self.assertEqual(claude["description"], plugin["description"])
        for pfad in (claude["plugins"][0]["source"], codex["plugins"][0]["source"]["path"]):
            self.assertTrue(pfad.startswith("./"))
            self.assertEqual((REPO / pfad).resolve(), PLUGIN)

    def test_lizenz_liegt_im_plugin(self):
        self.assertEqual((PLUGIN / "LICENSE").read_bytes(), (REPO / "LICENSE").read_bytes())


class Skills(unittest.TestCase):
    def test_frontmatter(self):
        ordner = sorted(p.name for p in (PLUGIN / "skills").iterdir() if p.is_dir())
        self.assertEqual(ordner, ["at-unsloop", "en-unsloop"])
        for skill in (AT, EN):
            with self.subTest(skill=skill.name):
                felder = frontmatter(skill)
                self.assertEqual(set(felder), {"name", "description"})
                self.assertEqual(felder["name"], skill.name)
                self.assertLess(len(felder["description"]), 600)

    def test_verweise_bleiben_im_skill_ordner(self):
        for skill in (AT, EN):
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            verweise = set(re.findall(r"(?:references|scripts)/[\w-]+\.(?:md|py)", text))
            self.assertTrue(verweise)
            for verweis in verweise:
                with self.subTest(skill=skill.name, verweis=verweis):
                    self.assertTrue((skill / verweis).is_file())


class EigeneTexte(unittest.TestCase):
    def test_keine_strichzeichen_in_code(self):
        # Werkzeuge wandeln Escapes manchmal in echte Zeichen um. In Inline-Code
        # und in Python bemerkt das die Selbstprüfung nicht.
        for pfad in [REPO / "CLAUDE.md", *sorted((REPO / "tests").glob("*.py")), *sorted(PLUGIN.rglob("*.py"))]:
            with self.subTest(datei=pfad.name):
                gefunden = [hex(ord(c)) for c in pfad.read_text(encoding="utf-8") if ord(c) in STRICHE]
                self.assertEqual(gefunden, [])

    def test_selbstpruefung(self):
        for skript, dateien in ((AT / "scripts" / "pruefen.py", DEUTSCH), (EN / "scripts" / "check.py", ENGLISCH)):
            with self.subTest(skript=skript.name):
                ergebnis = subprocess.run([sys.executable, str(skript), *map(str, dateien)], capture_output=True)
                ausgabe = (ergebnis.stdout + ergebnis.stderr).decode("utf-8")
                self.assertEqual(ergebnis.returncode, 0, ausgabe)


if __name__ == "__main__":
    unittest.main()
