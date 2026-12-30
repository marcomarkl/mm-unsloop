# CLAUDE.md

Diese Datei leitet Claude Code (claude.ai/code) bei der Arbeit in diesem Repository an.

## Worum es geht

Das Repository ist ein Plugin mit zwei Skills im offenen SKILL.md-Format: `at-unsloop` für österreichisches Deutsch und `en-unsloop` für amerikanisches Englisch. Beide enthalten Schreibregeln für Texte, die andere lesen sollen. Sie laufen anbieterneutral in der Claude-App, in Cowork, in Claude Code, in Codex und in ChatGPT. Einen Build-Schritt gibt es nicht.

Beide Skills haben denselben Bau. Alles Sprachliche, also Wortlisten, Muster, Formate und Beispiele, ist je Sprache eigens geschrieben und nicht übersetzt. Entstanden ist das Repository aus den früheren Repos at-unsloop und en-unsloop, deren Historie hier weiterläuft.

## Befehle

In der Claude-Desktop-App liegt `claude` nicht im PATH. Die dritte Zeile findet die Binary, die mit der App kommt.

```bash
AT=plugins/mm-unsloop/skills/at-unsloop
EN=plugins/mm-unsloop/skills/en-unsloop
CLAUDE=$(ls -d "$HOME/Library/Application Support/Claude/claude-code"/*/*/claude.app/Contents/MacOS/claude | tail -1)
python3 -m unittest discover tests                          # alle Tests samt Selbstprüfung
/usr/bin/python3 -m unittest discover tests                 # dasselbe mit Python 3.9
python3 -m unittest tests.test_pruefen.Spannen.test_jahre   # ein einzelner Test
python3 $AT/scripts/pruefen.py - < text.txt                 # deutschen Text prüfen
python3 $EN/scripts/check.py - < text.txt                   # englischen Text prüfen
python3 $AT/scripts/pruefen.py --regeln                     # Regelnamen, englisch: --rules
"$CLAUDE" plugin validate .                                 # Marktplatz
"$CLAUDE" plugin validate plugins/mm-unsloop                # Plugin
```

Beide Skripte enden mit 0 ohne Treffer, mit 1 bei Treffern und mit 2 bei Fehlern: fehlende oder unlesbare Datei, falsche Spalten, unbekannte Regel, keine Datei, ein Ausnahmebereich ohne Endmarker. Sie bleiben mit Python 3.9 lauffähig und brauchen nur die Standardbibliothek.

## Aufbau, der sich erst über mehrere Dateien erschließt

Zwei Ökosysteme teilen sich denselben Plugin-Ordner, jedes mit eigenem Manifest und eigenem Marktplatz.

- Claude liest `.claude-plugin/marketplace.json` im Hauptordner und `plugins/mm-unsloop/.claude-plugin/plugin.json`.
- Codex und ChatGPT lesen `.agents/plugins/marketplace.json` im Hauptordner und `plugins/mm-unsloop/plugin.json` im Format „Agent Plugins“. Dessen Schema verbietet zusätzliche Felder. Erlaubt sind nur `$schema`, `name`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords` und `extensions`.

Version und Beschreibung stehen in beiden Manifesten gleich, die Beschreibung auch im Marktplatz für Claude. `tests/test_paket.py` prüft das. Die Skills finden beide Seiten über die Konvention `skills/<name>/SKILL.md`, ein Feld `skills` braucht es nicht.

Jeder Skill-Ordner ist in sich vollständig. Dateien, die sich Skills über Ordnergrenzen teilen, sind für den Chat in Claude, für Cowork und für ChatGPT nicht dokumentiert, und die einzelnen Skill-ZIPs enthielten sie nicht. Deshalb gibt es zwei Prüfskripte und zwei Artefaktlisten.

`SKILL.md` wird bei jedem Auslösen geladen, die Dateien in `references/` nur bei Bedarf. Details, Listen und Beispiele gehören deshalb nach `references/`. README.md, README.en.md und `docs/` sind für Menschen, diese Datei ist für Claude Code. Die Skills laden keine davon.

Firmen bekommen das Plugin über das ZIP am Release oder über das Vorlagen-Repo `marcomarkl/mm-unsloop-firmenvorlage`. Dieses enthält eine Kopie von `plugins/mm-unsloop` und einen Workflow, der bei neuen Releases einen Pull Request öffnet. Er verlässt sich auf Tags der Form `v1.2.3`, auf den Pfad `plugins/mm-unsloop` und auf Name und Version in beiden Manifesten. Wer daran etwas ändert, bricht die Updates in allen Firmen-Repos.

## Prüfskripte

### Tabellen als Daten

Die Markdown-Tabellen in `references/` sind zugleich die Daten der Skripte, eine zweite Kopie im Code gibt es nicht. Gelesen wird jeweils die erste Tabelle mit den genannten Spalten.

| Datei | Spalten | Besonderheit |
|---|---|---|
| `oesterreichisch.md` | `Statt`, `Besser`, `Prüfen` | nur Zeilen mit `ja`, Endungen ergänzt das Skript |
| `artefakte.md` | `Muster`, `Herkunft` | wörtliche Teilzeichenketten ohne Backticks |
| `american.md` | `Instead`, `Better`, `Check` | nur Zeilen mit `yes`, jede Form ausgeschrieben |
| `ai-vocabulary.md` | `Word`, `Plainer` | jede Form ausgeschrieben |
| `artifacts.md` | `Pattern`, `Source` | dieselben Muster wie in `artefakte.md`, ein Test vergleicht sie |

Varianten sind mit `/` getrennt. Das englische Skript ergänzt keine Endungen, damit ein britischer Stamm nicht amerikanische Wörter wie „programmer“ oder den Plural „analyses“ trifft. Wer Spaltennamen ändert, bricht das Skript (Exit 2). Beide Skripte suchen `references/` relativ zu ihrem eigenen Ort.

### Ausnahmebereiche

Die Tabellen und die absichtlich fehlerhaften Beispiele stehen zwischen `<!-- pruefen:aus -->` und `<!-- pruefen:an -->`, im Englischen zwischen `<!-- check:off -->` und `<!-- check:on -->`. Ein Marker zählt nur als eigene Kommentarzeile. Eine Erwähnung wie in diesem Absatz schaltet nichts ab. Fehlt der Endmarker, endet das Skript mit Exit 2. Im Ausnahmebereich zählen keine Codezäune, sonst verschluckt ein offener Zaun den Endmarker.

Ein Codeblock endet nur mit demselben Zeichen in mindestens gleicher Länge. Ein Zaun ohne Gegenstück zählt nicht als Codeblock, sonst bliebe der Rest der Datei still ungeprüft.

### Maskierung

Geprüft wird zeilenweise auf einer maskierten Kopie, die Positionen bleiben erhalten. Die Reihenfolge zählt: zuerst Inline-Code, dann Zitate, dann Linkziele, URLs und Dateinamen. Zitate kommen vor den URLs, weil eine URL am Zitatende sonst das schließende Zeichen verschluckt. Codeblöcke, Ausnahmebereiche und die Begrenzer des Frontmatters werden übersprungen.

- Artefakte werden mit sichtbaren URLs geprüft, weil Tracking-Parameter in Links stecken.
- Die Prüfung der Anführungszeichen lässt Zitate sichtbar, sonst fände sie nichts.
- Der doppelte Bindestrich zählt in Ankern (`#alt--neu`) und in HTML-Tags nicht.
- Im Englischen werden gerade Zitate nur bei einer geraden Anzahl von Zeichen in der Zeile maskiert, weil Zollzeichen sonst die Paare verschieben.

Spannen und Beträge werden vor den Strichen geprüft, damit ein Strich nicht doppelt zählt. Neue Regeln brauchen einen Eintrag in `REGELN` oder `RULES`, sonst lassen sie sich nicht abschalten.

### Regeln mit Ermessen im englischen Skript

- `em-dash` meldet Geviertstrich und Horizontalstrich immer, dazu den doppelten Bindestrich zwischen Wörtern und den freistehenden Bindestrich.
- `en-dash` lässt den Halbgeviertstrich nur in Zahlenspannen zu. Links stehen Ziffer, Prozentzeichen, Jahrzehnt oder Tageszeit, rechts Ziffer oder Dollarzeichen. Zwischen zwei Ziffern kann das Skript eine Spanne nicht von einer Rechnung oder einem Spielstand unterscheiden und meldet nichts.
- `ai-vocabulary` meldet erst ab drei verschiedenen Tabellenzeilen je Datei, in Dateien über 1.000 Wörtern ab drei je 1.000 Wörter (`VOCABULARY_MIN_ROWS`, `VOCABULARY_WORDS_PER_BLOCK`). Wörter mit üblicher wörtlicher Bedeutung stehen nur als bildliche Wendung in der Liste.
- `title-case` meldet ein großgeschriebenes Funktionswort immer. Überschriften, in denen jedes Inhaltswort groß ist, meldet es erst ab zwei je Datei, weil eine einzelne mit Produktnamen genauso aussieht. Abkürzungen und Wörter mit großem Buchstaben im Inneren zählen nicht.
- `keyword-list` meldet Hauptwörter vor einem Doppelpunkt, die mit „or“ oder mit Kommas und „and“ gereiht sind, wenn danach mindestens drei Wörter folgen. Englische Hauptwörter sind klein geschrieben, das Skript erkennt ein fehlendes Verb daher nur an Ersatzmerkmalen. Ausgenommen sind Abschnitte mit Pronomen, Hilfsverb, Kurzform, „to“ vor einem Verb oder Vergangenheitsform ohne Artikel. Dazu kommen Glieder, die mit Präposition, Zahlwort oder Ausruf beginnen oder einen Großbuchstaben tragen, sowie Gerundien, Listenpunkte, Überschriften, Tabellen und fette Schlagwörter. In rund 1,36 Millionen Wörtern menschlicher Texte fand die erste Fassung nichts.
- `british` übergeht eine gelistete Form, die mitten im Satz großgeschrieben ist, am Satzanfang nur, wenn auch das nächste Wort groß ist. So bleibt „Labour Party“ stehen.

### Fehlalarme messen

Vor jeder Änderung an Mustern oder Schwellen laufen alte und neue Fassung über viele von Menschen geschriebene Texte. Jeder neue und jeder weggefallene Treffer wird angesehen. Beim Zusammenlegen fiel so auf, dass die Regel für Zollzeichen Zitate mit einer Ziffer am Ende übersah.

## Tests

- `test_pruefen.py` und `test_check.py` prüfen das jeweilige Skript.
- `test_gemeinsam.py` prüft dieselben Fälle gegen beide. Wer eine Schwäche behebt, die beide Sprachen betrifft, ergänzt den Fall hier und behebt sie in beiden Skripten. Halbgeviertstrich, Uhrzeiten und Seitenangaben fehlen dort, weil die Regeln gewollt verschieden sind.
- `test_paket.py` prüft Manifeste, Frontmatter und Verweise und lässt die Skripte über alle eigenen Markdown-Dateien laufen.

Die Tests laden die Skripte über `importlib` und tragen das Modul vor dem Ausführen in `sys.modules` ein. Ohne diesen Eintrag scheitert der `dataclass` zusammen mit `from __future__ import annotations`.

## Regeln für Änderungen

Alle Markdown-Dateien halten die Regeln des Skills ihrer Sprache ein. Englisch sind README.en.md und die Dateien in `en-unsloop`, alle übrigen sind deutsch. Die englischen Dateien verwenden gerade Anführungszeichen und eine Zeile je Absatz.

In Python-Dateien und in dieser Datei stehen Halbgeviert-, Geviert- und Horizontalstrich nur als Escape (Backslash, u, dann 2013, 2014 oder 2015), nie als Zeichen. Werkzeuge haben solche Escapes schon mehrfach in echte Zeichen umgewandelt, und in Inline-Code bemerkt das die Selbstprüfung nicht. `test_paket.py` schlägt dann an. `grep -P` hilft auf macOS nicht, das dortige grep kennt die Option nicht.

Vorgaben für jede `SKILL.md`:

- Das Frontmatter enthält nur `name` und `description`. Die Beschreibung bleibt unter 600 Zeichen, nennt nur Auslöser und grenzt den Skill auf seine Sprache ein, damit sich die beiden nicht in die Quere kommen.
- Der Text bleibt bei rund 1.300 Wörtern. Im Blindvergleich des deutschen Skills war eine Fassung mit 1.886 Wörtern nicht besser. Für Englisch ist der Wert übernommen und nicht gemessen.
- Er nennt keinen Anbieter und kein Modell.
- Er verweist nicht auf den Skill, aus dem er entstanden ist.
- Absolut sind nur zwei Regeln: keine erfundenen Fakten und kein Gedankenstrich, im Englischen kein Geviertstrich. Alles andere ist als Tendenz mit Begründung formuliert.

Änderungen am Verhalten lassen sich nur mit echten Ausgaben belegen. Bewährt hat sich, dem Modell `SKILL.md` und einige typische Aufträge zu geben: Kundenmail, Post ohne Zielgruppe, Teams- oder Slack-Nachricht, Überarbeitung mit Artefakten und Zitat, README-Abschnitt. Jeder Auftrag läuft einmal mit und einmal ohne Skill, die Ausgaben gehen durch das Prüfskript, und ein Dritter, der weder Skill noch Skript kennt, wählt je Paar die natürlichere Fassung.

## Release

`main` steht immer auf Release-Stand, weil Einzelpersonen und ChatGPT-Arbeitsbereiche ihm direkt folgen. Entwickelt wird auf Branches.

1. Version in beiden Manifesten anheben. Ohne neue Version übernimmt Claude Code das Update nicht.
2. In `docs/unternehmen.md` das Beispiel für `ref` auf die neue Version setzen.
3. Tests und beide `plugin validate` laufen lassen, Pull Request öffnen, grüne Prüfung abwarten und zusammenführen.
4. Gleich danach das Tag `v1.2.3` mit einer Nachricht setzen und pushen. Die Nachricht nennt, welcher Skill sich geändert hat, und wird zum Text des Releases. Lautet die erste Zeile nur `mm-unsloop 1.2.3`, entfällt sie dort. `release.yml` prüft das Tag gegen die Manifeste, baut die drei ZIPs und veröffentlicht. Von Hand entsteht kein Release.
5. Im Repo `mm-unsloop-firmenvorlage` unter „Actions“ den Workflow starten und den Pull Request zusammenführen. So beginnen neue Firmen mit dem aktuellen Stand. In öffentlichen Repos schaltet GitHub Zeitpläne nach 60 Tagen ohne Aktivität ab, darauf ist also kein Verlass.

Ein veröffentlichtes Release und sein Tag sind unveränderlich. Ein Fehler wird mit der nächsten Version behoben.
