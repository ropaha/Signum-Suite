# Signum Suite – Ressourcenkatalog

[Inhaltsverzeichnis](signum-suite-de.md)

![Programmoberfläche](../images/screenshots/signum-settings-resources-de.png)

Der gemeinsame Katalog erfasst Schriftdateien (FNT, FN2, FN3), Steine (STN), Ornamente (ORN) und Bausteine (BAU) mit Pfaden, Dateigrößen, Änderungszeitpunkten und SHA-256-Prüfsummen.

- **Ressourcen beim Programmstart überprüfen:** Berücksichtigt neue, geänderte und entfernte Ressourcen. Unveränderte Dateien werden nicht erneut gehasht.
- **Ressourcenkatalog neu erstellen:** Berechnet sämtliche Prüfsummen erneut. Ein geänderter Signum-Ordner muss zuvor gespeichert werden.

Bei deaktivierter automatischer Prüfung können Änderungen am Ressourcenbestand unberücksichtigt bleiben. Die Anwenderprogramme zeigen einen entsprechenden Hinweis. Ein fehlender oder inkompatibler Katalog wird bei gültigem Stammordner trotzdem neu aufgebaut.

Die Ressourcen selbst werden nicht verändert. Die automatische Katalogaktualisierung ist unabhängig von der Ressourcenprüfung des Analyzers.

## Verwendung

Der Textcounter fasst eindeutig zugeordnete Schriften mit identischen SHA-256-Prüfsummen zusammen. Der Analyzer kann Ressourcenreferenzen überprüfen. Für die historischen Dateiversionen ABCD0350 und ABCD0725 dienen erkannte Zeichentabellen (Schema 4) außerdem der Glyphenvalidierung bei der Zeichenzählung. Ohne geeigneten Katalog bleibt die strukturbasierte Zählung unverändert.

Der Katalog liegt unter `%LOCALAPPDATA%\Signum Textfinder\resources.json`. Bei Lesefehlern bleibt der bisherige Katalog erhalten.

Weitere Informationen: [Einstellungen](signum-settings-de.md#settings-resources) · [Dateiformate und Dateiversionen](signum-formats-de.md).
