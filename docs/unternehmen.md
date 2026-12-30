# mm-unsloop in der Organisation

Diese Anleitung richtet sich an Admins, die das Plugin in Claude Team oder Enterprise an alle Mitglieder verteilen. Zwei Wege führen dorthin, dazu gibt es einen Zusatz für reine Claude-Code-Umgebungen.

| Weg | Passt für | So kommen Updates |
|---|---|---|
| Plugin-ZIP hochladen | Organisationen, die nur dieses Plugin brauchen | neues ZIP hochladen |
| Privater Marktplatz auf GitHub | mehrere Plugins oder geregelte Freigaben | Pull Request zusammenführen |
| Managed Settings | nur Claude Code | Version in den Einstellungen ändern |

Im Zweifel nimm das ZIP. Es braucht weder ein Repository noch eine GitHub-App und lässt sich in der Oberfläche zurücksetzen.

Der Weg über den privaten Marktplatz folgt der Dokumentation von Anthropic. In einer echten Organisation ist er noch nicht getestet (Stand Dezember 2026).

## Voraussetzungen in Claude

- Du bist Owner oder Primary Owner. In Enterprise geht auch eine eigene Rolle mit Rechten für „Libraries“. Die Rolle „Admin“ reicht nicht.
- Unter „Organization settings“ und „Plugins & skills“ sind Plugins und Skills eingeschaltet.
- „Cloud code execution and file creation“ ist eingeschaltet, sonst laufen Plugins im Chat nicht. Cowork muss nicht aktiv sein.

## Weg 1: ZIP hochladen

1. `mm-unsloop-plugin.zip` aus dem [neuesten Release](https://github.com/marcomarkl/mm-unsloop/releases/latest) laden. „Source code (zip)“ ist die falsche Datei.
2. „Organization settings“ und „Plugins & skills“ öffnen, auf „Add“ und „Upload a plugin“ klicken und das ZIP auswählen.
3. Im Menü des Plugins unter „Default access“ die Verfügbarkeit setzen, siehe unten.

Für Updates abonnierst du auf GitHub die Releases: im Repository auf „Watch“, dann „Custom“ und „Releases“. Kommt eine Mail, lädst du das neue ZIP über „Upload new version“ im Menü des Plugins hoch.

Zum Zurücksetzen öffnest du dort „Version history“ und wählst bei der früheren Version „Revert to this version“.

## Weg 2: Privater Marktplatz auf GitHub

Claude synchronisiert auf github.com nur private oder interne Repositorys. Deshalb legt sich die Organisation eine eigene Kopie aus einer Vorlage an. Darin haben auch weitere Plugins Platz.

### Auf GitHub

Dafür brauchst du Admin-Rechte am neuen Repository.

1. Die [Firmenvorlage](https://github.com/marcomarkl/mm-unsloop-firmenvorlage) öffnen, „Use this template“ und „Create a new repository“ wählen und die Sichtbarkeit auf „Private“ stellen.
2. In `.claude-plugin/marketplace.json` den Namen der Firma eintragen. Das Feld `name` des Marktplatzes erlaubt nur Buchstaben ohne Umlaute, Ziffern, Punkt, Unterstrich und Bindestrich. Leg es am Anfang fest, denn ein späterer Wechsel bricht bestehende Installationen in Claude Code.
3. Unter „Settings“, „Actions“ und „General“ die Option „Allow GitHub Actions to create and approve pull requests“ einschalten. Ist sie gesperrt, muss sie zuerst in den Einstellungen der GitHub-Organisation erlaubt werden.

### In Claude

1. „Organization settings“ und „Plugins & skills“ öffnen, auf „Add“ und „Sync from GitHub“ klicken.
2. GitHub verbinden und das Repository wählen. Fehlt es in der Liste, installierst du über den angebotenen Link die Claude GitHub App und gibst ihr nur dieses eine Repository frei.
3. „Sync automatically“ einschalten, bei „Default access“ die Verfügbarkeit wählen und mit „Create“ abschließen.
4. Als gewöhnliches Mitglied anmelden und prüfen, ob das Plugin erscheint.

Ein Workflow im Repository sucht einmal im Monat nach einem neuen Release von mm-unsloop und öffnet einen Pull Request, der jede geänderte Zeile zeigt. Erst wenn ihn jemand zusammenführt, bekommen die Mitglieder den neuen Stand. Wer nicht warten will, startet den Workflow unter „Actions“ von Hand. Ein geschlossener Pull Request gilt als abgelehnt, für diese Version kommt kein zweiter.

Zum Zurücksetzen nimmst du den zusammengeführten Pull Request auf GitHub mit „Revert“ zurück. Falls Claude nicht von selbst nachzieht, hilft „Re-sync“ im Menü des Marktplatzes.

Auf GitLab oder GitHub Enterprise Server lässt sich derselbe Aufbau verwenden. Der Workflow läuft dort nicht ohne Anpassung, die Kopie in `plugins/mm-unsloop` ersetzt ihr dann bei jedem Release von Hand.

## Zusatz: Managed Settings für Claude Code

Arbeitet das Team nur mit Claude Code, genügt ein Eintrag unter „Organization settings“, „Claude Code“ und „Managed settings“. Er legt das Plugin für alle auf eine geprüfte Version fest:

```json
{
  "extraKnownMarketplaces": {
    "mm-unsloop": {
      "source": {
        "source": "github",
        "repo": "marcomarkl/mm-unsloop",
        "ref": "v1.0.0"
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

Muss das Plugin schnell weg, stellst du es auf „Not available“, bei Gruppen mit eigener Einstellung auch dort. „Delete source“ ist dafür der falsche Knopf, er löscht alle Plugins des Marktplatzes bei allen Mitgliedern.

## Eigene Hausregeln

Ändere die Dateien von mm-unsloop nicht, das nächste Update überschreibt sie. Leg stattdessen einen eigenen Skill an, der nur eure Abweichungen enthält und seinen Vorrang selbst nennt. Im privaten Marktplatz wird daraus ein zweites Plugin neben mm-unsloop. Beim ZIP-Weg lädst du es als eigenes Plugin hoch.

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
