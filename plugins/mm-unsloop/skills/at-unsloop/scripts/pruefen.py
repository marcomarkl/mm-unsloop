#!/usr/bin/env python3
"""Prüft deutsche Texte auf Muster, die maschinell wirken.

Aufruf:
    python3 pruefen.py DATEI [DATEI ...]
    python3 pruefen.py - <<'EOF'
    Text
    EOF

Treffer sind Hinweise, keine Urteile. Exit-Code 0 ohne Treffer, 1 mit
Treffern, 2 bei Fehlern (etwa wenn die Wortliste fehlt oder ein pruefen:aus
ohne passendes pruefen:an bleibt).

Nur Python-Standardbibliothek, ab Python 3.9.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKILL_ORDNER = Path(__file__).resolve().parent.parent
STANDARD_WORTLISTE = SKILL_ORDNER / "references" / "oesterreichisch.md"
STANDARD_ARTEFAKTE = SKILL_ORDNER / "references" / "artefakte.md"

# Halbgeviertstrich, Geviertstrich und Horizontalstrich, als Escape geschrieben,
# damit die Datei selbst keines der Zeichen enthält.
STRICHE = "\u2013\u2014\u2015"
STRICH_KLASSE = "(?:--|[-\u2013\u2014])"

REGELN = {
    "gedankenstrich": "Komma, Punkt oder Klammer statt Gedankenstrich",
    "spanne": "Spanne mit „bis“ schreiben",
    "kontrast": "Kontrastfigur, prüfen ob sie nötig ist (Häufung meiden)",
    "verbindungswort": "mehrere Absätze beginnen mit Verbindungswörtern",
    "doppelpunkt-pointe": "Doppelpunkt als Pointe, besser als ganzer Satz",
    "stichwortliste": "Stichwörter vor Doppelpunkt ohne Verb, besser ein Satz mit Verb",
    "floskel": "Floskel oder Chat-Rest, meist streichbar",
    "ueberleitungsfrage": "rhetorische Überleitungsfrage, besser direkt sagen",
    "inline-header": "Liste mit fettem Schlagwort und Doppelpunkt",
    "listenzeichen": "kopiertes Listenzeichen, Listenformat des Zielsystems verwenden",
    "fett": "viel Fettdruck, nur wenige Schlüsselbegriffe hervorheben",
    "anfuehrungszeichen": "Anführungszeichen uneinheitlich, im Fließtext „so“",
    "verb-ausweichend": "ausweichendes Verb, oft reicht „ist“ oder „hat“",
    "verb-steif": "steifes Verb, schlichteres nehmen",
    "wortliste": "bundesdeutsches Wort oder Lehnübersetzung",
    "lehnuebersetzung": "„in“ vor Jahreszahl, besser „2024“ oder „im Jahr 2024“",
    "betrag": "Betrag mit Strich, besser „12 Euro“ oder „€ 12,00“",
    "artefakt": "Rest eines fremden Werkzeugs, entfernen",
    "platzhalter": "Platzhalter im Text",
    "emoji": "Emoji am Zeilenanfang",
    "trennlinie": "dekorative Trennlinie",
    "titel-grossschreibung": "Überschrift mit englischer Großschreibung",
}


class PruefFehler(Exception):
    """Fehler, der das Prüfen unmöglich macht (Exit-Code 2)."""


@dataclass
class Treffer:
    datei: str
    zeile: int
    regel: str
    ausschnitt: str
    hinweis: str


# ---------------------------------------------------------------------------
# Datenquellen
# ---------------------------------------------------------------------------

def lies_tabelle(pfad: Path, pflichtspalten: tuple[str, ...]) -> list[dict[str, str]]:
    """Liest die erste Markdown-Tabelle, die alle Pflichtspalten hat."""
    if not pfad.is_file():
        raise PruefFehler(f"Datei nicht gefunden: {pfad}")
    kopf: list[str] | None = None
    daten: list[dict[str, str]] = []
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        s = zeile.strip()
        if not s.startswith("|"):
            if kopf is not None and daten:
                break
            continue
        zellen = [z.strip() for z in s.strip("|").split("|")]
        if kopf is None:
            if all(p in zellen for p in pflichtspalten):
                kopf = zellen
            continue
        if set("".join(zellen)) <= set("-: "):
            continue
        daten.append(dict(zip(kopf, zellen)))
    if kopf is None or not daten:
        spalten = ", ".join(pflichtspalten)
        raise PruefFehler(f"Keine Tabelle mit den Spalten {spalten} in {pfad}")
    return daten


def lade_wortliste(pfad: Path) -> list[tuple[re.Pattern[str], str, str]]:
    eintraege = []
    for zeile in lies_tabelle(pfad, ("Statt", "Besser", "Prüfen")):
        if zeile.get("Prüfen", "").strip().lower() != "ja":
            continue
        besser = zeile.get("Besser", "").strip()
        for form in zeile.get("Statt", "").split("/"):
            form = form.strip().strip("`")
            if not form:
                continue
            kern = re.escape(form).replace(r"\ ", r"\s+")
            muster = re.compile(r"\b" + kern + r"(?:e|en|er|es|n|s|in|innen)?\b", re.IGNORECASE)
            eintraege.append((muster, form, besser))
    if not eintraege:
        raise PruefFehler(f"Wortliste ohne Einträge mit „ja“: {pfad}")
    return eintraege


def lade_artefakte(pfad: Path) -> list[tuple[str, str]]:
    eintraege = []
    for zeile in lies_tabelle(pfad, ("Muster", "Herkunft")):
        muster = zeile.get("Muster", "").strip().strip("`")
        if muster:
            eintraege.append((muster, zeile.get("Herkunft", "").strip()))
    if not eintraege:
        raise PruefFehler(f"Artefaktliste ohne Einträge: {pfad}")
    return eintraege


# ---------------------------------------------------------------------------
# Maskieren: Bereiche, die nicht geprüft werden
# ---------------------------------------------------------------------------

RE_URL = re.compile(r"(?:https?://|www\.)\S+")
RE_DATEI = re.compile(
    r"[\w./-]+\.(?:md|txt|py|js|ts|json|ya?ml|csv|pdf|docx?|xlsx?|pptx?|html?|png|jpe?g|svg|zip)\b",
    re.IGNORECASE,
)
RE_INLINE_CODE = re.compile(r"`[^`\n]*`")
RE_ZITAT = re.compile(r"„[^“„\n]{0,300}“")
RE_ZITATBLOCK = re.compile(r"^\s*(?:>\s?)+")
# Nur das Ziel, damit „](“ für die Platzhalter-Prüfung sichtbar bleibt.
RE_LINKZIEL = re.compile(r"(?<=\]\()[^()\s]+(?:\([^()\s]*\)[^()\s]*)*")


def maskiere(zeile: str, zitate: bool, urls: bool = True) -> str:
    """Ersetzt nicht zu prüfende Bereiche durch Leerzeichen (Positionen bleiben).

    Markdown-Zitatzeichen am Zeilenanfang werden ebenfalls ausgeblendet, damit
    Listen in Zitatblöcken wie gewöhnliche Listen behandelt werden. Die
    Reihenfolge zählt: Zitate kommen nach dem Inline-Code, damit Zeichen im Code
    nicht als Zitat gelten, und vor den URLs, weil eine URL am Zitatende sonst
    das schließende Zeichen verschluckt.
    """
    zeichen = list(zeile)
    block = RE_ZITATBLOCK.match(zeile)
    if block:
        for i in range(block.end()):
            zeichen[i] = " "
    muster = [RE_INLINE_CODE] + ([RE_ZITAT] if zitate else []) + ([RE_LINKZIEL, RE_URL, RE_DATEI] if urls else [])
    for rx in muster:
        for m in rx.finditer("".join(zeichen)):
            for i in range(m.start(), m.end()):
                zeichen[i] = " "
    return "".join(zeichen)


# ---------------------------------------------------------------------------
# Regeln
# ---------------------------------------------------------------------------

RE_SPANNEN = [
    # Jahre: 2020-2024, 1998-99. ISO-Daten und Geschäftszahlen ausgenommen.
    re.compile(
        r"(?<![\d.\-/])(?:1[89]|20)\d{2}\s?" + STRICH_KLASSE
        + r"\s?(?:(?:1[89]|20)\d{2}|\d{2})(?![\d\-/\u2013\u2014]|\.\d)"
    ),
    # Uhrzeiten: 9-12 Uhr, 9.30-11 Uhr
    re.compile(
        r"(?<![\d.])(?:[01]?\d|2[0-4])(?:[.:][0-5]\d)?\s?" + STRICH_KLASSE
        + r"\s?(?:[01]?\d|2[0-4])(?:[.:][0-5]\d)?\s?Uhr\b"
    ),
    # Seiten: S. 12-18, Seite 12-18
    re.compile(r"\b(?:S\.|Seiten?)\s?\d+\s?" + STRICH_KLASSE + r"\s?\d+\b"),
    # Tage: 12.-14. Jänner
    re.compile(r"(?<![\d.])\d{1,2}\.\s?" + STRICH_KLASSE + r"\s?\d{1,2}\.(?=\s|$)"),
]
RE_BETRAG = re.compile(r"\d," + STRICH_KLASSE + r"{1,2}")
RE_STRICH = re.compile("[" + STRICHE + "]")
RE_DOPPELSTRICH = re.compile(r"(?<=\w)--(?=\w)")
# Doppelte Bindestriche in Ankern (#alt--neu) und HTML-Tags sind keine Gedankenstriche.
RE_ANKER = re.compile(r"#\S*|<[A-Za-z/][^<>]*>")
RE_BINDESTRICH_FREI = re.compile(r"(?<=[^\s|]) -{1,2} (?=[^\s|])")

RE_KONTRAST = [
    re.compile(r"\bnicht nur\b[^.!?]{0,150}?\bsondern\b", re.IGNORECASE),
    re.compile(r"\b(?:kein|keine|keinen|keiner|keines|nicht)\b[^.!?;]{1,60},\s*sondern\b", re.IGNORECASE),
    re.compile(r"\bes geht nicht (?:nur )?um\b", re.IGNORECASE),
]

RE_VERBINDUNG_ANFANG = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:Darüber hinaus|Zusätzlich|Außerdem|Ferner|Zudem|Des Weiteren"
    r"|Weiterhin|Überdies|Nicht zuletzt|Letztendlich|Abschließend|Andererseits|Gleichzeitig)\b"
)

RE_DOPPELPUNKT_POINTE = re.compile(
    r"(?:^\s*(?:[-*+>]\s+)?|(?<=[.!?] ))"
    r"(?:Das Ergebnis|Die Folge|Der Grund|Die Antwort|Das Fazit|Die Lösung|Der Clou"
    r"|Das Problem|Die Wahrheit|Der Haken|Das Beste|Kurz|Klar ist|Fest steht|Heißt"
    r"|Bedeutet|Sprich|Konkret|Mit anderen Worten|Übersetzt|Unterm Strich)\s?:"
)

# Stichwortliste statt Satz: Hauptwörter, mit Komma oder „oder“ gereiht, vor
# einem Doppelpunkt, nach dem ein ganzer Satz folgt. Verben sind klein
# geschrieben, daher gilt ein Abschnitt nur dann als verblos, wenn jedes klein
# geschriebene Wort ein Funktionswort ist. Listenpunkte, Überschriften und
# Tabellen sind ausgenommen, dort sind Stichwörter vor Doppelpunkt üblich.
# Ein Zeilenanfang zählt nur als Satzanfang, wenn die Zeile einen Absatz
# beginnt oder die vorige Zeile mit einem Satzzeichen endet, sonst würden
# umbrochene Sätze falsch gemeldet.
RE_STICHWORTLISTE = re.compile(r"(?:^\s*|(?<=[.!?] ))([^.!?:\n]{3,160}?):\s+(\S[^\n]*)")
RE_STICHWORT_GLIED = re.compile(r",\s*|\s+(?:oder|und|sowie)\s+")
RE_STICHWORT_WORT = re.compile(r"[A-Za-zÄÖÜäöüß-]+")
STICHWORT_KLEIN = set(
    "der die das den dem des ein eine einen einem einer eines kein keine keinen keinem keiner"
    " und oder sowie bzw an am auf aus bei beim mit nach von vom zu zum zur für über unter vor"
    " im in ins um ohne gegen durch bis zwischen neben hinter mein meine meinen meinem meiner"
    " dein deine unser unsere unseren unserem unserer ihr ihre ihren ihrem ihrer sein seine"
    " seinen seinem seiner euer eure".split()
)
STICHWORT_EINLEITUNG = {"Ob", "Egal", "Ganz"}


def stichwortlisten(maske: str, satzanfang: bool = True) -> list[tuple[int, int]]:
    s = maske.strip()
    if not s or s[0] in "#|-*+" or re.match(r"\d+[.)]\s", s) or "**" in s or "__" in s:
        return []
    funde = []
    for m in RE_STICHWORTLISTE.finditer(maske):
        vor, nach = m.group(1).strip(), m.group(2)
        if not satzanfang and not maske[:m.start(1)].strip():
            continue
        if not vor or not re.search(r",|\boder\b", vor):
            continue
        if len(RE_STICHWORT_GLIED.split(vor)) < 2 or re.search(r"\d", vor):
            continue
        woerter = RE_STICHWORT_WORT.findall(vor)
        if not 2 <= len(woerter) <= 14 or not woerter[0][0].isupper():
            continue
        if woerter[0] in STICHWORT_EINLEITUNG:
            continue
        if any(w[0].islower() and w not in STICHWORT_KLEIN for w in woerter):
            continue
        if not nach[0].isupper() or len(RE_STICHWORT_WORT.findall(nach)) < 3:
            continue
        funde.append((m.start(1), m.end(1) + 1))
    return funde


RE_FLOSKEL = re.compile(
    r"\b(?:Kurz gesagt|Kurzum|Der Punkt ist|Ehrlich gesagt|Es ist wichtig zu (?:beachten|betonen)"
    r"|Es ist erwähnenswert|Erwähnenswert ist|Es sei darauf hingewiesen"
    r"|Zusammenfassend lässt sich sagen|Abschließend lässt sich sagen|Tauchen wir ein"
    r"|Lass(?:t)? uns (?:eintauchen|einen Blick)|In der heutigen (?:schnelllebigen )?(?:Welt|Zeit)"
    r"|Gute Frage|Ich hoffe, (?:das|dies) hilft|Gerne helfe ich"
    r"|Hier ist (?:der|die|das) (?:Artikel|Text|Entwurf|Beitrag|überarbeitete))"
    r"|(?:^|(?<=\s))(?:Gerne|Gern|Natürlich|Selbstverständlich)!"
)

RE_UEBERLEITUNGSFRAGE = re.compile(
    r"\b(?:Was (?:bedeutet|heißt) das(?: konkret| für [^?]{1,40})?|Warum ist das (?:wichtig|relevant)"
    r"|Und (?:jetzt|nun|dann)|Was steckt dahinter|Woran liegt das|Wie funktioniert das"
    r"|Klingt (?:kompliziert|gut|einfach))\?"
)

RE_INLINE_HEADER = re.compile(
    r"^\s*(?:[-*+•]|\d+[.)])\s+(?:\*\*|__)[^*_\n]{1,60}?(?::(?:\*\*|__)|(?:\*\*|__)\s*:)"
)
RE_LISTENZEICHEN = re.compile(r"^\s*[•●▪◦]\s")
RE_FETT = re.compile(r"\*\*[^*\n]+?\*\*|__[^_\n]+?__")

RE_VERB_AUSWEICHEND = re.compile(
    r"\b(?:dient|dienen|diente|dienten|fungiert|fungieren|fungierte|fungierten)\s+als\b"
    r"|\bstellt\b[^.!?,;]{0,40}\bdar\b|\bverfügt über\b",
    re.IGNORECASE,
)
RE_VERB_STEIF = re.compile(
    r"\b(?:verfasste|verfassten|verstarb|verstarben|bediente sich|bedienten sich"
    r"|erachtete|erachteten|leistete Unterstützung|siedelte über)\b",
    re.IGNORECASE,
)

RE_LEHNUEBERSETZUNG_JAHR = re.compile(r"\bin (?:19|20)\d{2}\b(?!\s*(?:Fällen|Euro|Stück|Exemplaren))")

RE_PLATZHALTER = re.compile(
    r"\[[^\]\n]*?(?:einfügen|ergänzen|Platzhalter|Name|Datum|Firma|TBD|TODO|XXX)[^\]\n]*\](?!\()"
    r"|\bLorem ipsum\b|\bX{3,}\b"
)
RE_EMOJI = re.compile(
    r"^\s*(?:[-*+>]\s+|#{1,6}\s+)?[\U0001F300-\U0001FAFF☀-➿⭐✅]"
)
RE_TRENNLINIE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
# Ein Zaun öffnet mit mindestens drei Zeichen. Nach Backticks darf in der Zeile
# kein weiterer Backtick folgen, sonst ist es Inline-Code.
RE_ZAUN = re.compile(r"^\s*(`{3,}(?=[^`]*$)|~{3,})")
# „Das passt.“ beendet einen Satz ebenso wie ein Punkt allein.
RE_SATZENDE = re.compile(r"[.!?:][\"“”»)\]*_]*\s*$")
RE_ZITATGRENZE = re.compile("[„“]")
RE_MARKER = re.compile(r"^\s*<!--\s*pruefen:(aus|an)\s*-->\s*$")
RE_UEBERSCHRIFT = re.compile(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$")
FUNKTIONSWOERTER = {
    "Und", "Oder", "Aber", "Im", "In", "Am", "An", "Auf", "Aus", "Bei", "Mit", "Nach",
    "Von", "Vom", "Zu", "Zum", "Zur", "Für", "Über", "Unter", "Vor", "Der", "Die", "Das",
    "Dem", "Den", "Des", "Ein", "Eine", "Einer", "Eines", "Einem", "Einen", "Als", "Wie",
    "Ohne", "Gegen", "Durch", "Bis", "Ist", "Sind",
}
RE_WORT = re.compile(r"[\wÄÖÜäöüß-]+")


def ausschnitt(zeile: str, start: int, ende: int, rand: int = 30) -> str:
    a = max(0, start - rand)
    b = min(len(zeile), ende + rand)
    text = zeile[a:b].strip()
    return ("…" if a > 0 else "") + text + ("…" if b < len(zeile) else "")


def codezeilen(zeilen: list[str], index: int, zaun: str, offen: dict[str, int]) -> int:
    """Index der letzten Zeile des Codeblocks, der bei index beginnt.

    Ein Block endet mit demselben Zeichen in mindestens gleicher Länge. Ohne
    Gegenstück zählt nur die Zaunzeile selbst, sonst bliebe der Rest der Datei
    still ungeprüft. offen merkt sich erfolglose Suchen je Zeichen.
    """
    if len(zaun) >= offen.get(zaun[0], len(zaun) + 1):
        return index
    for i in range(index + 1, len(zeilen)):
        s = zeilen[i].strip()
        if len(s) >= len(zaun) and not s.strip(zaun[0]):
            return i
    offen[zaun[0]] = len(zaun)
    return index


def gerade_anfuehrungszeichen(zeile: str) -> list[int]:
    """Stellen gerader Anführungszeichen ohne Zollzeichen (27").

    In einem mit „ offenen Zitat ist ein Zeichen nach einer Ziffer nur dann ein
    Zollzeichen, wenn das Zitat erst danach mit “ endet („Der 27"-Monitor“),
    sonst schließt es selbst das Zitat („38 von 38").
    """
    stellen: list[int] = []
    offen = False
    grenze: re.Match[str] | None = None
    for pos, zeichen in enumerate(zeile):
        if zeichen in "„“":
            offen = zeichen == "„"
        elif zeichen == '"':
            zoll = pos > 0 and zeile[pos - 1].isdigit()
            if zoll and offen:
                if grenze is None or grenze.start() < pos:
                    grenze = RE_ZITATGRENZE.search(zeile, pos)
                zoll = grenze is not None and grenze.group(0) == "“"
            if not zoll:
                stellen.append(pos)
                offen = False
    return stellen


def dekodiere(daten: bytes, name: str) -> str:
    try:
        return daten.decode("utf-8-sig")
    except UnicodeDecodeError as fehler:
        raise PruefFehler(f"{name}: kein gültiges UTF-8 ({fehler.reason} an Stelle {fehler.start})") from fehler


def pruefe_text(
    text: str,
    datei: str,
    wortliste: list[tuple[re.Pattern[str], str, str]],
    artefakte: list[tuple[str, str]],
    ignoriert: set[str] | None = None,
) -> list[Treffer]:
    ignoriert = ignoriert or set()
    treffer: list[Treffer] = []

    def melde(nr: int, regel: str, roh: str, start: int, ende: int, hinweis: str | None = None) -> None:
        if regel in ignoriert:
            return
        treffer.append(Treffer(datei, nr, regel, ausschnitt(roh, start, ende), hinweis or REGELN[regel]))

    zeilen = text.splitlines()

    # Aktive Zeilen bestimmen: Codeblöcke, pruefen:aus-Bereiche und
    # Frontmatter-Begrenzer werden übersprungen. Marker zählen nur als eigene
    # Kommentarzeile. Im pruefen:aus-Bereich zählen keine Codezäune, sonst
    # verschluckt ein offener Zaun den Endmarker.
    aktiv: list[tuple[int, str] | None] = []
    code_bis = -1  # letzte Zeile des laufenden Codeblocks
    ohne_ende: dict[str, int] = {}
    aus_seit: int | None = None
    frontmatter = bool(zeilen) and zeilen[0].strip() == "---"
    for index, roh in enumerate(zeilen):
        nr = index + 1
        s = roh.strip()
        if frontmatter:
            if index == 0:
                aktiv.append(None)
                continue
            if s == "---":
                frontmatter = False
                aktiv.append(None)
                continue
        if index <= code_bis:
            aktiv.append(None)
            continue
        marker = RE_MARKER.match(roh)
        if marker:
            aus_seit = nr if marker.group(1) == "aus" else None
            aktiv.append(None)
            continue
        if aus_seit is not None:
            aktiv.append(None)
            continue
        beginn = RE_ZAUN.match(roh)
        if beginn:
            code_bis = codezeilen(zeilen, index, beginn.group(1), ohne_ende)
            aktiv.append(None)
            continue
        aktiv.append((nr, roh))
    if aus_seit is not None:
        raise PruefFehler(f"{datei}: pruefen:aus in Zeile {aus_seit} ohne passendes pruefen:an")

    absatzanfaenge: list[tuple[int, str, re.Match[str]]] = []
    neuer_absatz = True
    deutsche_zeichen = False
    gerade_zeichen: list[tuple[int, str, int]] = []
    englische_zeichen: list[tuple[int, str, int]] = []
    fett_woerter = 0
    fett_bereiche = 0
    erste_fett: tuple[int, str, int, int] | None = None
    woerter_gesamt = 0

    vorige_zeile = ""
    for eintrag in aktiv:
        if eintrag is None:
            neuer_absatz = True
            continue
        nr, roh = eintrag
        # Eine leere Zeile, auch eine leere Zitatzeile („>“), beendet den Absatz.
        if not RE_ZITATBLOCK.sub("", roh).strip():
            neuer_absatz = True
            continue
        satzanfang = neuer_absatz or bool(RE_SATZENDE.search(vorige_zeile))
        vorige_zeile = roh

        maske = maskiere(roh, zitate=True)
        maske_ohne_zitat = maskiere(roh, zitate=False)
        ist_ueberschrift = bool(RE_UEBERSCHRIFT.match(maske_ohne_zitat))

        # Artefakte stecken oft in URLs, daher bleiben URLs hier sichtbar.
        # Zitierte Erwähnungen („[cite: 1]“ in einer Änderungsliste) zählen nicht.
        maske_artefakt = maskiere(roh, zitate=True, urls=False)
        for muster, herkunft in artefakte:
            pos = maske_artefakt.find(muster)
            if pos >= 0:
                melde(nr, "artefakt", roh, pos, pos + len(muster), f"Rest aus {herkunft}: {muster}")

        # Spannen und Beträge zuerst, damit ihre Striche nicht doppelt zählen.
        belegt: set[int] = set()
        for rx in RE_SPANNEN:
            for m in rx.finditer(maske):
                if belegt.intersection(range(m.start(), m.end())):
                    continue
                melde(nr, "spanne", roh, m.start(), m.end())
                belegt.update(range(m.start(), m.end()))
        for m in RE_BETRAG.finditer(maske):
            melde(nr, "betrag", roh, m.start(), m.end())
            belegt.update(range(m.start(), m.end()))
        for m in RE_STRICH.finditer(maske):
            if m.start() not in belegt:
                melde(nr, "gedankenstrich", roh, m.start(), m.end())
        anker: set[int] = set()
        for m in RE_ANKER.finditer(maske):
            anker.update(range(m.start(), m.end()))
        for m in RE_DOPPELSTRICH.finditer(maske):
            if m.start() not in belegt and m.start() not in anker:
                melde(nr, "gedankenstrich", roh, m.start(), m.end(), "doppelter Bindestrich als Gedankenstrich")
        for m in RE_BINDESTRICH_FREI.finditer(maske):
            if m.start() not in belegt:
                melde(nr, "gedankenstrich", roh, m.start(), m.end(), "freistehender Bindestrich als Gedankenstrich")

        kontrast_belegt: set[int] = set()
        for rx in RE_KONTRAST:
            for m in rx.finditer(maske):
                if kontrast_belegt.intersection(range(m.start(), m.end())):
                    continue
                melde(nr, "kontrast", roh, m.start(), m.end())
                kontrast_belegt.update(range(m.start(), m.end()))

        if neuer_absatz and not ist_ueberschrift:
            m = RE_VERBINDUNG_ANFANG.match(maske)
            if m:
                absatzanfaenge.append((nr, roh, m))
        neuer_absatz = ist_ueberschrift

        for m in RE_DOPPELPUNKT_POINTE.finditer(maske):
            melde(nr, "doppelpunkt-pointe", roh, m.start(), m.end())
        if not ist_ueberschrift:
            for a, b in stichwortlisten(maske, satzanfang):
                melde(nr, "stichwortliste", roh, a, b)
        for m in RE_FLOSKEL.finditer(maske):
            melde(nr, "floskel", roh, m.start(), m.end())
        if not ist_ueberschrift:
            for m in RE_UEBERLEITUNGSFRAGE.finditer(maske):
                melde(nr, "ueberleitungsfrage", roh, m.start(), m.end())

        m = RE_INLINE_HEADER.match(maske)
        if m:
            melde(nr, "inline-header", roh, m.start(), m.end())
        m = RE_LISTENZEICHEN.match(maske)
        if m:
            melde(nr, "listenzeichen", roh, m.start(), m.end())

        for m in RE_FETT.finditer(maske):
            fett_bereiche += 1
            fett_woerter += len(RE_WORT.findall(m.group(0)))
            if erste_fett is None:
                erste_fett = (nr, roh, m.start(), m.end())
        woerter_gesamt += len(RE_WORT.findall(maske))

        if "„" in maske_ohne_zitat or "„" in roh:
            deutsche_zeichen = True
        for pos in gerade_anfuehrungszeichen(maske_ohne_zitat):
            gerade_zeichen.append((nr, roh, pos))
        pos = maske_ohne_zitat.find("”")
        if pos >= 0:
            englische_zeichen.append((nr, roh, pos))

        for m in RE_VERB_AUSWEICHEND.finditer(maske):
            melde(nr, "verb-ausweichend", roh, m.start(), m.end())
        for m in RE_VERB_STEIF.finditer(maske):
            melde(nr, "verb-steif", roh, m.start(), m.end())

        for muster, form, besser in wortliste:
            for m in muster.finditer(maske):
                melde(
                    nr, "wortliste", roh, m.start(), m.end(),
                    f"„{m.group(0)}“: besser „{besser}“ (Zitate und Eigennamen bleiben unverändert)",
                )
        for m in RE_LEHNUEBERSETZUNG_JAHR.finditer(maske):
            melde(nr, "lehnuebersetzung", roh, m.start(), m.end())

        for m in RE_PLATZHALTER.finditer(maske):
            melde(nr, "platzhalter", roh, m.start(), m.end())
        m = RE_EMOJI.match(maske)
        if m:
            melde(nr, "emoji", roh, m.start(), m.end())
        if RE_TRENNLINIE.match(roh):
            melde(nr, "trennlinie", roh, 0, len(roh))

        ue = RE_UEBERSCHRIFT.match(maske)
        if ue:
            titel = ue.group(1)
            for teil in titel.split(":"):
                woerter = teil.split()
                gross = [w for w in woerter[1:] if w.strip("„“,.?!()") in FUNKTIONSWOERTER]
                if gross:
                    melde(nr, "titel-grossschreibung", roh, 0, len(roh),
                          f"„{gross[0]}“ in der Überschrift kleinschreiben")
                    break

    if len(absatzanfaenge) >= 2:
        for nr, roh, m in absatzanfaenge:
            melde(nr, "verbindungswort", roh, m.start(), m.end())

    if erste_fett and fett_bereiche >= 3 and woerter_gesamt and fett_woerter / woerter_gesamt > 0.05:
        nr, roh, a, b = erste_fett
        anteil = round(100 * fett_woerter / woerter_gesamt)
        melde(nr, "fett", roh, a, b, f"{fett_bereiche} fette Stellen, rund {anteil} % der Wörter")

    if deutsche_zeichen and gerade_zeichen:
        nr, roh, pos = gerade_zeichen[0]
        melde(nr, "anfuehrungszeichen", roh, pos, pos + 1,
              "gerade Anführungszeichen neben „deutschen“, im Fließtext einheitlich „so“")
    elif gerade_zeichen:
        nr, roh, pos = gerade_zeichen[0]
        melde(nr, "anfuehrungszeichen", roh, pos, pos + 1,
              "gerade Anführungszeichen im Fließtext, besser „so“")
    if englische_zeichen:
        nr, roh, pos = englische_zeichen[0]
        melde(nr, "anfuehrungszeichen", roh, pos, pos + 1, "englisches Anführungszeichen, im Deutschen „so“")

    treffer.sort(key=lambda t: (t.datei, t.zeile))
    return treffer


# ---------------------------------------------------------------------------
# Kommandozeile
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    for strom in (sys.stdout, sys.stderr):
        if hasattr(strom, "reconfigure"):
            strom.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Prüft deutsche Texte auf maschinell wirkende Muster.",
        usage="%(prog)s [Optionen] DATEI [DATEI ...]\n       %(prog)s --regeln [--json]",
    )
    # nargs="*", damit --regeln ohne Datei funktioniert. Für die Prüfung selbst
    # wird unten mindestens eine Datei verlangt.
    parser.add_argument("dateien", nargs="*", metavar="DATEI",
                        help="Datei (Klartext oder Markdown) oder - für die Standardeingabe")
    parser.add_argument("--json", action="store_true", help="Treffer als JSON ausgeben")
    parser.add_argument("--ignoriere-regel", action="append", default=[], metavar="REGEL",
                        help="Regel überspringen, mehrfach möglich")
    parser.add_argument("--regeln", action="store_true", help="alle Regeln auflisten und beenden")
    parser.add_argument("--wortliste", type=Path, default=STANDARD_WORTLISTE, help=argparse.SUPPRESS)
    parser.add_argument("--artefakte", type=Path, default=STANDARD_ARTEFAKTE, help=argparse.SUPPRESS)
    # parse_intermixed_args erlaubt Dateien vor und nach Optionen (a.md --json b.md).
    args = parser.parse_intermixed_args(argv)

    if args.regeln:
        if args.dateien or args.ignoriere_regel:
            print("Fehler: --regeln listet nur die Regeln auf und prüft keine Dateien. "
                  "Für eine Prüfung --regeln weglassen.", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(REGELN, ensure_ascii=False, indent=2))
        else:
            for name, text in REGELN.items():
                print(f"{name}: {text}")
        return 0

    if not args.dateien:
        print("Fehler: mindestens eine Datei oder - für die Standardeingabe angeben.", file=sys.stderr)
        return 2

    unbekannt = [r for r in args.ignoriere_regel if r not in REGELN]
    if unbekannt:
        print(f"Unbekannte Regel: {', '.join(unbekannt)}. Liste mit --regeln.", file=sys.stderr)
        return 2

    try:
        wortliste = lade_wortliste(args.wortliste)
        artefakte = lade_artefakte(args.artefakte)
        alle: list[Treffer] = []
        for datei in args.dateien:
            if datei == "-":
                name = "<stdin>"
                text = dekodiere(sys.stdin.buffer.read(), name)
            else:
                pfad = Path(datei)
                if not pfad.is_file():
                    raise PruefFehler(f"Datei nicht gefunden: {datei}")
                name = datei
                text = dekodiere(pfad.read_bytes(), name)
            alle.extend(pruefe_text(text, name, wortliste, artefakte, set(args.ignoriere_regel)))
    except (PruefFehler, UnicodeDecodeError, OSError) as fehler:
        print(f"Fehler: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([asdict(t) for t in alle], ensure_ascii=False, indent=2))
    elif alle:
        for t in alle:
            print(f"{t.datei}:{t.zeile}: [{t.regel}] {t.hinweis}")
            print(f"    {t.ausschnitt}")
        print(f"\n{len(alle)} Hinweise. Jeden einzeln abwägen, nicht blind ersetzen.")
    else:
        print("Keine Treffer.")
    return 1 if alle else 0


if __name__ == "__main__":
    sys.exit(main())
