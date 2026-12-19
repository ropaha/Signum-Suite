# Übersetzungen

Deutsch ist die Quellsprache und der Standard. Babel wird nur zur Entwicklung benötigt.

```bat
python -m pip install -r requirements-dev.txt
python tools/translations.py extract
```

Die Vorlage `locales/messages.pot` enthält die statisch markierten Texte.
Ausgeliefert werden Deutsch und Englisch. Den englischen Katalog aktualisieren:

```bat
python tools/translations.py update en
python tools/translations.py compile en
```

Nach init die PO-Datei bearbeiten; update übernimmt neue Quelltexte, compile erzeugt
messages.mo. Nicht übersetzte Texte bleiben deutsch. Keine internen Schlüssel,
Dateipfade oder Schriftartnamen übersetzen. Benannte Platzhalter erhalten.
Die EXE-Erstellung kompiliert die vorhandenen PO-Dateien automatisch und bindet
nur die daraus erzeugten MO-Dateien ein. MO-Dateien sind generierte Dateien und
werden nicht versioniert. Für direkte Python-Starts nach Änderungen am Katalog
`python tools/translations.py compile en` ausführen.
Die gemeinsame Einstellung `language` in settings.json akzeptiert
`de-DE` (Standard) und englische Sprachcodes wie `en-US`.
Frühere Sprachpräferenzen für DA, FR, IT, NL und PL fallen auf Englisch zurück,
bei fehlendem englischen Katalog auf Deutsch. Alte MO-Dateien dieser Sprachen
werden ignoriert. Die Sprachauswahl erfolgt im gemeinsamen Einstellungsdialog.
Weitere Sprachen können bei Bedarf mit init und einer Erweiterung der Liste
unterstützter Sprachen in tb2/i18n.py sowie der Sprach- und Katalogprüfungen
wieder ergänzt werden.

Mit `python tools/translations.py check` wird die Vorlage auf Aktualität geprüft.
Die Vorlage verwendet einen festen technischen Erstellungszeitpunkt für reproduzierbare Ausgabe.

Python 3.12 ist die Referenzversion für extract, check, init und update.
Die CI prüft die POT-Aktualität unter Python 3.12; die Unit-Tests laufen weiterhin
unter allen unterstützten Python-Versionen. Unterschiedliche Python-Tokenizer
können zu unterschiedlichen Extraktionsergebnissen führen.
Unter Windows kann die Referenzversion mit `py -3.12 tools/translations.py extract`
explizit ausgewählt werden (Babel muss dort installiert sein).
