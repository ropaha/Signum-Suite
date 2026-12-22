# Signum – Einstellungen

[Inhaltsverzeichnis](signum-suite-de.md)

Textfinder, Textcounter und Analyzer verwenden einen gemeinsamen Einstellungsdialog. Die Einstellungen werden lokal gespeichert und programmübergreifend genutzt. Der Dialog ist über **Einstellungen** erreichbar.

## Allgemein {#settings-general}

![Programmoberfläche](../images/screenshots/signum-settings-general-de.png)

- **Sprache:** Deutsch oder Englisch auswählen. Die Oberfläche lässt sich ohne Neustart umstellen. Frühere Sprachpräferenzen für entfernte Sprachen fallen auf Englisch zurück, sofern verfügbar, sonst auf Deutsch.
- **Letzte Fenstergröße merken:** Speichert die Größe der einzelnen Fenster (standardmäßig aktiv). Fensterpositionen werden nicht gespeichert. Bei deaktivierter Option öffnen sich Fenster mit ihrer Mindestgröße. Bereits gespeicherte Größen bleiben erhalten.

## Verzeichnisse {#settings-directories}

![Programmoberfläche](../images/screenshots/signum-settings-directories-de.png)

- **Signum-Ordner:** Stammordner der Signum-Installation. Er muss die Unterordner `TBL`, `FNT`, `STN`, `ORN` und `BAU` enthalten. Der TBL-Ordner wird automatisch abgeleitet.
- **Exportordner:** Gemeinsames Verzeichnis für Exporte, einschließlich der Liste nicht unterstützter Dateiversionen.
- **Ordner wählen …:** Öffnet die Ordnerauswahl. Die eingegebenen Verzeichnisse werden beim Speichern geprüft.

Die Ordnerauswahl im Hauptfenster bietet den TBL-Ordner und bis zu zehn zuletzt verwendete Unterordner. Die Historie wird je Stammordner gespeichert. Beim Wechsel des Signum-Ordners wird der Ressourcenkatalog vor dem Speichern neu aufgebaut.

## Ressourcenkatalog {#settings-resources}

![Programmoberfläche](../images/screenshots/signum-settings-resources-de.png)

Der gemeinsame Katalog erfasst Schriftdateien (FNT, FN2, FN3), Steine (STN), Ornamente (ORN) und Bausteine (BAU) mit Pfaden, Dateigrößen, Änderungszeitpunkten und SHA-256-Prüfsummen.

- **Ressourcen beim Programmstart überprüfen:** Berücksichtigt neue, geänderte und entfernte Ressourcen. Unveränderte Dateien werden nicht erneut gehasht.
- **Ressourcenkatalog neu erstellen:** Berechnet sämtliche Prüfsummen erneut. Ein geänderter Signum-Ordner muss zuvor gespeichert werden.

Bei deaktivierter automatischer Prüfung können Änderungen am Ressourcenbestand unberücksichtigt bleiben. Die Anwenderprogramme zeigen einen entsprechenden Hinweis. Ein fehlender oder inkompatibler Katalog wird bei gültigem Stammordner trotzdem neu aufgebaut.

Die Ressourcen selbst werden nicht verändert. Die automatische Katalogaktualisierung ist unabhängig von der Ressourcenprüfung des Analyzers.


Weitere Informationen: [Ressourcenkatalog](signum-resources-de.md).

## Suche und Verarbeitung {#settings-search}

![Programmoberfläche](../images/screenshots/signum-settings-search-de.png)

- **Unterordner einbeziehen:** Bezieht Unterordner des ausgewählten Verzeichnisses in die Verarbeitung ein.
- **Nur ganze Wörter:** Beschränkt die Textsuche auf Treffer an Wortgrenzen.
- **Groß-/Kleinschreibung beachten:** Unterscheidet bei der Textsuche zwischen Groß- und Kleinbuchstaben.

Die beiden letzten Optionen betreffen die Textsuche; nicht jede Einstellung ist für jedes Programm relevant.

## Analyzer {#settings-analyzer}

![Programmoberfläche](../images/screenshots/signum-settings-analyzer-de.png)

- **Ignorierte Prüffälle berücksichtigen:** Blendet zuvor ignorierte Prüffälle wieder in die Warnungs- und Prüfzahlen ein. Datei-, Zeichen- und Zeilensummen bleiben unverändert.
- **Ressourcen überprüfen:** Prüft während der Analyse die Ressourcenreferenzen der untersuchten Dateien. Die Ergebnisse sind anschließend über **Ressourcen** verfügbar.

Weitere Informationen: [Signum Analyzer](signum-analyzer-de.md).

## Speichern und Abbrechen

**Speichern** übernimmt die geänderten Einstellungen. **Abbrechen**, Escape oder das Schließen des Fensters verwirft nicht gespeicherte Änderungen nach einer Sicherheitsabfrage, sofern Änderungen vorliegen. Ein bereits ausgeführter manueller Katalogneuaufbau ist davon unabhängig.

Die gemeinsamen Einstellungen liegen unter `%LOCALAPPDATA%\Signum Suite\settings.json`. Eine vorhandene `TB2-Textfinder.json` wird automatisch übernommen, wenn die neue Datei noch nicht existiert. Die alte Datei bleibt unverändert.

## Programmanleitungen

- [Signum Textfinder](signum-textfinder-de.md)
- [Signum Textcounter](signum-textcounter-de.md)
- [Signum Analyzer](signum-analyzer-de.md)

Weitere Informationen: [Dateiformate und Dateiversionen](signum-formats-de.md).

## Migration auf Signum Suite

Beim ersten Zugriff werden Einstellungen, Ignorierliste und ein Katalog mit aktuellem Schema aus dem bisherigen Ordner `%LOCALAPPDATA%\Signum Textfinder` übernommen. Ein bereits vorhandener neuer Ordner hat Vorrang. Der alte Ordner bleibt unverändert; die Offline-Hilfe wird neu erzeugt. Bei einem Kopierfehler wird die Migration nicht veröffentlicht und beim nächsten Zugriff erneut versucht.
