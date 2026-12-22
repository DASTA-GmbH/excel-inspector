# Excel-Inspector

[English](README.md) · [Im Browser prüfen](https://www.dasta-gmbh.de/wissen/excel-inspector/) · [Pakete herunterladen](https://github.com/DASTA-GmbH/excel-inspector/releases)

Welche Informationen stecken noch in der Mappe, wenn die sichtbare Tabelle schon fertig ist? Das Werkzeug nennt als ausgeblendet markierte Blätter, Zeilen und Spaltenbereiche sowie die Position klassischer Zellnotizen. Es zählt auch versteckte Blätter in der Reihenfolge der Mappe mit. Die Ausgabe enthält Blattnummern und Fundorte. Dateinamen, Blattnamen, Zellwerte und Notiztexte bleiben außen vor.

## LibreOffice Calc

[Gespeicherte XLSX-Dateien über das Calc-Menü prüfen](https://github.com/DASTA-GmbH/excel-inspector/blob/main/calc/DE.md). Die Anleitung für Linux mit Python-UNO zeigt Installation, vier Fundstellen und eine Gegenprobe.

## Zwei Arbeitsmappen vergleichen

Die [Beispieldatei](examples/example.xlsx) enthält vier Hinweise. Auf Blatt 1 sind Spalte C und Zeile 4 verborgen, an B2 steht eine Notiz. Das zweite Blatt trägt den Status veryHidden. Die [Kontrolldatei](examples/values.xlsx) enthält nur die ausgewählten Werte auf einem Blatt. Prüfen Sie die Freigabe einer eigenen Empfängerfassung immer gesondert.

## Lokal verwenden

Für die eigene Webanwendung gibt es das [Browser-Modul mit TypeScript-Typen und Tests](browser/README.de.md).

Öffnen Sie web/de.html in einem aktuellen Browser mit DecompressionStream für deflate-raw. Alternativ starten Sie im Projektverzeichnis einen lokalen Webserver mit `python3 -m http.server 8765 --bind 127.0.0.1 --directory web` und öffnen http://127.0.0.1:8765/de.html. Beide Beispiele sind eingebettet. Die Prüfung sendet keine Daten ins Netz, folgt keinen Verweisen und berechnet keine Formeln.

Ab Python 3.10 lässt sich das Paket in einer eigenen Umgebung installieren. Es benötigt defusedxml. Auf GitHub steht auch ein Wheel bereit.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/dasta-excel-inspector examples/example.xlsx
.venv/bin/python -m unittest discover -s tests
```

```python
from dasta_excel_inspector import inspect_xlsx, UnsupportedWorkbook
try:
    bericht = inspect_xlsx("examples/example.xlsx")
except UnsupportedWorkbook:
    print("Prüfung unvollständig")
else:
    print(bericht["sheets"], len(bericht["findings"]))  # 2 4
```

Die Funktion verarbeitet auch Bytes. Die CLI liefert JSON mit den Feldern sheets und findings. Bei unvollständiger Prüfung bricht sie mit Status 2 ab. Jeder Fundort enthält sheet, kind und location. Ein Spaltenbereich zählt einmal. Im Browser werden höchstens die ersten 100 Hinweise und die Gesamtzahl angezeigt.

## Grenzen

Unterstützt werden unverschlüsselte XLSX-Dateien mit üblichen Tabellenblättern im OOXML-Transitional-Format. Höchstens 10 MiB Eingabe, 32 MiB entpackt, 8 MiB pro Bestandteil, 1.024 Archiveinträge, 100 Blätter und 5.000 Hinweise. Kommentarthreads, Makros, Diagrammblätter und unbekannte Formate können zum Abbruch führen. Es findet keine Vollprüfung statt. Eine Breite von null, Zahlenformate, definierte Namen, Formeln, eingebettete Objekte, Druckbereiche, Metadaten und sensible Werte sind außerhalb dieses Prüfbereichs. Das Werkzeug ändert keine Datei. Vor automatisierter Verarbeitung externer Dateien eigene Ressourcenlimits einsetzen.

DASTA GmbH. Mit KI-Unterstützung entwickelt. Code unter [Apache 2.0](LICENSE), beide synthetischen Arbeitsmappen einschließlich eingebetteter Kopien unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Unabhängiges Projekt. Excel ist ein Produkt von Microsoft.
