# mm-unsloop

Ein Plugin mit Schreibregeln für Texte, die andere lesen sollen, auch solange sie erst als Entwurf vorliegen. Es vermeidet die Muster, an denen man maschinell erzeugte Texte erkennt, und richtet Ton und Form nach Zweck und Zielgruppe. [English version](README.en.md)

| Skill | Sprache | Prüfskript |
|---|---|---|
| `at-unsloop` | österreichisches Deutsch | `pruefen.py` |
| `en-unsloop` | amerikanisches Englisch | `check.py` |

Die Skills greifen von selbst, sobald ein Text in der jeweiligen Sprache entsteht oder überarbeitet wird. Der deutsche Skill schreibt „Jänner“ und „heuer“. Für Texte an Leserinnen und Leser in Deutschland oder der Schweiz ist er nicht gedacht.

Das Plugin läuft in der Claude-App, in Cowork, in Claude Code, in ChatGPT und in Codex. Die Skills liegen im offenen SKILL.md-Format vor.

## Installation

### Claude

Über dein Claude-Konto steht das Plugin im Chat, in Cowork und in Claude Code bereit:

1. In der Claude-App „Customize“ und dann „Plugins“ öffnen.
2. Auf „Add“ und „Add marketplace“ klicken und `marcomarkl/mm-unsloop` eingeben.
3. Das Plugin mm-unsloop auswählen und mit „Add“ installieren.

Schalte beim Marktplatz „Sync automatically“ ein, dann kommen neue Versionen von selbst. Im Terminal erscheint das Plugin ab Claude Code 2.1.273, wenn du dort mit demselben Konto angemeldet bist.

Ohne Claude-Konto genügt in Claude Code ab Version 2.1.275 eine Zeile. Diese Installation bleibt auf dem Rechner. Wer das Plugin schon über das Konto hat, braucht sie nicht.

```
/plugin install mm-unsloop --marketplace marcomarkl/mm-unsloop
```

### Firmen

Wie eine Organisation mit Claude Team oder Enterprise das Plugin an alle verteilt und aktuell hält, steht in [docs/unternehmen.md](docs/unternehmen.md). Der einfachste Weg ist ein ZIP, das ein Owner einmal hochlädt.

### ChatGPT und Codex

Im Browser öffnest du in ChatGPT „Plugins“, wählst „Add ZIP file“ und lädst `mm-unsloop-plugin.zip` aus dem [neuesten Release](https://github.com/marcomarkl/mm-unsloop/releases/latest) hoch. Damit sind beide Skills da. In einem verwalteten Arbeitsbereich muss ein Admin das Hochladen erlauben. Geht das bei dir nicht, lädst du `at-unsloop.zip` und `en-unsloop.zip` einzeln als Skill hoch.

Admins können das Repository in der Admin Console unter „Plugins“, „Add“ und „Import marketplace“ einbinden. ChatGPT gleicht es danach täglich ab.

In der Codex-CLI fügst du den Marktplatz so hinzu:

```bash
codex plugin marketplace add marcomarkl/mm-unsloop
```

Die ChatGPT-Desktop-App zeigt ihn nach einem Neustart als eigene Quelle im Plugin-Verzeichnis, von dort installierst du das Plugin.

Seit Version 0.176 zeigt die Codex-CLI dem Modell nur noch die Namen der Skills, nicht mehr ihre Beschreibungen. Damit die Skills trotzdem von selbst greifen, kommt dieser Eintrag in `~/.codex/config.toml`:

```toml
[features]
omit_skill_descriptions = false
```

### ZIP-Dateien

Lade nur die drei ZIP-Dateien, die am Release hängen. „Source code (zip)“ erzeugt GitHub automatisch aus dem ganzen Repository, als Plugin lässt es sich nicht hochladen.

### Umstieg von at-unsloop und en-unsloop

mm-unsloop ersetzt die beiden früheren Plugins. Installiere es und entferne danach die alten samt ihren Marktplätzen, sonst sind die Skills doppelt geladen. Die Skillnamen sind gleich geblieben. Nur wer sie mit dem Namen des Plugins aufruft, schreibt jetzt `mm-unsloop:at-unsloop` und `mm-unsloop:en-unsloop`.

## Prüfskripte

Beide Skripte melden Muster wie Gedankenstriche, Spannen mit Strich, gehäufte Kontrastfiguren, Doppelpunkt-Pointen, Stichwortlisten ohne Verb, Wörter der falschen Sprachvariante und Reste fremder Werkzeuge. Die Treffer sind Hinweise, keine Urteile. Sie brauchen nur Python ab 3.9.

```bash
S=plugins/mm-unsloop/skills
python3 $S/at-unsloop/scripts/pruefen.py text.md
python3 $S/en-unsloop/scripts/check.py text.md
```

| Zweck | `pruefen.py` | `check.py` |
|---|---|---|
| Text von der Standardeingabe | `-` | `-` |
| Ausgabe als JSON | `--json` | `--json` |
| alle Regeln auflisten | `--regeln` | `--rules` |
| Regel abschalten, mehrfach möglich | `--ignoriere-regel NAME` | `--ignore-rule NAME` |
| Bereich ausnehmen, je eine eigene Zeile | `<!-- pruefen:aus -->` und `<!-- pruefen:an -->` | `<!-- check:off -->` und `<!-- check:on -->` |

Der Exit-Code ist 0 ohne Treffer, 1 mit Treffern und 2 bei Fehlern, etwa wenn die Wortliste fehlt oder ein ausgenommener Bereich nicht geschlossen ist.

Neue Wörter kommen in die Tabellen der Skills: `references/oesterreichisch.md` für Deutsch, `references/american.md` und `references/ai-vocabulary.md` für Englisch.

## Aufbau

| Pfad | Inhalt |
|---|---|
| `plugins/mm-unsloop/` | das Plugin mit beiden Skills und zwei Manifesten |
| `.claude-plugin/marketplace.json` | Marktplatz für Claude |
| `.agents/plugins/marketplace.json` | Marktplatz für Codex und ChatGPT |
| `docs/unternehmen.md` | Anleitung für Organisationen |
| `tests/` | Tests, laufen mit `python3 -m unittest discover tests` |

Jeder Skill besteht aus `SKILL.md` mit den Kernregeln, `references/` für Details und `scripts/` für das Prüfskript. Das Modell lädt die Kernregeln bei jedem Auslösen und den Rest bei Bedarf.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
