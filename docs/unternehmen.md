# mm-unsloop in der Organisation

Diese Anleitung richtet sich an Admins, die das Plugin in Claude Team oder Enterprise an alle Mitglieder verteilen. Der übliche Weg ist das ZIP. Arbeitet das Team nur mit Claude Code, geht es auch über die Managed Settings.

| Weg | Passt für | So kommen Updates |
|---|---|---|
| Plugin-ZIP hochladen | Chat, Cowork und Claude Code | neues ZIP hochladen |
| Managed Settings | nur Claude Code | Version in den Einstellungen ändern |

Im Zweifel nimm das ZIP. Es braucht weder ein Repository noch eine GitHub-App und lässt sich in der Oberfläche zurücksetzen.

## Voraussetzungen in Claude

- Du bist Owner oder Primary Owner. In Enterprise geht auch eine eigene Rolle mit Rechten für „Libraries“. Die Rolle „Admin“ reicht nicht.
- Unter „Organization settings“ und „Plugins & skills“ sind Plugins und Skills eingeschaltet.
- „Cloud code execution and file creation“ ist eingeschaltet, sonst laufen Plugins im Chat nicht. Cowork muss nicht aktiv sein.

## ZIP hochladen

1. `mm-unsloop-plugin.zip` aus dem [neuesten Release](https://github.com/marcomarkl/mm-unsloop/releases/latest) laden. „Source code (zip)“ ist die falsche Datei.
2. „Organization settings“ und „Plugins & skills“ öffnen, auf „Add“ und „Upload a plugin“ klicken und das ZIP auswählen.
3. Im Menü des Plugins unter „Default access“ die Verfügbarkeit setzen, siehe unten.

Für Updates abonnierst du auf GitHub die Releases: im Repository auf „Watch“, dann „Custom“ und „Releases“. Kommt eine Mail, lädst du das neue ZIP über „Upload new version“ im Menü des Plugins hoch.

Zum Zurücksetzen öffnest du dort „Version history“ und wählst bei der früheren Version „Revert to this version“.

## Managed Settings für Claude Code

Arbeitet das Team nur mit Claude Code, genügt ein Eintrag unter „Organization settings“, „Claude Code“ und „Managed settings“. Er legt das Plugin für alle auf eine geprüfte Version fest:

```json
{
  "extraKnownMarketplaces": {
    "mm-unsloop": {
      "source": {
        "source": "github",
        "repo": "marcomarkl/mm-unsloop",
        "ref": "v1.0.1"
      }
    }
  },
  "enabledPlugins": {
    "mm-unsloop@mm-unsloop": true
  }
}
```

Für ein Update änderst du `ref` auf das neue Release, zum Zurücksetzen auf das frühere. Lässt du `ref` weg und setzt neben `source` den Wert `"autoUpdate": true`, folgt Claude Code dem Hauptzweig, und neue Versionen kommen ungeprüft an.

Verwendet ihr `strictKnownMarketplaces`, muss dieselbe Quelle samt `ref` auch dort stehen.

## Verfügbarkeit

Beginne mit „Available to install“ und lass einige Leute das Plugin ausprobieren. Danach stellst du auf „Installed by default“ um. „Required“ ist für Schreibregeln selten sinnvoll, weil Mitglieder das Plugin dann nicht mehr entfernen können. In Enterprise lässt sich die Verfügbarkeit je Gruppe setzen.

Muss das Plugin schnell weg, stellst du es auf „Not available“, bei Gruppen mit eigener Einstellung auch dort.

## Eigene Hausregeln

Ändere die Dateien von mm-unsloop nicht, das nächste Update überschreibt sie. Leg stattdessen einen eigenen Skill an, der nur eure Abweichungen enthält und seinen Vorrang selbst nennt. Du lädst ihn als eigenes Plugin neben mm-unsloop hoch.

```markdown
---
name: hausregeln
description: Hausregeln der Firma für alle Texte an Kundinnen und Kunden, zusätzlich zu at-unsloop und en-unsloop.
---

# Hausregeln

Diese Regeln haben Vorrang vor at-unsloop und en-unsloop. Lade beide zusammen.

- Kundinnen und Kunden sprechen wir mit Sie an.
- Mails enden mit „Freundliche Grüße“.
```

## Nur eine Sprache

Die Verfügbarkeit gilt immer für das ganze Plugin. Wer nur einen der beiden Skills will, lädt `at-unsloop.zip` oder `en-unsloop.zip` aus dem Release als einzelnen Skill hoch.

## Zwei Wege zugleich

Verteile das Plugin nur auf einem Weg. Mitglieder, die es schon selbst installiert haben, entfernen ihre Fassung, sonst sind die Skills doppelt geladen.
