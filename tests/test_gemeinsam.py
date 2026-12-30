"""Gemeinsame Fälle für beide Prüfskripte. Aufruf: python3 -m unittest discover tests

Die Skripte sind getrennt, damit jeder Skill-Ordner für sich vollständig bleibt.
Diese Tests zeigen, wenn sie auseinanderlaufen. Ein Fall gehört hierher, wenn
beide Sprachen dasselbe Verhalten haben sollen. Halbgeviertstrich, Uhrzeiten und
Seitenangaben fehlen bewusst, dort sind die Regeln gewollt verschieden.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "mm-unsloop" / "skills"
GV = chr(0x2014)  # Geviertstrich
HZ = chr(0x2015)  # Horizontalstrich


@dataclass(frozen=True)
class Sprache:
    """Übersetzt die Namen eines Skripts in gemeinsame Namen."""

    name: str
    skript: Path
    regel: dict[str, str]  # gemeinsamer Name -> Name im Skript
    option: dict[str, str]
    feld: dict[str, str]
    aus: str
    an: str
    satz: str  # Satz ohne Treffer
    wort: str  # Satz mit genau einem Treffer aus der Wortliste
    wort_im_zitat: str
    wort_im_zitat_url: str
    verbindung: tuple[str, str]
    frage: str
    satz_zitat: str  # endet mit Satzzeichen und Anführungszeichen
    stichworte: str  # Stichwortliste ohne Verb


DE = Sprache(
    name="de",
    skript=SKILLS / "at-unsloop" / "scripts" / "pruefen.py",
    regel={"strich": "gedankenstrich", "spanne": "spanne", "wort": "wortliste", "verbindung": "verbindungswort",
           "frage": "ueberleitungsfrage", "header": "inline-header", "liste": "listenzeichen", "fett": "fett",
           "artefakt": "artefakt", "platzhalter": "platzhalter", "emoji": "emoji", "linie": "trennlinie",
           "stichworte": "stichwortliste"},
    option={"regeln": "--regeln", "ignoriere": "--ignoriere-regel", "wortliste": "--wortliste",
            "artefakte": "--artefakte"},
    feld={"datei": "datei", "zeile": "zeile", "regel": "regel", "ausschnitt": "ausschnitt", "hinweis": "hinweis"},
    aus="<!-- pruefen:aus -->",
    an="<!-- pruefen:an -->",
    satz="Das ist ein schlichter Satz.",
    wort="Im Januar treffen wir uns.",
    wort_im_zitat="Er schrieb „Treffen im Januar“ dazu.",
    wort_im_zitat_url="Er schrieb „Treffen im Januar auf https://x.at“ dazu.",
    verbindung=("Außerdem gilt das.", "Zudem gilt jenes."),
    frage="Und jetzt?",
    satz_zitat="Er sagte: „Das passt.“",
    stichworte="Presseanfrage, Kooperation oder Einladung: Schreib mir gerne eine Mail.",
)
EN = Sprache(
    name="en",
    skript=SKILLS / "en-unsloop" / "scripts" / "check.py",
    regel={"strich": "em-dash", "spanne": "range", "wort": "british", "verbindung": "connector",
           "frage": "transition-question", "header": "inline-header", "liste": "bullet-char", "fett": "bold",
           "artefakt": "artifact", "platzhalter": "placeholder", "emoji": "emoji", "linie": "divider",
           "stichworte": "keyword-list"},
    option={"regeln": "--rules", "ignoriere": "--ignore-rule", "wortliste": "--wordlist",
            "artefakte": "--artifacts"},
    feld={"datei": "file", "zeile": "line", "regel": "rule", "ausschnitt": "excerpt", "hinweis": "hint"},
    aus="<!-- check:off -->",
    an="<!-- check:on -->",
    satz="This is a plain sentence.",
    wort="The colour is red.",
    wort_im_zitat='He wrote "the colour is red" there.',
    wort_im_zitat_url='He wrote "the colour at https://x.com" there.',
    verbindung=("Moreover, this holds.", "Furthermore, that holds."),
    frage="Why does this matter?",
    satz_zitat='He said, "That works."',
    stichworte="Prices, fees or rebates: we lower the prices today.",
)
SPRACHEN = (DE, EN)


def lade(sprache: Sprache):
    spec = importlib.util.spec_from_file_location(f"gemeinsam_{sprache.name}", sprache.skript)
    modul = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = modul
    spec.loader.exec_module(modul)
    return modul


def lauf(sprache: Sprache, *args: str, eingabe: bytes = b"") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(sprache.skript), *args], input=eingabe, capture_output=True)


def regeln(sprache: Sprache, text: str) -> list[str]:
    """Gemeldete Regeln mit gemeinsamen Namen, unbekannte bleiben unverändert."""
    ergebnis = lauf(sprache, "--json", "-", eingabe=text.encode("utf-8"))
    if ergebnis.returncode == 2:
        raise AssertionError(ergebnis.stderr.decode("utf-8"))
    zurueck = {v: k for k, v in sprache.regel.items()}
    treffer = json.loads(ergebnis.stdout.decode("utf-8"))
    return [zurueck.get(t[sprache.feld["regel"]], t[sprache.feld["regel"]]) for t in treffer]


class Gemeinsam(unittest.TestCase):
    def gleich(self, faelle: dict[str, list[str]]) -> None:
        for text, erwartet in faelle.items():
            for sprache in SPRACHEN:
                with self.subTest(sprache=sprache.name, text=text):
                    self.assertEqual(regeln(sprache, text), erwartet)

    def test_regelnamen_gibt_es(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                bekannt = json.loads(lauf(s, s.option["regeln"], "--json").stdout.decode("utf-8"))
                self.assertLessEqual(set(s.regel.values()), set(bekannt))

    def test_striche(self):
        self.gleich({
            f"Alpha {GV} Beta.": ["strich"],
            f"Alpha {HZ} Beta.": ["strich"],
            "Alpha--Beta.": ["strich"],
            "Alpha -- Beta.": ["strich"],
            "Alpha - Beta.": ["strich"],
            "Alpha-Beta.": [],
            "`Alpha--Beta`": [],
            "[Alpha](#a--b)": [],
            "Alpha 2020-2024.": ["spanne"],
            "Alpha 2026-11-25.": [],
        })

    def test_anker_sind_keine_striche(self):
        self.gleich({
            "Alpha [docs/x.md#a--b](docs/x.md#a--b).": [],
            "[alpha]: #a--b": [],
            "<div class=btn--primary>": [],
            "Alpha #a--b und Alpha--Beta.": ["strich"],
        })

    def test_form(self):
        self.gleich({
            "- **Alpha:** Beta.": ["header"],
            "> - **Alpha:** Beta.": ["header"],
            chr(0x2022) + " Alpha": ["liste"],
            "**Alpha** **Beta** **Gamma**": ["fett"],
            chr(0x1F680) + " Alpha": ["emoji"],
            "Alpha\n\n---\n\nBeta": ["linie"],
            "---\nname: alpha\n---\n\nAlpha": [],
            "Alpha [TODO]": ["platzhalter"],
            "Alpha [TBD]": ["platzhalter"],
            "Lorem ipsum": ["platzhalter"],
            f"```\nAlpha {GV} Beta\n```": [],
        })

    def test_artefakte(self):
        self.gleich({
            "Alpha https://x.at/?utm_source=chatgpt.com": ["artefakt"],
            "[Alpha](https://x.at/?utm_source=chatgpt.com)": ["artefakt"],
            "Alpha [cite: 1] Beta": ["artefakt"],
        })

    def test_zitate(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                self.assertEqual(regeln(s, s.wort), ["wort"])
                self.assertEqual(regeln(s, s.wort_im_zitat), [])
                self.assertEqual(regeln(s, s.wort_im_zitat_url), [])

    def test_absaetze(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                a, b = s.verbindung
                self.assertEqual(regeln(s, f"{a}\n\n{b}"), ["verbindung"] * 2)
                self.assertEqual(regeln(s, f"> {a}\n>\n> {b}"), ["verbindung"] * 2)
                self.assertEqual(regeln(s, f"{a}\n{b}"), [])

    def test_frage_als_ueberschrift(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                self.assertEqual(regeln(s, f"{s.frage} {s.satz}"), ["frage"])
                self.assertEqual(regeln(s, f"## {s.frage}\n\n{s.satz}"), [])
                self.assertEqual(regeln(s, f"> ## {s.frage}\n>\n> {s.satz}"), [])

    def test_ausnahmebereiche(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                self.assertEqual(regeln(s, f"{s.aus}\n{s.wort}\n{s.an}\n{s.satz}"), [])
                self.assertEqual(regeln(s, f"`{s.aus}` {s.satz}\n\n{s.wort}"), ["wort"])
                self.assertEqual(regeln(s, f"```\n{s.aus}\n```\n\n{s.wort}"), ["wort"])
                self.assertEqual(regeln(s, f"{s.aus}\n```\nx\n{s.an}\n\n{s.wort}"), ["wort"])
                offen = lauf(s, "-", eingabe=f"{s.satz}\n{s.aus}\n{s.wort}".encode("utf-8"))
                self.assertEqual(offen.returncode, 2)

    def test_codezaeune(self):
        # Ein Block endet nur mit demselben Zeichen in mindestens gleicher Länge.
        for s in SPRACHEN:
            for zaun in (
                "```alpha beta```",
                "~~~\n```\n~~~",
                "````\n```\n````",
                f"````\n```\n{s.aus}\n```\n````",
                "```\n```python\n```",
                "```\nalpha\n`````",
                "```",  # ohne Gegenstück kein Codeblock, sonst bliebe der Rest ungeprüft
                "~~~\n```\nalpha\n```",
            ):
                with self.subTest(sprache=s.name, zaun=zaun):
                    self.assertEqual(regeln(s, f"{zaun}\n\n{s.wort}"), ["wort"])
            with self.subTest(sprache=s.name):
                self.assertEqual(regeln(s, f"~~~\n{s.wort}\n~~~"), [])

    def test_satzanfang_nach_ueberschrift_und_zitat(self):
        for s in SPRACHEN:
            for davor in ("# Alpha", s.satz_zitat):
                with self.subTest(sprache=s.name, davor=davor):
                    self.assertEqual(regeln(s, f"{davor}\n{s.stichworte}"), ["stichworte"])

    def test_falsche_kodierung_nennt_die_datei(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name), tempfile.TemporaryDirectory() as ordner:
                gut, schlecht = Path(ordner) / "gut.md", Path(ordner) / "schlecht.md"
                gut.write_text(s.satz, encoding="utf-8")
                schlecht.write_bytes(b"\xfcber")
                ergebnis = lauf(s, str(gut), str(schlecht))
                self.assertEqual(ergebnis.returncode, 2)
                self.assertIn("schlecht.md", ergebnis.stderr.decode("utf-8"))

    def test_byte_order_mark(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                text = f"\ufeff---\nname: alpha\n---\n\n{s.satz}"
                self.assertEqual(regeln(s, text), [])
                with tempfile.TemporaryDirectory() as ordner:
                    datei = Path(ordner) / "text.md"
                    datei.write_text(text, encoding="utf-8")
                    self.assertEqual(lauf(s, str(datei)).returncode, 0)

    def test_exit_codes(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                self.assertEqual(lauf(s, "-", eingabe=s.satz.encode("utf-8")).returncode, 0)
                self.assertEqual(lauf(s, "-", eingabe=s.wort.encode("utf-8")).returncode, 1)
                self.assertEqual(lauf(s).returncode, 2)
                self.assertEqual(lauf(s, "/gibt/es/nicht.md").returncode, 2)
                self.assertEqual(lauf(s, "-", eingabe=b"\xff\xfe\xfa").returncode, 2)
                self.assertEqual(lauf(s, s.option["ignoriere"], "gibtsnicht", "-").returncode, 2)
                for option in ("wortliste", "artefakte"):
                    self.assertEqual(lauf(s, s.option[option], "/gibt/es/nicht.md", "-").returncode, 2)

    @unittest.skipIf(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, "Dateirechte greifen nicht")
    def test_unlesbare_datei(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                with tempfile.TemporaryDirectory() as ordner:
                    datei = Path(ordner) / "text.md"
                    datei.write_text(s.satz, encoding="utf-8")
                    datei.chmod(0)
                    ergebnis = lauf(s, str(datei))
                    datei.chmod(0o600)
                self.assertEqual(ergebnis.returncode, 2)
                self.assertNotIn("Traceback", ergebnis.stderr.decode("utf-8"))

    def test_json_felder(self):
        for s in SPRACHEN:
            with self.subTest(sprache=s.name):
                treffer = json.loads(lauf(s, "--json", "-", eingabe=s.wort.encode("utf-8")).stdout.decode("utf-8"))
                self.assertEqual(list(treffer[0]), list(s.feld.values()))
                leer = lauf(s, "--json", "-", eingabe=s.satz.encode("utf-8")).stdout.decode("utf-8")
                self.assertEqual(json.loads(leer), [])

    def test_artefaktlisten_sind_gleich(self):
        de, en = lade(DE), lade(EN)
        deutsch = [muster for muster, _ in de.lade_artefakte(de.STANDARD_ARTEFAKTE)]
        englisch = [muster for muster, _ in en.load_artifacts(en.DEFAULT_ARTIFACTS)]
        self.assertEqual(deutsch, englisch)


if __name__ == "__main__":
    unittest.main()
