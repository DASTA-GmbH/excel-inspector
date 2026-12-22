# DASTA XLSX Inspector für Calc

[English](README.md) · Version 0.1.0 für Linux

**Was steckt noch in der gespeicherten Bestellung?** In der ersten Beispielmappe gibt es eine ausgeblendete Zeile mit einem Testartikel. Eine Notiz in Zelle B2 erinnert daran, die Verpackungseinheit zu prüfen. Mit zwei erfundenen Bestellungen können Sie prüfen, welche Stellen der Inspector meldet.

[Unsignierte OXT mit Beispielmappen herunterladen](https://www.dasta-gmbh.de/wissen/excel-inspector/#calc) oder [aus dem Quellcode erstellen](#paket-bauen).

## Einrichten

Getestet unter Debian 13 (Linux) mit LibreOffice Calc 26.8.3.1 und Python-UNO (`python3-uno`). Verwenden Sie für den Versuch ein separates LibreOffice-Testprofil. Lassen Sie die Sicherheits- und Makroeinstellungen unverändert.

So starten Sie unter Linux mit einem leeren Testprofil. Schließen Sie vorhandene LibreOffice-Fenster nach dem Speichern Ihrer Arbeit. Geben Sie im Terminal den folgenden Befehl ein und lassen Sie das Terminal für den zweiten Start geöffnet.

```sh
PROFILE="$(mktemp -d /tmp/dasta-calc.XXXXXXXX)" &&
  libreoffice "-env:UserInstallation=file://$PROFILE" --calc
```

1. Speichern Sie [example.xlsx](../examples/example.xlsx) und [values.xlsx](../examples/values.xlsx) unverändert auf Ihrem Rechner.
2. Wählen Sie in Calc **Extras → Erweiterungen… → Hinzufügen**. Installieren Sie `dasta-calc-xlsx-0.1.0.oxt` für den aktuellen Benutzer.
3. Schließen Sie nach dem Hinzufügen alle Fenster des Testprofils. Falls LibreOffice den Neustart anbietet, wählen Sie den späteren Neustart. Starten Sie das Testprofil im selben Terminal erneut. Die Beispieldateien müssen Sie dazu weder öffnen noch neu speichern.

```sh
test -n "$PROFILE" && test -d "$PROFILE" &&
  libreoffice "-env:UserInstallation=file://$PROFILE" --calc
```

Die Variable `PROFILE` enthält den temporären Ordner der Übung. Für jeden weiteren Start dieses Profils gilt der zweite Befehl. Starten Sie Calc während des Versuchs nicht über das normale Anwendungssymbol.

## Die beiden Bestellungen vergleichen

Wählen Sie **Extras → Plug-ins → Gespeicherte XLSX prüfen…** und im Dateidialog `example.xlsx`. Der Inspector liest die ausgewählte lokale Datei. **Ungespeicherte Änderungen in Calc bleiben unberücksichtigt.**

Der Bericht „Vor der Weitergabe prüfen“ nennt **2 geprüfte Blätter und 4 Befunde**. Die Blattzählung beginnt bei 1 und schließt ausgeblendete Blätter ein.

| Blatt | Befund | Fundstelle | Bedeutung im Beispiel |
| --- | --- | --- | --- |
| 1 | Ausgeblendete Spalten | `C:C` | Spalte C enthält interne Prüfvermerke. |
| 1 | Ausgeblendete Zeile | `4` | In dieser Zeile steht „Trial part“ mit der Menge 7. |
| 1 | Zellnotiz | `B2` | Die Notiz fordert dazu auf, die Verpackungseinheit zu prüfen. |
| 2 | Ausgeblendetes Blatt | `veryHidden` | Das Blatt „Draft“ ist in der XLSX-Datei mit diesem Status gespeichert. |

Die letzte Spalte erklärt den Inhalt der Übungsdatei. Im Dialog sehen Sie die Fundstellen. Schließen Sie den Bericht mit **OK** und wählen Sie über denselben Menübefehl `values.xlsx`. Erwarten Sie **1 geprüftes Blatt und 0 Befunde** sowie „Kein Befund bei den vier Prüfungen“.

## Ergebnisse einordnen

- Der Inspector unterstützt bis zu 100 Blätter und 5.000 Befunde. Die XLSX-Datei darf höchstens 1.024 Teile enthalten, entpackt bis zu 8 MiB je Teil und 32 MiB insgesamt. Moderne Kommentarthreads werden nicht unterstützt.
- Bei „Prüfung unvollständig“ liegt kein verwertbares Ergebnis vor. Prüfen Sie, ob die Datei lokal gespeichert, lesbar, im XLSX-Format und höchstens 10 MiB groß ist. Abbrechen beendet die Auswahl ohne Bericht.
- Der Dialog zeigt bis zu acht Fundstellen und nennt die Anzahl weiterer Befunde. Er prüft ausgeblendete Blätter, Zeilen und Spaltenbereiche sowie klassische Zellnotizen. Er entfernt keine Inhalte.
- Auch bei null Befunden bleiben sichtbare Werte, Formeln und Dokumenteigenschaften zu prüfen. Der Bericht erteilt keine Freigabe zur Weitergabe.

Zum Entfernen wählen Sie unter **Extras → Erweiterungen…** den Eintrag **DASTA XLSX Inspector für Calc**, entfernen ihn und starten LibreOffice im Testprofil neu.

## Herkunft und Stand

Die zwei unveränderten [synthetischen Bestellungen](https://github.com/DASTA-GmbH/excel-inspector/tree/main/examples) stammen von DASTA GmbH und stehen unter [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die unsignierte OXT-Datei enthält den Prüfcode, die lokal mitgelieferten Bibliotheken und deren Lizenztexte. OpenAI Codex unterstützte Entwicklung, Tests und Dokumentation. Die Erweiterung gehört nicht zum Lieferumfang von LibreOffice.

## Paket bauen

Führen Sie die Befehle aus dem Stammverzeichnis des ausgecheckten Projekts aus. Sie brauchen Python ab 3.10 mit pip. Der letzte Schritt benötigt zusätzlich die Python-UNO-Bindung von LibreOffice für den Systeminterpreter. Nur der erste Befehl lädt Dateien aus dem Netz. Das Ziel für die OXT muss frei sein.

```sh
python3 -m pip download --only-binary=:all: --no-deps --dest wheels \
  dasta-excel-inspector==0.1.0 defusedxml==0.7.1
python3 calc/build.py --wheels wheels --output dasta-calc-xlsx-0.1.0.oxt
/usr/bin/python3 calc/check.py --wheels wheels
```

[build.py](build.py) prüft beide Wheels anhand fester SHA-256-Werte und baut die OXT ohne weitere Downloads. [check.py](check.py) erstellt zwei Pakete in einem temporären Verzeichnis und prüft die gespeicherten Beispieldateien, die Dateiauswahl und die Berichte. Für den Menütest folgen Sie anschließend der Übung oben.

Die [Calc-Integration](source/Inspector.py) und der Prüfkern stehen unter [Apache-2.0](../LICENSE). Der Prüfkern verwendet einen relativen Import für das mitgelieferte defusedxml 0.7.1. Dessen unveränderte Python-Module und Lizenz sind in der OXT enthalten.
