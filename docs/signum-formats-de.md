# Dateiformate und Dateiversionen

[Inhaltsverzeichnis](signum-suite-de.md)

Textfinder, Textcounter und Analyzer verwenden denselben strukturbasierten Parser für TB2- und TBL-Dateien. Die Dateiendung allein bestimmt nicht die Dateiversion.

## Unterstützte Dateiversionen

`FA408904`, `ABCD0350`, `ABCD0500`, `ABCD0725`, `ABCD0820`, `ABCD0830`, `ABCD0850`, `ABCD0851`, `ABCD0853`, `ABCD0854`, `ABCD1114`.

Die Kennungen stammen aus den ersten vier Bytes der Datei. Sie sind nicht mit der Versionsnummer des installierten Signum-Programms gleichzusetzen. Die Unterstützung beruht auf untersuchten Beispieldateien und ist keine offizielle Formatspezifikation.

## Nicht unterstützte Dateiversionen

Nach der Verarbeitung erscheint bei betroffenen Dateien automatisch der Dialog **Nicht unterstützte Dateiversionen**. Auch nach einem Abbruch werden die bis dahin erkannten Fälle angezeigt.

- **Dateiversion:** unbekannte Kennung der ABCD-Formatfamilie.
- **Unbekannter Dateikopf:** andere, nicht erkannte Kennung.
- Ein zu kurzer Dateikopf oder eine unvollständige Struktur einer bekannten Version wird über die normalen Fehler- und Warnungshinweise gemeldet, nicht in dieser Liste.

Die Liste gruppiert Dateien nach Kennung und enthält vollständige Pfade. Über **Liste speichern …** kann sie als UTF-8-TXT-Datei gespeichert werden. Der gemeinsame Exportordner wird verwendet. Die Liste wird nicht automatisch übertragen.

## Auswirkungen auf Ergebnisse

Nicht vollständig lesbare Dokumente liefern keine Suchtreffer oder Teilzählungen. Der Analyzer weist sie als Warnungen aus. Ein fehlender Treffer oder eine niedrige Zeichenzahl beweist daher nicht, dass die Datei keinen entsprechenden Text enthält.

## Schriftbasierte Glyphenvalidierung

Für die historischen Dateiversionen `ABCD0350` und `ABCD0725` prüft die Glyphenvalidierung gespeicherte Zeichen anhand der Zeichentabellen eindeutig zugeordneter Signum-Schriften im passenden Ressourcenkatalog. Bekannte Zeichenersetzungen werden berücksichtigt. Nachweislich nicht darstellbare Zeichen werden bei der Zählung ausgeschlossen; ungeklärte Zeichen bleiben erhalten und können Warnungen auslösen. Ohne geeigneten Katalog bleibt die strukturbasierte Zählung unverändert. Die Textsuche verwendet weiterhin die ursprünglichen gespeicherten Zeichen. Dateien werden nicht verändert.

## Unbekannte Formate melden

Siehe [Fehler melden](../README.md#fehler-melden). Die Versionsliste kann bei der Eingrenzung helfen. Prüfe vor dem Weitergeben auch die darin enthaltenen Pfade auf vertrauliche Angaben. Beispieldateien bitte nur privat und mit entsprechender Berechtigung übermitteln.

## Programmanleitungen

[Textfinder](signum-textfinder-de.md) · [Textcounter](signum-textcounter-de.md) · [Analyzer](signum-analyzer-de.md) · [Einstellungen](signum-settings-de.md)
