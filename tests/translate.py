from pathlib import Path
base=Path(__file__).resolve().parents[1]/'web'
s=(base/'index.html').read_text()
for src,dest in [
 ('<html lang="en">','<html lang="de">'),
 ('What else is in the workbook?', 'Was steckt noch in der Arbeitsmappe?'),
 ('Find sheets, rows and columns marked as hidden and cells with classic notes. Locations use sheet order, including hidden sheets. The file stays in this browser.', 'Finden Sie ausgeblendete Blätter, Zeilen und Spalten sowie Zellen mit klassischen Notizen. Die Blattnummer zählt in der Reihenfolge der Mappe auch verborgene Blätter mit. Die Datei bleibt in diesem Browser.'),
 ('Choose XLSX','XLSX auswählen'),('Try example','Beispiel testen'),('Check control','Kontrolldatei prüfen'),('>Clear<','>Leeren<'),
 ('Enable JavaScript for this local check.', 'Aktivieren Sie JavaScript für diese lokale Prüfung.'),
 ('>Sheet<','>Blatt<'),('>Finding<','>Hinweis<'),('>Location<','>Fundort<'),
 ('Conventional unencrypted .xlsx files only, up to 10 MiB. No formula evaluation, editing or approval for release. Modern threaded comments are unsupported.', 'Nur unverschlüsselte XLSX-Dateien bis 10 MiB. Keine Formelausführung, Bearbeitung oder Freigabe. Moderne Kommentarthreads werden nicht unterstützt.'),
 ('The sample has four findings. Its second sheet is marked veryHidden. The control file is a different workbook.', 'Im Beispiel gibt es vier Hinweise. Das zweite Blatt ist als veryHidden markiert. Die Kontrolldatei ist eine eigene Arbeitsmappe.'),
 ('href="de.html" lang="de">Deutsch','href="index.html" lang="en">English')]:
 assert src in s
 s=s.replace(src,dest)
(base/'de.html').write_text(s)
