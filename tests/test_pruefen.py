"""Tests für scripts/pruefen.py. Aufruf: python3 -m unittest discover tests"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "plugins" / "mm-unsloop" / "skills" / "at-unsloop"
SKRIPT = SKILL / "scripts" / "pruefen.py"

_spec = importlib.util.spec_from_file_location("pruefen", SKRIPT)
pruefen = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
sys.modules["pruefen"] = pruefen
_spec.loader.exec_module(pruefen)

WORTLISTE = pruefen.lade_wortliste(pruefen.STANDARD_WORTLISTE)
ARTEFAKTE = pruefen.lade_artefakte(pruefen.STANDARD_ARTEFAKTE)

HG = "\u2013"  # Halbgeviertstrich
GV = "\u2014"  # Geviertstrich
HZ = chr(0x2015)  # Horizontalstrich


def regeln(text: str) -> set[str]:
    return {t.regel for t in pruefen.pruefe_text(text, "test", WORTLISTE, ARTEFAKTE)}


class Striche(unittest.TestCase):
    def test_halbgeviert_und_geviert(self):
        self.assertIn("gedankenstrich", regeln(f"Das ist gut {HG} sehr gut."))
        self.assertIn("gedankenstrich", regeln(f"Das ist gut{GV}sehr gut."))

    def test_ohne_strich(self):
        self.assertEqual(regeln("Das ist gut, sehr gut."), set())

    def test_freistehender_bindestrich(self):
        self.assertIn("gedankenstrich", regeln("Die Strecke Wien - Graz ist kurz."))

    def test_markdown_liste_ist_kein_strich(self):
        self.assertEqual(regeln("- Punkt eins\n- Punkt zwei"), set())

    def test_liste_im_zitatblock(self):
        self.assertEqual(regeln("> - Punkt eins\n> - Punkt zwei"), set())
        self.assertIn("inline-header", regeln("> - **Status:** Alles gut."))

    def test_bindestrich_im_wort(self):
        self.assertEqual(regeln("Die E-Mail kam per Chat- und Teams-Nachricht."), set())


    def test_doppelter_bindestrich_und_horizontalstrich(self):
        self.assertIn("gedankenstrich", regeln("Das klappt--meistens."))
        self.assertIn("gedankenstrich", regeln("Das klappt -- meistens."))
        self.assertIn("gedankenstrich", regeln(f"Das ist gut {HZ} sehr gut."))

    def test_doppelter_bindestrich_in_optionen_und_links(self):
        self.assertEqual(regeln("Mit `--json` kommt die Ausgabe als JSON."), set())
        self.assertEqual(regeln("Siehe [Setup](#einrichtung--betrieb) und [Hilfe](README.md#a--b)."), set())


class Spannen(unittest.TestCase):
    def test_jahre(self):
        self.assertEqual(regeln("Von 2020-2024 lief das Projekt."), {"spanne"})
        self.assertEqual(regeln(f"Das Projekt lief 2020{HG}2024."), {"spanne"})

    def test_uhrzeit_seite_tag(self):
        self.assertIn("spanne", regeln("Geöffnet 9-12 Uhr."))
        self.assertIn("spanne", regeln("Siehe S. 12-18."))
        self.assertIn("spanne", regeln("Lieferung 12.-14. Jänner."))

    def test_iso_datum_und_geschaeftszahl(self):
        self.assertEqual(regeln("Stand 2026-11-25 im Akt."), set())
        self.assertEqual(regeln("Die GZ 2026-0.123.456 liegt vor."), set())

    def test_mit_bis(self):
        self.assertEqual(regeln("Von 2020 bis 2024 lief das Projekt."), set())


    def test_doppelter_bindestrich_ist_spanne(self):
        self.assertEqual(regeln("Von 2020--2024 lief das Projekt."), {"spanne"})
        self.assertEqual(regeln("Siehe S. 12--18."), {"spanne"})

    def test_ueberlappende_spannen_zaehlen_einmal(self):
        for text in ("Siehe S. 2020-2024.", "Siehe S. 9-12 Uhr."):
            with self.subTest(text=text):
                treffer = pruefen.pruefe_text(text, "test", WORTLISTE, ARTEFAKTE)
                self.assertEqual([t.regel for t in treffer], ["spanne"])


class Satzmuster(unittest.TestCase):
    def test_kontrast(self):
        self.assertIn("kontrast", regeln("Das ist nicht nur schnell, sondern auch billig."))
        self.assertEqual(regeln("Das ist schnell und billig."), set())

    def test_kontrast_nur_einmal(self):
        treffer = pruefen.pruefe_text(
            "Das ist nicht nur schnell, sondern auch billig.", "test", WORTLISTE, ARTEFAKTE
        )
        self.assertEqual(len([t for t in treffer if t.regel == "kontrast"]), 1)

    def test_verbindungswoerter(self):
        text = "Außerdem gilt das.\n\nZudem gilt jenes."
        self.assertIn("verbindungswort", regeln(text))
        self.assertNotIn("verbindungswort", regeln("Außerdem gilt das.\n\nDas gilt auch."))

    def test_verbindungswoerter_im_zitatblock(self):
        self.assertIn("verbindungswort", regeln("> Außerdem gilt das.\n>\n> Zudem gilt jenes."))

    def test_doppelpunkt_pointe(self):
        self.assertIn("doppelpunkt-pointe", regeln("Wir haben getestet. Das Ergebnis: alles gut."))
        self.assertEqual(regeln("Die Ergebnisse der Prüfung sind gut."), set())

    def test_stichwortliste(self):
        self.assertIn("stichwortliste", regeln(
            "Angebot, Rückfrage zur Rechnung oder ein Termin vor Ort: Schreiben Sie uns über das Formular."))
        self.assertIn("stichwortliste", regeln(
            "Danke für Ihr Interesse. Rückfrage oder Reklamation: Melden Sie sich bei uns."))

    def test_stichwortliste_mit_verb(self):
        self.assertEqual(regeln(
            "Wenn Sie ein Angebot einholen oder eine Rechnung klären möchten, schreiben Sie uns."), set())
        self.assertEqual(regeln("Planen, bauen und betreiben: Das übernehmen wir für Sie."), set())
        self.assertEqual(regeln("Wir haben drei Wünsche: Ruhe, Zeit und Geld."), set())

    def test_stichwortliste_ausnahmen(self):
        self.assertEqual(regeln("Kosten und Ablauf: Die Details folgen nächste Woche."), set())
        self.assertEqual(regeln("Montag, Dienstag oder Mittwoch: geöffnet."), set())
        self.assertEqual(regeln("Ort, Datum: Wien, 3. März 2026"), set())
        self.assertEqual(regeln("Ob Umzug, Baby oder Zweitjob: Wir beraten Sie gern."), set())
        self.assertEqual(regeln("- Kosten, Termine oder Ablauf: Die Details folgen."), set())
        self.assertEqual(regeln("## Kosten, Termine oder Ablauf: Was gilt"), set())

    def test_stichwortliste_umbrochener_satz(self):
        self.assertEqual(regeln(
            "Die Regeln gelten für jeden Text, auch als\nEntwurf oder Variante im Chat: Artikel, Berichte und Posts."), set())
        self.assertIn("stichwortliste", regeln(
            "Danke für Ihr Interesse.\nRückfrage oder Reklamation: Melden Sie sich bei uns."))

    def test_floskel_und_frage(self):
        self.assertIn("floskel", regeln("Kurz gesagt, es passt."))
        self.assertIn("floskel", regeln("Gerne! Der Bericht folgt."))
        self.assertIn("ueberleitungsfrage", regeln("Was bedeutet das konkret? Wir sparen Zeit."))

    def test_ueberleitungsfrage_als_ueberschrift(self):
        self.assertEqual(regeln("## Und jetzt?\n\nWir sparen Zeit."), set())
        self.assertEqual(regeln("> ## Und jetzt?\n>\n> Wir sparen Zeit."), set())

    def test_stichwortliste_mit_fettem_schlagwort(self):
        self.assertEqual(regeln("__Kosten, Termine oder Ablauf__: Die Details folgen nächste Woche."), set())

    def test_verben(self):
        self.assertIn("verb-ausweichend", regeln("Das Haus dient als Museum."))
        self.assertIn("verb-steif", regeln("Er verfasste drei Bücher."))
        self.assertEqual(regeln("Das Haus ist ein Museum. Er schrieb drei Bücher."), set())


class Form(unittest.TestCase):
    def test_inline_header(self):
        self.assertIn("inline-header", regeln("- **Flexibilität:** Das System passt sich an."))
        self.assertEqual(regeln("- Das System passt sich an."), set())

    def test_fett(self):
        text = "**Eins** und **zwei** und **drei** sind fett."
        self.assertIn("fett", regeln(text))
        self.assertEqual(regeln("Ein **wichtiger** Begriff in einem längeren Satz mit vielen Wörtern."), set())

    def test_emoji_trennlinie_titel(self):
        self.assertIn("emoji", regeln("\U0001F680 Start"))
        self.assertIn("trennlinie", regeln("Text\n\n---\n\nText"))
        self.assertIn("titel-grossschreibung", regeln("## Die Wichtigsten Vorteile Im Überblick"))
        self.assertEqual(regeln("## Die wichtigsten Vorteile im Überblick"), set())

    def test_frontmatter_ist_keine_trennlinie(self):
        self.assertEqual(regeln("---\nname: test\n---\n\nText."), set())

    def test_listenzeichen(self):
        self.assertIn("listenzeichen", regeln("• Punkt eins"))


class Zeichen(unittest.TestCase):
    def test_gemischte_anfuehrungszeichen(self):
        self.assertIn("anfuehrungszeichen", regeln('Er sagte „gut“ und dann "schlecht".'))

    def test_gerade_zeichen_im_code(self):
        self.assertEqual(regeln('Er sagte „gut“. Der Befehl lautet `echo "x"`.'), set())

    def test_codeblock(self):
        self.assertEqual(regeln(f'```\nDas ist gut {HG} sehr "gut"\n```'), set())

    def test_zollzeichen(self):
        self.assertEqual(regeln('Ein 27" Monitor steht bereit.'), set())
        self.assertEqual(regeln('Ein 27" Monitor, genannt „breit“, steht bereit.'), set())
        self.assertIn("anfuehrungszeichen", regeln('Ein 27" Monitor heißt "breit".'))
        self.assertIn("anfuehrungszeichen", regeln('Eine Quote wie „38 von 38" hilft nicht.'))
        self.assertIn("anfuehrungszeichen", regeln('Erst „38 von 38", dann „alles gut“.'))
        self.assertEqual(regeln('Er sagte: „Der 27"-Monitor ist gut.“'), set())
        self.assertEqual(regeln('Er sagte: „Ich nehme 27"“, und ging.'), set())

    def test_betrag(self):
        self.assertEqual(regeln(f"Das kostet 12,{HG} im Monat."), {"betrag"})

    def test_platzhalter(self):
        self.assertIn("platzhalter", regeln("Sehr geehrte [Name einfügen],"))
        self.assertIn("platzhalter", regeln("Die Zahlen fehlen noch [TODO]."))
        self.assertEqual(regeln("Siehe [Name](https://example.at)."), set())


class Wortliste(unittest.TestCase):
    def test_bundesdeutsch(self):
        self.assertIn("wortliste", regeln("Im Januar treffen wir uns."))
        self.assertIn("wortliste", regeln("Das macht Sinn."))
        self.assertEqual(regeln("Im Jänner treffen wir uns."), set())

    def test_zitat_bleibt(self):
        self.assertEqual(regeln("Im Bericht steht „Treffen im Januar“."), set())

    def test_zitat_mit_url_am_ende(self):
        self.assertEqual(regeln("Er schrieb „Treffen im Januar auf https://x.at“ dazu."), set())

    def test_zitatzeichen_im_code(self):
        self.assertIn("wortliste", regeln("Er nutzt `„` im Januar und schreibt “ dazu."))

    def test_lehnuebersetzung_jahr(self):
        self.assertIn("lehnuebersetzung", regeln("Das war in 2024 so."))

    def test_artefakt(self):
        self.assertIn("artefakt", regeln("Quelle unter https://x.at/?utm_source=chatgpt.com"))
        self.assertIn("artefakt", regeln("Viele nutzen das [cite: 1] bereits."))

    def test_zitiertes_artefakt(self):
        self.assertEqual(regeln("Die Zitiermarke „[cite: 1]“ ist entfernt."), set())

    def test_pruefen_aus(self):
        text = f"<!-- pruefen:aus -->\nIm Januar {HG} sicher.\n<!-- pruefen:an -->\nIm Jänner."
        self.assertEqual(regeln(text), set())


    def test_erwaehnung_schaltet_nicht_ab(self):
        self.assertIn("wortliste", regeln("Der Marker `<!-- pruefen:aus -->` steht hier.\n\nIm Januar."))
        self.assertIn("wortliste", regeln("Dafür gibt es pruefen:aus im Text.\n\nIm Januar."))

    def test_marker_im_codeblock_schaltet_nicht_ab(self):
        self.assertIn("wortliste", regeln("```\n<!-- pruefen:aus -->\n```\n\nIm Januar."))

    def test_offener_codezaun_im_ausnahmebereich(self):
        self.assertIn("wortliste", regeln("<!-- pruefen:aus -->\n```\nx\n<!-- pruefen:an -->\n\nIm Januar."))


# Regeln, die jede Vorher-Fassung in references/beispiele.md auslösen muss. Der
# Nominalstil ist bewusst leer: Das Skript erkennt ihn nicht, nur das Modell.
ERWARTET = {
    "Kunden-E-Mail im Klartext": {"gedankenstrich", "kontrast", "floskel", "spanne", "wortliste"},
    "Interne Teams-Nachricht": {"inline-header", "verb-ausweichend"},
    "Kontaktabsatz mit Stichwortliste": {"stichwortliste"},
    "Artikelabsatz mit aufgeblähter Bedeutung": {"gedankenstrich"},
    "Dossier-Absatz im Nominalstil": set(),
    "Marketing-Post": {"emoji", "kontrast", "gedankenstrich", "doppelpunkt-pointe"},
}


class Beispiele(unittest.TestCase):
    def test_vorher_fassungen_werden_erkannt(self):
        fassungen: dict[str, list[str]] = {}
        titel, innen = "", False
        for zeile in (SKILL / "references" / "beispiele.md").read_text(encoding="utf-8").splitlines():
            if zeile.startswith("## "):
                titel = zeile[3:].strip()
            elif zeile.strip() == "<!-- pruefen:aus -->":
                innen = True
            elif zeile.strip() == "<!-- pruefen:an -->":
                innen = False
            elif innen:
                fassungen.setdefault(titel, []).append(zeile)
        self.assertEqual(set(fassungen), set(ERWARTET))
        for titel, erwartet in ERWARTET.items():
            with self.subTest(titel=titel):
                self.assertLessEqual(erwartet, regeln("\n".join(fassungen[titel])))


class Kommandozeile(unittest.TestCase):
    def lauf(self, *args: str, eingabe: str = "", cwd: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SKRIPT), *args],
            input=eingabe.encode("utf-8"), capture_output=True, cwd=cwd,
        )

    def test_ohne_treffer(self):
        self.assertEqual(self.lauf("-", eingabe="Ein schlichter Satz.").returncode, 0)

    def test_mit_treffer(self):
        self.assertEqual(self.lauf("-", eingabe=f"Gut {HG} sehr gut.").returncode, 1)

    def test_fehlende_wortliste(self):
        ergebnis = self.lauf("--wortliste", "/gibt/es/nicht.md", "-", eingabe="Text.")
        self.assertEqual(ergebnis.returncode, 2)

    def test_falsche_spalten(self):
        with tempfile.TemporaryDirectory() as ordner:
            falsch = Path(ordner) / "falsch.md"
            falsch.write_text("| A | B | C |\n|---|---|---|\n| x | y | z |\n", encoding="utf-8")
            for option in ("--wortliste", "--artefakte"):
                with self.subTest(option=option):
                    self.assertEqual(self.lauf(option, str(falsch), "-", eingabe="Text.").returncode, 2)

    def test_offener_ausnahmebereich(self):
        ergebnis = self.lauf("-", eingabe="<!-- pruefen:aus -->\nText.")
        self.assertEqual(ergebnis.returncode, 2)
        self.assertIn("pruefen:an", ergebnis.stderr.decode("utf-8"))

    def test_anderer_arbeitsordner(self):
        with tempfile.TemporaryDirectory() as ordner:
            ergebnis = self.lauf("-", eingabe="Im Januar.", cwd=ordner)
        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("wortliste", ergebnis.stdout.decode("utf-8"))

    def test_regeln_ohne_datei(self):
        ergebnis = self.lauf("--regeln")
        self.assertEqual(ergebnis.returncode, 0)
        self.assertIn("gedankenstrich:", ergebnis.stdout.decode("utf-8"))

    def test_pruefung_ohne_datei(self):
        ergebnis = self.lauf()
        self.assertEqual(ergebnis.returncode, 2)
        self.assertIn("mindestens eine Datei", ergebnis.stderr.decode("utf-8"))

    def test_main_ohne_datei_gibt_zwei_zurueck(self):
        self.assertEqual(pruefen.main([]), 2)

    def test_regeln_als_json(self):
        ergebnis = self.lauf("--regeln", "--json")
        self.assertEqual(ergebnis.returncode, 0)
        self.assertIn("gedankenstrich", json.loads(ergebnis.stdout.decode("utf-8")))

    def test_regeln_mit_datei_wird_abgelehnt(self):
        with tempfile.TemporaryDirectory() as ordner:
            datei = Path(ordner) / "text.md"
            datei.write_text(f"Gut {HG} sehr gut.", encoding="utf-8")
            ergebnis = self.lauf("--regeln", str(datei))
        self.assertEqual(ergebnis.returncode, 2)
        self.assertIn("--regeln", ergebnis.stderr.decode("utf-8"))

    def test_regeln_mit_ignoriere_regel_wird_abgelehnt(self):
        self.assertEqual(self.lauf("--regeln", "--ignoriere-regel", "gibtsnicht").returncode, 2)

    def test_dateien_vor_und_nach_option(self):
        with tempfile.TemporaryDirectory() as ordner:
            a = Path(ordner) / "a.md"
            b = Path(ordner) / "b.md"
            a.write_text("Ein Satz.", encoding="utf-8")
            b.write_text("Im Januar.", encoding="utf-8")
            ergebnis = self.lauf(str(a), "--json", str(b))
        self.assertEqual(ergebnis.returncode, 1)
        treffer = json.loads(ergebnis.stdout.decode("utf-8"))
        self.assertEqual({t["datei"] for t in treffer}, {str(b)})

    def test_hilfe_zeigt_datei_als_pflicht(self):
        hilfe = self.lauf("-h").stdout.decode("utf-8")
        self.assertIn("DATEI [DATEI ...]", hilfe)
        self.assertNotIn("[DATEI ...]]", hilfe)

    def test_unbekannte_regel(self):
        self.assertEqual(self.lauf("--ignoriere-regel", "gibtsnicht", "-", eingabe="x").returncode, 2)


if __name__ == "__main__":
    unittest.main()
