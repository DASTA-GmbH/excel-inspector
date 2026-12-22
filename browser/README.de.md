# DASTA Excel-Inspector im Browser

[English](https://github.com/DASTA-GmbH/excel-inspector/blob/main/browser/README.md) · [Beide Arbeitsmappen ausprobieren](https://www.dasta-gmbh.de/wissen/excel-inspector/)

Bevor Sie eine Preisliste weitergeben, können Sie in Ihrer Anwendung ausgeblendete Blätter, Zeilen und Spaltenbereiche sowie die Position klassischer Zellnotizen anzeigen. Die Prüfung läuft im Speicher des Browsers. Das Modul lädt keine Dateien hoch, speichert keine Daten und wertet keine Formeln aus. Es braucht zur Laufzeit keine weiteren Pakete.

## Einbinden

Installieren Sie im Stammverzeichnis des Projekts mit `npm install ./browser` oder in Ihrer Anwendung mit `npm install /pfad/zum/paket.tgz`. Bei einem Bundler für ES-Module übergeben Sie die im Browser ausgewählte Datei als File-Objekt. Ohne Bundler können Sie index.js lokal bereitstellen und über einen relativen Pfad importieren.

```js
import { inspect } from 'dasta-excel-inspector';

export async function pruefen(datei) {
  if (datei.size > 10 * 1024 * 1024) return { status: 'zu groß' };
  try {
    const bericht = await inspect(await datei.arrayBuffer());
    return { status: 'geprüft', ...bericht };
  } catch {
    return { status: 'nicht geprüft' };
  }
}
```

Die [Beispielmappe](https://github.com/DASTA-GmbH/excel-inspector/blob/main/examples/example.xlsx) hat zwei Blätter. Die vier Fundstellen sind Spalte C, Zeile 4, eine Notiz an B2 und das stark ausgeblendete zweite Blatt. Jeder Eintrag in `findings` enthält die ab eins gezählte Blattnummer `sheet`, die Art `kind` und die Fundstelle `location` als Text. In der [Kontrolle](https://github.com/DASTA-GmbH/excel-inspector/blob/main/examples/values.xlsx) gibt es ein Blatt und keine Fundstelle. Zellwerte und Notiztexte fehlen im Bericht.

## Grenzen

Vorausgesetzt wird ein Browser mit DOMParser, TextDecoder, Blob-Streams und DecompressionStream für deflate-raw. Node.js dient der Entwicklung. Unterstützt werden unverschlüsselte XLSX-Dateien mit üblichen Tabellenblättern im OOXML-Transitional-Format. Die Obergrenzen liegen bei 10 MiB Dateigröße, 32 MiB entpackt, 8 MiB je Eintrag, 1.024 Einträgen, 100 Blättern und 5.000 Fundstellen.

Bei einem Fehler bleibt die Prüfung offen. Makros, moderne Kommentarverläufe und andere Blatttypen können zum Abbruch führen. Ein leerer Bericht sagt nichts über Metadaten, Formeln, Texte, Formatierungen, eingebettete Objekte oder personenbezogene Daten aus. Über die Weitergabe entscheiden Sie selbst.

## Test im Quellprojekt

Im Verzeichnis browser nacheinander `npm ci --ignore-scripts`, `npx playwright install chromium` und `npm test` ausführen. Die Tests verwenden die beiden synthetischen Mappen aus examples sowie eine defekte und eine zu große Datei. Für einen schon installierten Browser kann CHROMIUM_PATH gesetzt werden.

© 2026 DASTA GmbH · [Apache 2.0](https://github.com/DASTA-GmbH/excel-inspector/blob/main/browser/LICENSE). Mit KI-Unterstützung entwickelt. Excel ist ein Produkt von Microsoft. Das Projekt ist unabhängig.
